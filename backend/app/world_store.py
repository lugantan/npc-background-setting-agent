from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

try:
    from .config import settings
except ImportError:
    from config import settings


class WorldStore:
    def __init__(self, index_path: str, mapping_path: str):
        self.index_path = index_path
        self.mapping_path = mapping_path
        self.db: FAISS | None = None
        self.ready = False
        self.last_error: str | None = None
        self.mapping = {
            "npc_to_groups": {},
            "group_docs": {},
            "doc_registry": {},
            "deleted_doc_ids": [],
        }
        self._init_store()

    def _init_store(self) -> None:
        try:
            embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
            if os.path.exists(self.index_path):
                self.db = FAISS.load_local(
                    self.index_path,
                    embeddings,
                    allow_dangerous_deserialization=True,
                )
            else:
                seed = Document(page_content="世界观种子文档", metadata={"doc_id": "seed", "group_id": "seed", "imported_at": ""})
                self.db = FAISS.from_documents([seed], embeddings)
                self.db.save_local(self.index_path)

            self._load_mapping()
            self.ready = True
        except Exception as exc:  # pragma: no cover
            self.ready = False
            self.last_error = str(exc)

    def _load_mapping(self) -> None:
        path = Path(self.mapping_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            self.mapping = json.loads(path.read_text(encoding="utf-8"))
            self._migrate_mapping_if_needed()
        else:
            self._save_mapping()

    def _migrate_mapping_if_needed(self) -> None:
        changed = False
        if "npc_to_groups" not in self.mapping:
            legacy = self.mapping.pop("npc_to_group", {})
            npc_to_groups: dict[str, list[str]] = {}
            for npc_id, group_id in legacy.items():
                if group_id:
                    npc_to_groups[str(npc_id)] = [str(group_id)]
            self.mapping["npc_to_groups"] = npc_to_groups
            changed = True
        if "deleted_doc_ids" not in self.mapping:
            self.mapping["deleted_doc_ids"] = []
            changed = True
        self.mapping.setdefault("group_docs", {})
        self.mapping.setdefault("doc_registry", {})
        if changed:
            self._save_mapping()

    def _save_mapping(self) -> None:
        path = Path(self.mapping_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.mapping, ensure_ascii=False, indent=2), encoding="utf-8")

    def import_document(self, group_id: str, filename: str, text: str) -> dict[str, object]:
        if self.db is None:
            raise RuntimeError(self.last_error or "world store unavailable")

        chunks = _split_text(text)
        imported_at = datetime.now().isoformat()
        doc_id = uuid4().hex
        docs = []
        for idx, chunk in enumerate(chunks):
            docs.append(
                Document(
                    page_content=chunk,
                    metadata={
                        "doc_id": doc_id,
                        "group_id": group_id,
                        "filename": filename,
                        "imported_at": imported_at,
                        "chunk_idx": idx,
                    },
                )
            )

        if docs:
            self.db.add_documents(docs)
            self.db.save_local(self.index_path)

        group_docs = self.mapping["group_docs"].setdefault(group_id, [])
        group_docs.append(doc_id)
        self.mapping["doc_registry"][doc_id] = {
            "doc_id": doc_id,
            "filename": filename,
            "group_id": group_id,
            "imported_at": imported_at,
            "chunks": len(docs),
        }
        self._save_mapping()

        return {
            "doc_id": doc_id,
            "group_id": group_id,
            "filename": filename,
            "imported_at": imported_at,
            "chunks": len(docs),
        }

    def list_documents(self, group_id: str | None = None) -> dict[str, object]:
        deleted = set(self.mapping.get("deleted_doc_ids", []))
        docs = [d for d in self.mapping["doc_registry"].values() if d.get("doc_id") not in deleted]
        if group_id:
            docs = [d for d in docs if d.get("group_id") == group_id]
        docs.sort(key=lambda x: str(x.get("imported_at", "")), reverse=True)
        return {"total": len(docs), "items": docs}

    def bind_npc_group(self, npc_id: str, group_id: str) -> dict[str, object]:
        groups = self.mapping["npc_to_groups"].setdefault(npc_id, [])
        if group_id not in groups:
            groups.append(group_id)
        self._save_mapping()
        return {"npc_id": npc_id, "group_ids": sorted(groups), "status": "bound"}

    def get_npc_group(self, npc_id: str) -> dict[str, object]:
        groups = self.mapping["npc_to_groups"].get(npc_id, [])
        return {"npc_id": npc_id, "group_ids": sorted(groups)}

    def unbind_npc_group(self, npc_id: str, group_id: str) -> dict[str, object]:
        groups = self.mapping["npc_to_groups"].get(npc_id, [])
        if group_id in groups:
            groups.remove(group_id)
        if groups:
            self.mapping["npc_to_groups"][npc_id] = groups
        else:
            self.mapping["npc_to_groups"].pop(npc_id, None)
        self._save_mapping()
        return {"npc_id": npc_id, "group_ids": sorted(groups), "status": "unbound"}

    def list_groups(self) -> dict[str, object]:
        groups = []
        for gid, doc_ids in self.mapping["group_docs"].items():
            deleted = set(self.mapping.get("deleted_doc_ids", []))
            active_doc_count = sum(1 for doc_id in doc_ids if doc_id not in deleted)
            npc_count = sum(
                1 for _, group_ids in self.mapping["npc_to_groups"].items() if gid in set(group_ids or [])
            )
            groups.append({"group_id": gid, "doc_count": active_doc_count, "npc_count": npc_count})
        groups.sort(key=lambda x: x["group_id"])
        return {"total": len(groups), "items": groups}

    def delete_document(self, doc_id: str) -> dict[str, object]:
        doc = self.mapping["doc_registry"].get(doc_id)
        if not doc:
            return {"doc_id": doc_id, "status": "not_found"}

        group_id = doc.get("group_id")
        group_docs = self.mapping["group_docs"].get(group_id, [])
        self.mapping["group_docs"][group_id] = [d for d in group_docs if d != doc_id]
        self.mapping["doc_registry"].pop(doc_id, None)

        deleted = set(self.mapping.get("deleted_doc_ids", []))
        deleted.add(doc_id)
        self.mapping["deleted_doc_ids"] = sorted(deleted)
        self._save_mapping()
        return {"doc_id": doc_id, "status": "deleted"}

    def search_for_npc(self, npc_id: str, query: str, k: int = 4) -> list[Document]:
        if self.db is None:
            return []
        group_ids = self.mapping["npc_to_groups"].get(npc_id, [])
        if not group_ids:
            return []

        group_query = ",".join(sorted(group_ids))
        docs = self.db.similarity_search(f"groups:{group_query} query:{query}", k=max(16, k * 8))
        deleted = set(self.mapping.get("deleted_doc_ids", []))
        allowed = set(group_ids)
        filtered = [
            d
            for d in docs
            if d.metadata.get("group_id") in allowed and d.metadata.get("doc_id") not in deleted
        ]
        filtered.sort(key=lambda d: str(d.metadata.get("imported_at", "")), reverse=True)
        return filtered[:k]



def _split_text(text: str, chunk_size: int = 500) -> list[str]:
    text = (text or "").strip()
    if not text:
        return []
    parts = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    for part in parts:
        if len(part) <= chunk_size:
            chunks.append(part)
            continue
        for i in range(0, len(part), chunk_size):
            chunks.append(part[i : i + chunk_size])
    return chunks


world_store = WorldStore(settings.world_index_path, settings.world_mapping_path)
