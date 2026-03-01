from __future__ import annotations

from typing import Any

from langchain_openai import ChatOpenAI

try:
    from .config import settings
except ImportError:
    from config import settings

SUPPORTED_PROVIDERS = {"ollama", "openai", "deepseek", "qwen", "anthropic"}


def normalize_provider(provider: str | None) -> str:
    if not provider:
        return "ollama"
    norm = provider.strip().lower()
    return norm if norm in SUPPORTED_PROVIDERS else "ollama"


def provider_defaults() -> dict[str, str]:
    return {
        "ollama": settings.ollama_model,
        "openai": settings.openai_model,
        "deepseek": settings.deepseek_model,
        "qwen": settings.qwen_model,
        "anthropic": settings.anthropic_model,
    }


def create_chat_model(provider: str | None, model_name: str | None, temperature: float = 0.4) -> Any:
    p = normalize_provider(provider)
    defaults = provider_defaults()
    model = model_name or defaults[p]

    if p == "ollama":
        return ChatOpenAI(
            base_url=settings.ollama_base_url,
            api_key=settings.ollama_api_key,
            model=model,
            temperature=temperature,
        )

    if p == "openai":
        if not settings.openai_api_key:
            raise RuntimeError("Missing OPENAI_API_KEY")
        return ChatOpenAI(
            base_url=settings.openai_base_url,
            api_key=settings.openai_api_key,
            model=model,
            temperature=temperature,
        )

    if p == "deepseek":
        if not settings.deepseek_api_key:
            raise RuntimeError("Missing DEEPSEEK_API_KEY")
        return ChatOpenAI(
            base_url=settings.deepseek_base_url,
            api_key=settings.deepseek_api_key,
            model=model,
            temperature=temperature,
        )

    if p == "qwen":
        if not settings.qwen_api_key:
            raise RuntimeError("Missing QWEN_API_KEY or DASHSCOPE_API_KEY")
        return ChatOpenAI(
            base_url=settings.qwen_base_url,
            api_key=settings.qwen_api_key,
            model=model,
            temperature=temperature,
        )

    # anthropic
    if not settings.anthropic_api_key:
        raise RuntimeError("Missing ANTHROPIC_API_KEY")
    try:
        from langchain_anthropic import ChatAnthropic
    except Exception as exc:  # pragma: no cover
        raise RuntimeError("Missing dependency: langchain-anthropic") from exc

    return ChatAnthropic(
        api_key=settings.anthropic_api_key,
        model=model,
        temperature=temperature,
    )
