from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class NPCRespondRequest(BaseModel):
    npc_id: str = Field(min_length=1)
    player_input: str = Field(min_length=1)
    player_id: str | None = None
    scene_id: str | None = None
    provider: str | None = None
    model_name: str | None = None


class NPCRespondResponse(BaseModel):
    behavior_mode: Literal["friendly", "neutral", "hostile"]
    affinity: int = Field(ge=0, le=100)
    response: str
    reasoning_summary: str
    references: list[str]


class AddMemoryRequest(BaseModel):
    npc_id: str = Field(min_length=1)
    content: str = Field(min_length=1)
    importance: int = Field(default=1, ge=1, le=5)


class AddMemoryResponse(BaseModel):
    status: str
    doc_id: str
    npc_id: str


class DeleteMemoryRequest(BaseModel):
    npc_id: str = Field(min_length=1)
    doc_id: str = Field(min_length=1)


class DeleteMemoryResponse(BaseModel):
    status: str
    doc_id: str
    npc_id: str


class MemoryItem(BaseModel):
    doc_id: str
    content: str
    importance: int
    timestamp: str


class MemoryListResponse(BaseModel):
    npc_id: str
    total: int
    items: list[MemoryItem]


class NPCListResponse(BaseModel):
    total: int
    items: list[str]


class NPCRenameRequest(BaseModel):
    old_npc_id: str = Field(min_length=1)
    new_npc_id: str = Field(min_length=1)


class NPCRenameResponse(BaseModel):
    status: str
    old_npc_id: str
    new_npc_id: str
    updated: int


class WorldDocImportResponse(BaseModel):
    doc_id: str
    group_id: str
    filename: str
    imported_at: str
    chunks: int


class WorldDocListResponse(BaseModel):
    total: int
    items: list[dict]


class WorldGroupBindRequest(BaseModel):
    npc_id: str = Field(min_length=1)
    group_id: str = Field(min_length=1)


class WorldGroupBindResponse(BaseModel):
    npc_id: str
    group_ids: list[str]
    status: str


class WorldGroupGetResponse(BaseModel):
    npc_id: str
    group_ids: list[str]


class WorldGroupUnbindRequest(BaseModel):
    npc_id: str = Field(min_length=1)
    group_id: str = Field(min_length=1)


class WorldGroupUnbindResponse(BaseModel):
    npc_id: str
    group_ids: list[str]
    status: str


class WorldDocDeleteRequest(BaseModel):
    doc_id: str = Field(min_length=1)


class WorldDocDeleteResponse(BaseModel):
    doc_id: str
    status: str


class WorldGroupListResponse(BaseModel):
    total: int
    items: list[dict]
