# NPC Agent Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a runnable LangGraph-based NPC behavior agent backend with FastAPI and a Streamlit frontend, using local Ollama.

**Architecture:** Create a `backend` service that runs a rule+LLM LangGraph pipeline with FAISS memory, and a `frontend` Streamlit client calling backend APIs. Keep components decoupled by HTTP contract while sharing local runtime assumptions.

**Tech Stack:** Python 3.11+, FastAPI, LangGraph/LangChain, FAISS, Streamlit, pytest, Uvicorn.

---

### Task 1: Project scaffolding and dependencies

**Files:**
- Create: `backend/app/main.py`
- Create: `backend/app/models.py`
- Create: `backend/app/config.py`
- Create: `backend/app/rules.py`
- Create: `backend/app/memory_store.py`
- Create: `backend/app/graph.py`
- Create: `frontend/app.py`
- Create: `tests/test_rules.py`
- Create: `tests/test_api_health.py`
- Create: `tests/test_api_respond_mocked.py`
- Create: `requirements.txt`
- Create: `run_backend.sh`
- Create: `run_frontend.sh`
- Create: `Dockerfile.backend`
- Create: `Dockerfile.frontend`

**Step 1: Write failing test**
Create `tests/test_rules.py` with threshold expectations for mode selection and affinity clamp.

**Step 2: Run test to verify it fails**
Run: `pytest tests/test_rules.py -v`
Expected: FAIL because `backend/app/rules.py` does not exist.

**Step 3: Write minimal implementation**
Create `backend/app/rules.py` with `evaluate_behavior_mode()` and `apply_affinity_delta()`.

**Step 4: Run test to verify it passes**
Run: `pytest tests/test_rules.py -v`
Expected: PASS.

**Step 5: Commit**
`git add ... && git commit -m "feat: add npc behavior rules"`

### Task 2: Build FastAPI contract and health endpoint

**Files:**
- Modify: `backend/app/main.py`
- Modify: `backend/app/models.py`
- Modify: `backend/app/config.py`
- Test: `tests/test_api_health.py`

**Step 1: Write failing test**
Add health endpoint test expecting 200 and key fields.

**Step 2: Run test to verify it fails**
Run: `pytest tests/test_api_health.py -v`
Expected: FAIL because app/endpoint incomplete.

**Step 3: Write minimal implementation**
Implement app factory, `/health`, and config loader.

**Step 4: Run test to verify it passes**
Run: `pytest tests/test_api_health.py -v`
Expected: PASS.

**Step 5: Commit**
`git add ... && git commit -m "feat: add health endpoint and app bootstrap"`

### Task 3: Implement LangGraph response flow and `/npc/respond`

**Files:**
- Modify: `backend/app/graph.py`
- Modify: `backend/app/memory_store.py`
- Modify: `backend/app/main.py`
- Test: `tests/test_api_respond_mocked.py`

**Step 1: Write failing test**
Add API test for `/npc/respond` using monkeypatch to mock graph runner and asserting schema keys.

**Step 2: Run test to verify it fails**
Run: `pytest tests/test_api_respond_mocked.py -v`
Expected: FAIL due missing endpoint logic.

**Step 3: Write minimal implementation**
Implement state graph nodes: retrieve -> rule -> llm -> persist; wire endpoint to invoke graph.

**Step 4: Run test to verify it passes**
Run: `pytest tests/test_api_respond_mocked.py -v`
Expected: PASS.

**Step 5: Commit**
`git add ... && git commit -m "feat: implement npc respond workflow"`

### Task 4: Implement memory API and Streamlit UI

**Files:**
- Modify: `backend/app/main.py`
- Modify: `frontend/app.py`

**Step 1: Write failing test**
Add API coverage for `/npc/memory/add` basic success response (could be in `tests/test_api_respond_mocked.py`).

**Step 2: Run test to verify it fails**
Run: `pytest tests/test_api_respond_mocked.py -v`
Expected: FAIL for missing endpoint.

**Step 3: Write minimal implementation**
Add memory endpoint and Streamlit chat + memory form.

**Step 4: Run test to verify it passes**
Run: `pytest tests/test_api_respond_mocked.py -v`
Expected: PASS.

**Step 5: Commit**
`git add ... && git commit -m "feat: add memory endpoint and streamlit client"`

### Task 5: Local run scripts and containerization

**Files:**
- Modify: `run_backend.sh`
- Modify: `run_frontend.sh`
- Modify: `Dockerfile.backend`
- Modify: `Dockerfile.frontend`

**Step 1: Write failing check**
Run lint-style command checks for script executability and docker build syntax.

**Step 2: Run check to verify it fails if invalid**
Run: `bash -n run_backend.sh && bash -n run_frontend.sh`
Expected: PASS only after scripts are valid.

**Step 3: Write minimal implementation**
Complete startup scripts and Dockerfiles.

**Step 4: Run checks**
Run: `bash -n run_backend.sh && bash -n run_frontend.sh`
Expected: PASS.

**Step 5: Commit**
`git add ... && git commit -m "chore: add run scripts and dockerfiles"`

### Task 6: Final verification

**Files:**
- Verify: `tests/*.py`

**Step 1: Run full tests**
Run: `pytest -v`
Expected: PASS.

**Step 2: Smoke check backend startup**
Run: `uvicorn  main:app --port 8000 --reload`
Expected: startup succeeds.

**Step 3: Smoke check frontend startup**
Run: `streamlit run frontend/app.py --server.port 8501`
Expected: startup succeeds.

**Step 4: Commit**
`git add ... && git commit -m "test: verify npc agent mvp"`
