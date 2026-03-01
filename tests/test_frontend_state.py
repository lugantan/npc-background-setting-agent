import requests

from frontend.ui_state import (
    display_or_unset,
    after_memory_write_failure,
    after_memory_write_success,
    apply_rename_form_action,
    apply_pending_npc_rename_clear,
    apply_pending_memory_clear,
    build_last_memory_caption,
    is_http_not_found,
    normalized_npc_options,
    should_refresh_memory_after_write,
    should_render_memory_panel,
)


def test_after_memory_write_success_marks_pending_clear_and_sets_last_result():
    state = {
        "memory_text": "old",
        "last_memory_result": None,
        "memory_write_error": "oops",
        "pending_clear_memory_text": False,
    }
    result = {"status": "recorded", "doc_id": "x1", "npc_id": "npc_1"}

    after_memory_write_success(state, result)

    assert state["memory_text"] == "old"
    assert state["pending_clear_memory_text"] is True
    assert state["memory_write_error"] is None
    assert state["last_memory_result"]["doc_id"] == "x1"


def test_apply_pending_memory_clear_clears_text_once():
    state = {
        "memory_text": "keep me",
        "pending_clear_memory_text": True,
    }

    apply_pending_memory_clear(state)

    assert state["memory_text"] == ""
    assert state["pending_clear_memory_text"] is False


def test_after_memory_write_failure_keeps_input_and_sets_error():
    state = {
        "memory_text": "keep me",
        "last_memory_result": None,
        "memory_write_error": None,
        "pending_clear_memory_text": False,
    }

    after_memory_write_failure(state, "network down")

    assert state["memory_text"] == "keep me"
    assert state["memory_write_error"] == "network down"
    assert state["pending_clear_memory_text"] is False
    assert state["last_memory_result"] is None


def test_build_last_memory_caption_handles_missing_fields_without_exception():
    caption = build_last_memory_caption({"doc_id": "abc"})
    assert "doc_id=abc" in caption
    assert "npc_id=unknown" in caption


def test_build_last_memory_caption_returns_empty_on_invalid_input():
    assert build_last_memory_caption(None) == ""
    assert build_last_memory_caption("bad") == ""


def test_should_render_memory_panel_only_after_loaded_for_current_npc():
    state = {
        "show_memory_entry": True,
        "memory_loaded_npc_id": "npc_1",
    }
    assert should_render_memory_panel(state, current_npc_id="npc_1") is True
    assert should_render_memory_panel(state, current_npc_id="npc_2") is False


def test_should_render_memory_panel_false_when_not_loaded_or_hidden():
    state_not_loaded = {"show_memory_entry": True, "memory_loaded_npc_id": None}
    assert should_render_memory_panel(state_not_loaded, current_npc_id="npc_1") is False

    state_hidden = {"show_memory_entry": False, "memory_loaded_npc_id": "npc_1"}
    assert should_render_memory_panel(state_hidden, current_npc_id="npc_1") is False


def test_should_refresh_memory_after_write_only_when_panel_is_visible_for_current_npc():
    visible_state = {"show_memory_entry": True, "memory_loaded_npc_id": "npc_1"}
    assert should_refresh_memory_after_write(visible_state, current_npc_id="npc_1") is True
    assert should_refresh_memory_after_write(visible_state, current_npc_id="npc_2") is False

    hidden_state = {"show_memory_entry": False, "memory_loaded_npc_id": "npc_1"}
    assert should_refresh_memory_after_write(hidden_state, current_npc_id="npc_1") is False


def test_apply_pending_npc_rename_clear_clears_once():
    state = {
        "npc_id_rename_to": "to_be_cleared",
        "pending_clear_npc_rename_to": True,
    }
    apply_pending_npc_rename_clear(state)
    assert state["npc_id_rename_to"] == ""
    assert state["pending_clear_npc_rename_to"] is False


def test_apply_rename_form_action_toggle_and_cancel():
    state = {
        "show_npc_rename_form": False,
        "pending_clear_npc_rename_to": False,
        "npc_rename_error": "x",
    }
    should_rerun = apply_rename_form_action(state, toggle_clicked=True, cancel_clicked=False)
    assert should_rerun is True
    assert state["show_npc_rename_form"] is True
    assert state["npc_rename_error"] is None

    state["show_npc_rename_form"] = True
    should_rerun = apply_rename_form_action(state, toggle_clicked=False, cancel_clicked=True)
    assert should_rerun is True
    assert state["show_npc_rename_form"] is False
    assert state["pending_clear_npc_rename_to"] is True


def test_normalized_npc_options_only_keeps_existing_values():
    raw = ["npc_1", "", "  ", "Jeff", "npc_1"]
    assert normalized_npc_options(raw) == ["Jeff", "npc_1"]


def test_display_or_unset():
    assert display_or_unset(None) == "当前未设置"
    assert display_or_unset("") == "当前未设置"
    assert display_or_unset("  ") == "当前未设置"
    assert display_or_unset("group_a") == "group_a"


def test_is_http_not_found_true_when_status_code_404():
    response = requests.Response()
    response.status_code = 404
    err = requests.HTTPError(response=response)
    assert is_http_not_found(err) is True


def test_is_http_not_found_false_for_non_404_or_non_http_error():
    response = requests.Response()
    response.status_code = 500
    err = requests.HTTPError(response=response)
    assert is_http_not_found(err) is False
    assert is_http_not_found(requests.RequestException("network")) is False
