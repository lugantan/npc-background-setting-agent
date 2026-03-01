from __future__ import annotations

import os
from datetime import datetime
from uuid import uuid4

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

try:
    from .config import settings
except ImportError:
    from config import settings


class MemoryStore:
    def __init__(self, index_path: str):
        self.index_path = index_path
        self.db: FAISS | None = None
        self.ready = False
        self.last_error: str | None = None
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
                doc = Document(page_content="初始背景：世界陷入纷争，NPC 对外界保持警惕。", metadata={"npc_id": "seed", "importance": 1})
                self.db = FAISS.from_documents([doc], embeddings)
                self.db.save_local(self.index_path)
            self.ready = True
        except Exception as exc:  # pragma: no cover - runtime environment specific
            self.ready = False
            self.last_error = str(exc)

    def add_memory(self, npc_id: str, content: str, importance: int) -> dict[str, str]:
        doc_id = uuid4().hex
        if self.db is None:
            raise RuntimeError(self.last_error or "vector store unavailable")

        new_doc = Document(
            page_content=content,
            metadata={
                "doc_id": doc_id,
                "npc_id": npc_id,
                "importance": importance,
                "timestamp": datetime.now().isoformat(),
                "deleted": False,
            },
        )
        self.db.add_documents([new_doc])
        self.db.save_local(self.index_path)
        return {"status": "recorded", "doc_id": doc_id, "npc_id": npc_id}

    def search(self, npc_id: str, query: str, k: int = 4) -> list[Document]:
        if self.db is None:
            return []
        docs = self.db.similarity_search(f"npc:{npc_id} query:{query}", k=k)
        filtered = [
            d
            for d in docs
            if d.metadata.get("npc_id") in {npc_id, "seed"} and not bool(d.metadata.get("deleted", False))
        ]
        return filtered or docs

    def health(self) -> dict[str, str]:
        if self.ready:
            return {"status": "ok"}
        return {"status": "degraded", "error": self.last_error or "unknown"}

    def list_memories(self, npc_id: str, limit: int = 20) -> dict[str, object]:
        if self.db is None:
            return {"npc_id": npc_id, "total": 0, "items": []}

        # FAISS community store keeps original docs in in-memory docstore.
        raw_docs = getattr(getattr(self.db, "docstore", None), "_dict", {})
        items: list[dict[str, object]] = []
        for doc in raw_docs.values():
            meta = getattr(doc, "metadata", {})
            if meta.get("npc_id") != npc_id:
                continue
            if bool(meta.get("deleted", False)):
                continue
            items.append(
                {
                    "doc_id": meta.get("doc_id", "unknown"),
                    "content": getattr(doc, "page_content", ""),
                    "importance": int(meta.get("importance", 1)),
                    "timestamp": meta.get("timestamp", ""),
                }
            )

        items.sort(key=lambda x: str(x.get("timestamp", "")), reverse=True)
        sliced = items[: max(1, limit)]
        return {"npc_id": npc_id, "total": len(items), "items": sliced}

    def list_npc_ids(self) -> dict[str, object]:
        if self.db is None:
            return {"total": 0, "items": []}

        raw_docs = getattr(getattr(self.db, "docstore", None), "_dict", {})
        ids = set()
        for doc in raw_docs.values():
            meta = getattr(doc, "metadata", {})
            npc_id = meta.get("npc_id")
            if not npc_id or npc_id == "seed":
                continue
            if bool(meta.get("deleted", False)):
                continue
            ids.add(str(npc_id))
        items = sorted(ids)
        return {"total": len(items), "items": items}

    def rename_npc_id(self, old_npc_id: str, new_npc_id: str) -> dict[str, object]:
        if self.db is None:
            raise RuntimeError(self.last_error or "vector store unavailable")
        if old_npc_id == new_npc_id:
            return {
                "status": "renamed",
                "old_npc_id": old_npc_id,
                "new_npc_id": new_npc_id,
                "updated": 0,
            }

        raw_docs = getattr(getattr(self.db, "docstore", None), "_dict", {})
        updated = 0
        for doc in raw_docs.values():
            meta = getattr(doc, "metadata", {})
            if meta.get("npc_id") == old_npc_id:
                meta["npc_id"] = new_npc_id
                updated += 1
        self.db.save_local(self.index_path)
        return {
            "status": "renamed",
            "old_npc_id": old_npc_id,
            "new_npc_id": new_npc_id,
            "updated": updated,
        }

    def delete_memory(self, doc_id: str, npc_id: str | None = None) -> dict[str, object]:
        if self.db is None:
            raise RuntimeError(self.last_error or "vector store unavailable")

        raw_docs = getattr(getattr(self.db, "docstore", None), "_dict", {})
        for doc in raw_docs.values():
            meta = getattr(doc, "metadata", {})
            if meta.get("doc_id") != doc_id:
                continue
            if npc_id and meta.get("npc_id") != npc_id:
                continue
            if bool(meta.get("deleted", False)):
                return {"status": "already_deleted", "doc_id": doc_id, "npc_id": meta.get("npc_id", "")}
            meta["deleted"] = True
            self.db.save_local(self.index_path)
            return {"status": "deleted", "doc_id": doc_id, "npc_id": meta.get("npc_id", "")}

        return {"status": "not_found", "doc_id": doc_id, "npc_id": npc_id or ""}


memory_store = MemoryStore(settings.index_path)
