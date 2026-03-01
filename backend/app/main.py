from __future__ import annotations

import sys
from pathlib import Path
from io import BytesIO
from typing import Any

import httpx
from fastapi import FastAPI, File, Form, HTTPException, UploadFile

try:
    from .config import settings
    from .graph import run_graph
    from .memory_store import memory_store
    from .models import (
        AddMemoryRequest,
        AddMemoryResponse,
        DeleteMemoryRequest,
        DeleteMemoryResponse,
        MemoryListResponse,
        NPCListResponse,
        NPCRenameRequest,
        NPCRenameResponse,
        NPCRespondRequest,
        NPCRespondResponse,
        WorldDocImportResponse,
        WorldDocListResponse,
        WorldDocDeleteRequest,
        WorldDocDeleteResponse,
        WorldGroupBindRequest,
        WorldGroupBindResponse,
        WorldGroupGetResponse,
        WorldGroupListResponse,
        WorldGroupUnbindRequest,
        WorldGroupUnbindResponse,
    )
    from .world_store import world_store
except ImportError:
    from config import settings
    from graph import run_graph
    from memory_store import memory_store
    from models import (
    AddMemoryRequest,
    AddMemoryResponse,
    DeleteMemoryRequest,
    DeleteMemoryResponse,
    MemoryListResponse,
    NPCListResponse,
    NPCRenameRequest,
    NPCRenameResponse,
    NPCRespondRequest,
    NPCRespondResponse,
    WorldDocImportResponse,
    WorldDocListResponse,
    WorldDocDeleteRequest,
    WorldDocDeleteResponse,
    WorldGroupBindRequest,
    WorldGroupBindResponse,
    WorldGroupGetResponse,
    WorldGroupListResponse,
    WorldGroupUnbindRequest,
    WorldGroupUnbindResponse,
)
    from world_store import world_store

app = FastAPI(title=settings.app_name)


def run_npc_agent(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        return run_graph(payload)
    except Exception as exc:  # pragma: no cover - runtime LLM failures
        raise HTTPException(status_code=503, detail=f"LLM/Graph unavailable: {exc}") from exc


def add_memory_entry(npc_id: str, content: str, importance: int) -> dict[str, str]:
    try:
        return memory_store.add_memory(npc_id, content, importance)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Vector store unavailable: {exc}") from exc


def list_memory_entries(npc_id: str, limit: int) -> dict[str, object]:
    try:
        return memory_store.list_memories(npc_id, limit)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Vector store unavailable: {exc}") from exc


def delete_memory_entry(npc_id: str, doc_id: str) -> dict[str, object]:
    try:
        return memory_store.delete_memory(doc_id=doc_id, npc_id=npc_id)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Vector store unavailable: {exc}") from exc


def list_npc_ids() -> dict[str, object]:
    try:
        return memory_store.list_npc_ids()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Vector store unavailable: {exc}") from exc


def rename_npc_id(old_npc_id: str, new_npc_id: str) -> dict[str, object]:
    try:
        return memory_store.rename_npc_id(old_npc_id, new_npc_id)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Vector store unavailable: {exc}") from exc


def import_world_doc(group_id: str, filename: str, content: bytes) -> dict[str, object]:
    text = _extract_text(filename, content)
    if not text.strip():
        raise HTTPException(status_code=400, detail="empty document content")
    try:
        return world_store.import_document(group_id=group_id, filename=filename, text=text)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"World store unavailable: {exc}") from exc


@app.get("/health")
def health() -> dict[str, Any]:
    ollama_status = "degraded"
    try:
        with httpx.Client(timeout=1.2) as client:
            resp = client.get(settings.ollama_base_url.replace("/v1", "/api/tags"))
            if resp.status_code == 200:
                ollama_status = "ok"
    except Exception:
        ollama_status = "degraded"

    index_health = memory_store.health()
    overall = "ok" if ollama_status == "ok" and index_health["status"] == "ok" else "degraded"
    return {"status": overall, "ollama": ollama_status, "index": index_health}


