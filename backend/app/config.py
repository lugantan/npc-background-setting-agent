from __future__ import annotations

import os

from pydantic import BaseModel


class Settings(BaseModel):
    app_name: str = "NPC_INFO_AGENT"

    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "qwen3-vl:8b")
    ollama_api_key: str = os.getenv("OLLAMA_API_KEY", "ollama")

    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")

    deepseek_base_url: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
    deepseek_model: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    deepseek_api_key: str = os.getenv("DEEPSEEK_API_KEY", "")

    qwen_base_url: str = os.getenv(
        "QWEN_BASE_URL",
        os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
    )
    qwen_model: str = os.getenv("QWEN_MODEL", "qwen-plus")
    qwen_api_key: str = os.getenv("QWEN_API_KEY", os.getenv("DASHSCOPE_API_KEY", ""))

    anthropic_model: str = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")

    index_path: str = os.getenv("INDEX_PATH", "faiss_npc_index")
    world_index_path: str = os.getenv("WORLD_INDEX_PATH", "faiss_world_index")
    world_mapping_path: str = os.getenv("WORLD_MAPPING_PATH", "data/world_mapping.json")


settings = Settings()
