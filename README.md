# NPC_INFO_AGENT

基于 `Python + FastAPI + LangGraph + Streamlit` 的可本地部署项目，用于：
- 与 NPC 对话（规则 + LLM 混合决策）
- 写入/查看 NPC 记忆
- 维护世界观文档（RAG）
- 将 NPC 绑定到世界观分组并检索分组文档

## 1. 核心功能

- `NPC 对话`：先走规则引擎计算好感度与行为模式，再调用 LLM 生成回复。
- `记忆管理`：
  - 写入记忆：`/npc/memory/add`
  - 查看记忆：`/npc/memory/list`
  - NPC 列表：`/npc/list`
  - NPC 重命名：`/npc/rename`
- `世界观管理`：
  - 导入文档（`txt/md/docx`）：`/world/doc/import`
  - 查看文档列表：`/world/doc/list`
  - 绑定 NPC -> 分组：`/world/group/bind-npc`
  - 查询 NPC 绑定分组：`/world/group/get-npc`
- `多模型支持`：`ollama / openai / deepseek / qwen / anthropic`。
- `前端容错`：当分组/世界观不存在时，界面按“当前未设置”展示，不会白屏。

## 2. 代码构成与逻辑

### 后端

- [backend/app/main.py](/home/lugan/mysoftware/ragdemo/backend/app/main.py)
  - FastAPI 入口，注册所有 API。
  - 负责请求参数校验、调用 graph/store、返回统一响应。

- [backend/app/graph.py](/home/lugan/mysoftware/ragdemo/backend/app/graph.py)
  - LangGraph 主流程：`retrieve_memory -> rule_evaluate -> llm_generate -> persist_memory`。
  - 从 NPC 记忆 + 世界观分组文档中检索上下文，组合后交给 LLM。

- [backend/app/rules.py](/home/lugan/mysoftware/ragdemo/backend/app/rules.py)
  - 规则层（关键词命中）计算好感度增减，映射行为模式：`friendly/neutral/hostile`。

- [backend/app/llm_factory.py](/home/lugan/mysoftware/ragdemo/backend/app/llm_factory.py)
  - Provider 归一化与模型实例构建。
  - Ollama 走 OpenAI 兼容接口；Anthropic 使用 `langchain-anthropic`。

- [backend/app/memory_store.py](/home/lugan/mysoftware/ragdemo/backend/app/memory_store.py)
  - NPC 记忆向量库（FAISS），支持写入、检索、列出、重命名 NPC ID。

- [backend/app/world_store.py](/home/lugan/mysoftware/ragdemo/backend/app/world_store.py)
  - 世界观向量库 + 分组映射管理。
  - `data/world_mapping.json` 持久化 `npc_to_group/group_docs/doc_registry`。

- [backend/app/models.py](/home/lugan/mysoftware/ragdemo/backend/app/models.py)
  - 所有 API 的 Pydantic 请求/响应模型。

### 前端

- [frontend/app.py](/home/lugan/mysoftware/ragdemo/frontend/app.py)
  - Streamlit 页面与交互状态管理。
  - 侧边栏支持 NPC 选择/重命名、Provider/模型切换。
  - 世界观区域在折叠面板中，支持导入、列表、绑定分组、查询分组。

- [frontend/config.py](/home/lugan/mysoftware/ragdemo/frontend/config.py)
  - 后端地址解析、`secret` 回退、默认模型配置、布尔开关解析。

- [frontend/ui_state.py](/home/lugan/mysoftware/ragdemo/frontend/ui_state.py)
  - 纯状态辅助函数（清空输入、显示判断、404 判断等）。

## 3. 运行前准备

### 环境要求

- Python `3.10+`（建议 3.12）
- 本地可用 Ollama（若使用本地模型）
- Linux/macOS（Windows 可按等价命令执行）

### 安装依赖

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### （可选）准备本地 Ollama 模型

```bash
ollama pull qwen3-vl:8b
# 或你自己的模型，例如：
# ollama pull qwen3-v1:8b
```

若要改默认模型，可设置环境变量：

```bash
export OLLAMA_MODEL=qwen3-v1:8b
```

## 4. 启动方式

### 方式 A：一行命令启动前后端（推荐）

```bash
./run_dev.sh
```

- 前端默认地址：`http://localhost:8501`
- 后端默认地址：`http://localhost:8000`

### 方式 B：分开启动

终端 1（后端）：

```bash
./run_backend.sh
```

终端 2（前端）：

```bash
./run_frontend.sh
```

也可直接：

```bash
.venv/bin/streamlit run streamlit_app.py
```

## 5. 常用配置

参考 [.env.example](/home/lugan/mysoftware/ragdemo/.env.example)：

- `MODEL_PROVIDER=ollama`
- `OLLAMA_BASE_URL=http://localhost:11434/v1`
- `OLLAMA_MODEL=qwen3-vl:8b`
- `BACKEND_URL=http://localhost:8000`
- `SHOW_MEMORY_ENTRY=1`
- `BACKEND_RELOAD=0`

支持的 provider：
- `ollama`
- `openai`
- `deepseek`
- `qwen`
- `anthropic`

## 6. 常见问题

- `404 /world/*`：
  - 通常是 8000 端口上运行了旧后端。
  - 直接重启：`./run_backend.sh`（脚本会先清理占用 8000 的旧进程）。
  - 可检查：`curl http://localhost:8000/openapi.json` 是否包含 `/world/doc/list` 等路由。

- `streamlit run` 提示找不到 `streamlit_app.py`：
  - 请在项目根目录执行，或使用 `./run_frontend.sh`。

- 未配置 secret：
  - 本地模式会回退 `http://localhost:8000`，并在界面显示 `无secret` 状态。

## 7. 测试

```bash
PYTHONPATH=. .venv/bin/pytest -q
```

关键测试文件：
- [tests/test_api_respond_mocked.py](/home/lugan/mysoftware/ragdemo/tests/test_api_respond_mocked.py)
- [tests/test_frontend_state.py](/home/lugan/mysoftware/ragdemo/tests/test_frontend_state.py)
- [tests/test_api_health.py](/home/lugan/mysoftware/ragdemo/tests/test_api_health.py)
