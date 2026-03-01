from __future__ import annotations

from collections.abc import Callable
from ipaddress import ip_address
from urllib.parse import urlparse

DEFAULT_BACKEND_URL = "http://localhost:8000"
PROVIDER_OPTIONS = ["ollama", "openai", "deepseek", "qwen", "anthropic"]


def resolve_backend_settings(
    env_backend_url: str | None,
    secret_reader: Callable[[], str | None],
) -> tuple[str, str]:
    if env_backend_url:
        return env_backend_url, "env"

    try:
        secret_url = secret_reader()
    except Exception:
        return DEFAULT_BACKEND_URL, "无secret"

    if secret_url:
        return secret_url, "secret"

    return DEFAULT_BACKEND_URL, "无secret"


def should_show_secret_notice(secret_status: str, backend_url: str) -> bool:
    if secret_status != "无secret":
        return False
    return not _is_local_backend_url(backend_url)


def _is_local_backend_url(backend_url: str) -> bool:
    parsed = urlparse(backend_url)
    host = parsed.hostname
    if not host:
        return False
    if host in {"localhost", "0.0.0.0"}:
        return True
    try:
        addr = ip_address(host)
    except ValueError:
        return host.endswith(".local")
    return addr.is_loopback or addr.is_private


def parse_bool_flag(raw_value: str | None, default: bool) -> bool:
    if raw_value is None:
        return default
    normalized = raw_value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    return default


def normalize_provider(provider: str | None) -> str:
    if not provider:
        return "ollama"
    norm = provider.strip().lower()
    return norm if norm in PROVIDER_OPTIONS else "ollama"


def default_models() -> dict[str, str]:
    return {
        "ollama": "qwen3-vl:8b",
        "openai": "gpt-4o-mini",
        "deepseek": "deepseek-chat",
        "qwen": "qwen-plus",
        "anthropic": "claude-3-5-sonnet-20241022",
    }
