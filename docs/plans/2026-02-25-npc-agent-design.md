# NPC Agent Design (Game Lore + Behavior Logic)

**Date:** 2026-02-25  
**Status:** Approved

## 1. Goal
Build an agent in the current directory to explain game world background settings and NPC behavior logic, using Python + LangGraph, exposing FastAPI APIs, and providing a Streamlit frontend. Keep local Ollama as the default LLM runtime.

## 2. Scope (MVP)
- Backend: FastAPI service with LangGraph workflow for NPC response generation.
- Frontend: Streamlit app for interactive chat and memory management.
- Behavior: Rule + LLM hybrid.
- Memory: FAISS-based retrieval and persistence.
- Runtime: local execution first, cloud deployment-ready structure.

## 3. Architecture
- `backend/`: FastAPI + LangGraph + retrieval + rule engine.
- `frontend/`: Streamlit client calling backend APIs.
- Shared runtime assumptions:
  - Ollama OpenAI-compatible endpoint at `http://localhost:11434/v1`.
  - Local FAISS index persisted on disk.

### Why this architecture
Single-project monolith with two runnable apps minimizes setup cost while preserving an upgrade path to split services later.

## 4. LangGraph Design
State fields:
- `npc_id`, `player_id`, `scene_id`
- `player_input`, `world_context`
- `memory_docs`
- `affinity` (0-100)
- `behavior_mode` (`friendly | neutral | hostile`)
- `reasoning_summary`, `final_response`

Node flow:
1. `retrieve_memory`: query FAISS by npc context.
2. `rule_evaluate`: apply deterministic thresholds/keywords to update affinity and behavior mode.
3. `llm_generate`: generate natural-language NPC response constrained by rule output.
4. `persist_memory`: store concise interaction summary for future rounds.

## 5. Behavior Logic (Rule + LLM)
- Deterministic rule decides behavior mode:
  - affinity >= 70 => friendly
  - 40 <= affinity < 70 => neutral
  - affinity < 40 => hostile
- Input keyword signals adjust affinity (bounded to 0..100), then re-evaluate mode.
- LLM does expression only; it cannot override mode.

## 6. API Contract
- `POST /npc/respond`
  - Input: `npc_id`, `player_input`, optional `player_id`, `scene_id`
  - Output: `behavior_mode`, `affinity`, `response`, `reasoning_summary`, `references`
- `POST /npc/memory/add`
  - Input: `npc_id`, `content`, `importance`
  - Output: write status
- `GET /health`
  - Output: app + LLM reachability + index status

## 7. Error Handling
- LLM/Ollama unreachable: HTTP 503 with actionable message.
- Vector index missing: auto-initialize index.
- Validation errors: HTTP 422 via Pydantic models.

## 8. Frontend UX (Streamlit)
- NPC selector + current affinity/mode badges.
- Chat panel for user input and NPC response.
- Memory management form to add lore/experience entries.

## 9. Testing Strategy (MVP)
- Unit: rule engine thresholds and clamping.
- API: health endpoint.
- API integration (mocked graph/LLM): response schema and key fields.

## 10. Deployment Readiness
- Local run scripts for backend/frontend.
- Dockerfiles for backend/frontend as baseline for cloud deployment.
