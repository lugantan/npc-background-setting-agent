# UI Memory Persistence + Model Override + One-Command Run Design

**Date:** 2026-03-01
**Status:** Approved

## Goal
Fix Streamlit UI state loss after memory writes, support runtime model override for local Ollama models (e.g., qwen), and keep one-line full-stack startup.

## Scope
- Preserve chat state and memory write status in frontend session state.
- After successful memory write: clear input box, keep last write result visible.
- Add optional `model_name` to `/npc/respond` request and pass through LangGraph runtime.
- Keep `./run_dev.sh` as one-line startup.

## Backend Changes
- `backend/app/models.py`: add optional `model_name` in `NPCRespondRequest`.
- `backend/app/graph.py`: read `model_name` from state/payload; fallback to config default model.
- `backend/app/main.py`: keep route shape, pass model_name through existing payload handling.

## Frontend Changes
- `frontend/app.py`:
  - Add sidebar model input (`model_name`) and send with chat request.
  - Store memory write UI state in `st.session_state`.
  - Success write: clear memory input and show last write record.
  - Failed write: keep user input untouched.

## Error Handling
- Invalid/unavailable model in Ollama returns backend error; frontend surfaces message.
- No secret remains supported; app falls back to default backend URL and shows `无secret`.

## Testing
- Update API tests for model override field handling.
- Add frontend state unit tests for write-success/write-failure state transitions.
- Run full pytest and startup smoke via `./run_dev.sh`.
