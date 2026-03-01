from fastapi.testclient import TestClient

from main import app


def test_npc_respond_endpoint_schema(monkeypatch):
    import main as main_module

    observed = {}

    def fake_run_agent(payload):
        observed.update(payload)
        return {
            "behavior_mode": "neutral",
            "affinity": 50,
            "response": "测试回复",
            "reasoning_summary": "规则判定为中立",
            "references": ["旧日战斗记录"],
        }

    monkeypatch.setattr(main_module, "run_npc_agent", fake_run_agent)

    client = TestClient(app)
    response = client.post(
        "/npc/respond",
        json={
            "npc_id": "npc_1",
            "player_input": "你好",
            "provider": "qwen",
            "model_name": "qwen-plus",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["behavior_mode"] == "neutral"
    assert data["affinity"] == 50
    assert "response" in data
    assert "reasoning_summary" in data
    assert isinstance(data["references"], list)
    assert observed["provider"] == "qwen"
    assert observed["model_name"] == "qwen-plus"


def test_add_memory_endpoint(monkeypatch):
    import main as main_module

    def fake_add_memory(npc_id, content, importance):
        return {"status": "recorded", "doc_id": "abc123", "npc_id": npc_id}

    monkeypatch.setattr(main_module, "add_memory_entry", fake_add_memory)

    client = TestClient(app)
    response = client.post(
        "/npc/memory/add",
        json={"npc_id": "npc_1", "content": "世界观补充", "importance": 2},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "recorded"
    assert data["doc_id"] == "abc123"


def test_list_memory_endpoint(monkeypatch):
    import main as main_module

    def fake_list_memory(npc_id, limit):
        return {
            "npc_id": npc_id,
            "total": 1,
            "items": [
                {
                    "doc_id": "doc1",
                    "content": "北境战役情报",
                    "importance": 2,
                    "timestamp": "2026-03-01T10:00:00",
                }
            ],
        }

    monkeypatch.setattr(main_module, "list_memory_entries", fake_list_memory)

    client = TestClient(app)
    response = client.get("/npc/memory/list", params={"npc_id": "npc_1", "limit": 20})

    assert response.status_code == 200
    data = response.json()
    assert data["npc_id"] == "npc_1"
    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["doc_id"] == "doc1"


def test_delete_memory_endpoint(monkeypatch):
    import main as main_module

    def fake_delete_memory(npc_id, doc_id):
        return {"status": "deleted", "doc_id": doc_id, "npc_id": npc_id}

    monkeypatch.setattr(main_module, "delete_memory_entry", fake_delete_memory)

    client = TestClient(app)
    response = client.post("/npc/memory/delete", json={"npc_id": "npc_1", "doc_id": "doc1"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "deleted"
    assert data["doc_id"] == "doc1"
    assert data["npc_id"] == "npc_1"


def test_list_npc_endpoint(monkeypatch):
    import main as main_module

    def fake_list_npc_ids():
        return {"total": 2, "items": ["npc_1", "npc_2"]}

    monkeypatch.setattr(main_module, "list_npc_ids", fake_list_npc_ids)

    client = TestClient(app)
    response = client.get("/npc/list")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2
    assert data["items"] == ["npc_1", "npc_2"]


def test_rename_npc_endpoint(monkeypatch):
    import main as main_module

    def fake_rename_npc(old_npc_id, new_npc_id):
        return {"status": "renamed", "old_npc_id": old_npc_id, "new_npc_id": new_npc_id, "updated": 3}

    monkeypatch.setattr(main_module, "rename_npc_id", fake_rename_npc)

    client = TestClient(app)
    response = client.post(
        "/npc/rename",
        json={"old_npc_id": "npc_1", "new_npc_id": "npc_hero"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "renamed"
    assert data["old_npc_id"] == "npc_1"
    assert data["new_npc_id"] == "npc_hero"
    assert data["updated"] == 3


def test_world_group_bind_and_get_endpoint(monkeypatch):
    import main as main_module

    class FakeWorldStore:
        def bind_npc_group(self, npc_id, group_id):
            return {"npc_id": npc_id, "group_ids": [group_id], "status": "bound"}

        def get_npc_group(self, npc_id):
            return {"npc_id": npc_id, "group_ids": ["group_a", "group_b"]}

        def unbind_npc_group(self, npc_id, group_id):
            return {"npc_id": npc_id, "group_ids": ["group_b"], "status": "unbound"}

    monkeypatch.setattr(main_module, "world_store", FakeWorldStore())
    client = TestClient(app)

    bind_resp = client.post("/world/group/bind-npc", json={"npc_id": "npc_1", "group_id": "group_a"})
    assert bind_resp.status_code == 200
    assert bind_resp.json()["status"] == "bound"
    assert bind_resp.json()["group_ids"] == ["group_a"]

    get_resp = client.get("/world/group/get-npc", params={"npc_id": "npc_1"})
    assert get_resp.status_code == 200
    assert get_resp.json()["group_ids"] == ["group_a", "group_b"]

    unbind_resp = client.post("/world/group/unbind-npc", json={"npc_id": "npc_1", "group_id": "group_a"})
    assert unbind_resp.status_code == 200
    assert unbind_resp.json()["group_ids"] == ["group_b"]


def test_world_doc_list_endpoint(monkeypatch):
    import main as main_module

    class FakeWorldStore:
        def list_documents(self, group_id=None):
            return {"total": 1, "items": [{"doc_id": "d1", "group_id": group_id or "g1"}]}

    monkeypatch.setattr(main_module, "world_store", FakeWorldStore())
    client = TestClient(app)
    resp = client.get("/world/doc/list", params={"group_id": "g1"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["doc_id"] == "d1"


def test_world_doc_delete_endpoint(monkeypatch):
    import main as main_module

    class FakeWorldStore:
        def delete_document(self, doc_id):
            return {"doc_id": doc_id, "status": "deleted"}

    monkeypatch.setattr(main_module, "world_store", FakeWorldStore())
    client = TestClient(app)
    resp = client.post("/world/doc/delete", json={"doc_id": "d1"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "deleted"


def test_world_doc_import_endpoint(monkeypatch):
    import main as main_module

    def fake_import_world_doc(group_id, filename, content):
        return {
            "doc_id": "w1",
            "group_id": group_id,
            "filename": filename,
            "imported_at": "2026-03-01T12:00:00",
            "chunks": 3,
        }

    monkeypatch.setattr(main_module, "import_world_doc", fake_import_world_doc)
    client = TestClient(app)
    resp = client.post(
        "/world/doc/import",
        data={"group_id": "g1"},
        files={"file": ("lore.txt", b"abc", "text/plain")},
    )
    assert resp.status_code == 200
    assert resp.json()["doc_id"] == "w1"


def test_world_group_list_endpoint(monkeypatch):
    import main as main_module

    class FakeWorldStore:
        def list_groups(self):
            return {"total": 1, "items": [{"group_id": "g1", "doc_count": 2, "npc_count": 1}]}

    monkeypatch.setattr(main_module, "world_store", FakeWorldStore())
    client = TestClient(app)
    resp = client.get("/world/group/list")
    assert resp.status_code == 200
    assert resp.json()["items"][0]["group_id"] == "g1"
