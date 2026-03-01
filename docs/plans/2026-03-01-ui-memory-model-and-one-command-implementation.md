# UI Memory Persistence + Model Override + One-Command Run Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Ensure memory write UX state is stable, support request-level model override for local Ollama models, and keep one-line startup.

**Architecture:** Extend the API request DTO with optional model override and thread it through LangGraph state to model construction. In Streamlit, centralize memory form state in session state to prevent unintended reset while preserving explicit clear-on-success behavior. Keep startup UX simple with existing one-command script.

**Tech Stack:** Python, FastAPI, LangGraph, Streamlit, pytest.

---

### Task 1: Backend model override contract

**Files:**
- Modify: `backend/app/models.py`
- Modify: `backend/app/graph.py`
- Test: `tests/test_api_respond_mocked.py`

**Step 1: Write the failing test**
Add an API test that submits `model_name` and verifies backend agent payload receives it.

**Step 2: Run test to verify it fails**
Run: `.venv/bin/python -m pytest tests/test_api_respond_mocked.py -q`
Expected: FAIL because `NPCRespondRequest` rejects unknown field or payload misses model value.

**Step 3: Write minimal implementation**
Add optional `model_name` to DTO and propagate in graph model selection with fallback to settings default.

**Step 4: Run test to verify it passes**
Run: `.venv/bin/python -m pytest tests/test_api_respond_mocked.py -q`
Expected: PASS.

### Task 2: Frontend memory state stability

**Files:**
- Modify: `frontend/app.py`
- Create: `frontend/ui_state.py`
- Test: `tests/test_frontend_state.py`

**Step 1: Write the failing test**
Add tests for write success/failure state transitions.

**Step 2: Run test to verify it fails**
Run: `.venv/bin/python -m pytest tests/test_frontend_state.py -q`
Expected: FAIL because helper functions do not exist.

**Step 3: Write minimal implementation**
Implement helper functions and wire streamlit form behavior: clear input only on success, retain error context and last result.

**Step 4: Run test to verify it passes**
Run: `.venv/bin/python -m pytest tests/test_frontend_state.py -q`
Expected: PASS.

### Task 3: One-line startup verification

**Files:**
- Modify: `run_dev.sh` (only if needed)
- Verify: startup commands

**Step 1: Verify startup commands**
Run sequentially:
- `timeout 8s .venv/bin/uvicorn backend.app.main:app --reload`
- `timeout 8s .venv/bin/streamlit run`
- `timeout 8s ./run_dev.sh`
Expected: each command reaches running state and prints local URL/bind log.

### Task 4: Full verification

**Files:**
- Verify: `tests/*.py`

**Step 1: Run full test suite**
Run: `.venv/bin/python -m pytest -q`
Expected: PASS.