@app.post("/npc/respond", response_model=NPCRespondResponse)
def npc_respond(request: NPCRespondRequest) -> NPCRespondResponse:
    result = run_npc_agent(request.model_dump())
    return NPCRespondResponse(**result)


@app.post("/npc/memory/add", response_model=AddMemoryResponse)
def npc_memory_add(request: AddMemoryRequest) -> AddMemoryResponse:
    result = add_memory_entry(request.npc_id, request.content, request.importance)
    return AddMemoryResponse(**result)


@app.get("/npc/memory/list", response_model=MemoryListResponse)
def npc_memory_list(npc_id: str, limit: int = 20) -> MemoryListResponse:
    safe_limit = max(1, min(limit, 100))
    result = list_memory_entries(npc_id, safe_limit)
    return MemoryListResponse(**result)


@app.post("/npc/memory/delete", response_model=DeleteMemoryResponse)
def npc_memory_delete(request: DeleteMemoryRequest) -> DeleteMemoryResponse:
    result = delete_memory_entry(request.npc_id, request.doc_id)
    return DeleteMemoryResponse(**result)


@app.get("/npc/list", response_model=NPCListResponse)
def npc_list() -> NPCListResponse:
    result = list_npc_ids()
    return NPCListResponse(**result)


@app.post("/npc/rename", response_model=NPCRenameResponse)
def npc_rename(request: NPCRenameRequest) -> NPCRenameResponse:
    result = rename_npc_id(request.old_npc_id, request.new_npc_id)
    return NPCRenameResponse(**result)


@app.post("/world/doc/import", response_model=WorldDocImportResponse)
async def world_doc_import(
    group_id: str = Form(...),
    file: UploadFile = File(...),
) -> WorldDocImportResponse:
    content = await file.read()
    result = import_world_doc(group_id=group_id, filename=file.filename or "unnamed", content=content)
    return WorldDocImportResponse(**result)


@app.get("/world/doc/list", response_model=WorldDocListResponse)
def world_doc_list(group_id: str | None = None) -> WorldDocListResponse:
    result = world_store.list_documents(group_id=group_id)
    return WorldDocListResponse(**result)


@app.post("/world/doc/delete", response_model=WorldDocDeleteResponse)
def world_doc_delete(request: WorldDocDeleteRequest) -> WorldDocDeleteResponse:
    result = world_store.delete_document(request.doc_id)
    return WorldDocDeleteResponse(**result)


@app.post("/world/group/bind-npc", response_model=WorldGroupBindResponse)
def world_group_bind_npc(request: WorldGroupBindRequest) -> WorldGroupBindResponse:
    result = world_store.bind_npc_group(request.npc_id, request.group_id)
    return WorldGroupBindResponse(**result)


@app.get("/world/group/get-npc", response_model=WorldGroupGetResponse)
def world_group_get_npc(npc_id: str) -> WorldGroupGetResponse:
    result = world_store.get_npc_group(npc_id)
    return WorldGroupGetResponse(**result)


@app.post("/world/group/unbind-npc", response_model=WorldGroupUnbindResponse)
def world_group_unbind_npc(request: WorldGroupUnbindRequest) -> WorldGroupUnbindResponse:
    result = world_store.unbind_npc_group(request.npc_id, request.group_id)
    return WorldGroupUnbindResponse(**result)


@app.get("/world/group/list", response_model=WorldGroupListResponse)
def world_group_list() -> WorldGroupListResponse:
    result = world_store.list_groups()
    return WorldGroupListResponse(**result)


def _extract_text(filename: str, content: bytes) -> str:
    lower = filename.lower()
    if lower.endswith(".txt") or lower.endswith(".md"):
        return content.decode("utf-8", errors="ignore")
    if lower.endswith(".docx"):
        try:
            from docx import Document
        except Exception as exc:  # pragma: no cover
            raise HTTPException(status_code=500, detail="python-docx is not installed") from exc
        doc = Document(BytesIO(content))
        return "\n".join(p.text for p in doc.paragraphs if p.text)
    raise HTTPException(status_code=400, detail="unsupported file type, only txt/md/docx")
