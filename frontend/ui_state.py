from __future__ import annotations

from datetime import datetime

import requests


def after_memory_write_success(state: dict, result: dict) -> None:
    state["pending_clear_memory_text"] = True
    state["memory_write_error"] = None
    state["last_memory_result"] = {
        "doc_id": result.get("doc_id"),
        "npc_id": result.get("npc_id"),
        "status": result.get("status"),
        "updated_at": datetime.now().isoformat(timespec="seconds"),
    }


def after_memory_write_failure(state: dict, error_message: str) -> None:
    state["pending_clear_memory_text"] = False
    state["memory_write_error"] = error_message


def apply_pending_memory_clear(state: dict) -> None:
    if state.get("pending_clear_memory_text"):
        state["memory_text"] = ""
        state["pending_clear_memory_text"] = False


def apply_pending_npc_rename_clear(state: dict) -> None:
    if state.get("pending_clear_npc_rename_to"):
        state["npc_id_rename_to"] = ""
        state["pending_clear_npc_rename_to"] = False


def build_last_memory_caption(last_memory_result: object) -> str:
    if not isinstance(last_memory_result, dict):
        return ""
    doc_id = last_memory_result.get("doc_id", "unknown")
    npc_id = last_memory_result.get("npc_id", "unknown")
    updated_at = last_memory_result.get("updated_at")
    if updated_at:
        return f"最近写入: doc_id={doc_id} npc_id={npc_id} at {updated_at}"
    return f"最近写入: doc_id={doc_id} npc_id={npc_id}"


def should_render_memory_panel(state: dict, current_npc_id: str) -> bool:
    if not state.get("show_memory_entry", False):
        return False
    loaded_npc = state.get("memory_loaded_npc_id")
    return bool(loaded_npc and loaded_npc == current_npc_id)


def should_refresh_memory_after_write(state: dict, current_npc_id: str) -> bool:
    return should_render_memory_panel(state, current_npc_id)


def apply_rename_form_action(state: dict, toggle_clicked: bool, cancel_clicked: bool) -> bool:
    if toggle_clicked:
        state["show_npc_rename_form"] = True
        state["npc_rename_error"] = None
        return True
    if cancel_clicked:
        state["show_npc_rename_form"] = False
        state["pending_clear_npc_rename_to"] = True
        state["npc_rename_error"] = None
        return True
    return False


def normalized_npc_options(raw_items: list[str]) -> list[str]:
    cleaned = [str(x).strip() for x in raw_items if str(x).strip()]
    return sorted(set(cleaned))


def display_or_unset(value: object) -> str:
    if value is None:
        return "当前未设置"
    text = str(value).strip()
    return text if text else "当前未设置"


def is_http_not_found(exc: BaseException) -> bool:
    if not isinstance(exc, requests.HTTPError):
        return False
    return bool(exc.response is not None and exc.response.status_code == 404)
