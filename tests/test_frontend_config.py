from frontend.config import (
    PROVIDER_OPTIONS,
    DEFAULT_BACKEND_URL,
    default_models,
    normalize_provider,
    parse_bool_flag,
    resolve_backend_settings,
    should_show_secret_notice,
)


def test_resolve_backend_settings_without_secret_returns_wusecret():
    def secret_reader():
        raise RuntimeError("no secrets")

    url, source = resolve_backend_settings(None, secret_reader)
    assert url == DEFAULT_BACKEND_URL
    assert source == "无secret"


def test_resolve_backend_settings_with_secret():
    url, source = resolve_backend_settings(None, lambda: "http://localhost:9000")
    assert url == "http://localhost:9000"
    assert source == "secret"


def test_env_backend_url_takes_priority():
    url, source = resolve_backend_settings("http://localhost:7777", lambda: "http://localhost:9000")
    assert url == "http://localhost:7777"
    assert source == "env"


def test_should_not_show_secret_notice_for_local_backend_without_secret():
    assert should_show_secret_notice("无secret", "http://localhost:8000") is False
    assert should_show_secret_notice("无secret", "http://127.0.0.1:8000") is False


def test_should_show_secret_notice_for_remote_backend_without_secret():
    assert should_show_secret_notice("无secret", "https://api.example.com") is True


def test_should_not_show_secret_notice_when_secret_exists():
    assert should_show_secret_notice("secret", "https://api.example.com") is False


def test_parse_bool_flag():
    assert parse_bool_flag("1", default=False) is True
    assert parse_bool_flag("true", default=False) is True
    assert parse_bool_flag("yes", default=False) is True
    assert parse_bool_flag("0", default=True) is False
    assert parse_bool_flag("false", default=True) is False
    assert parse_bool_flag("off", default=True) is False
    assert parse_bool_flag(None, default=True) is True
    assert parse_bool_flag("invalid", default=False) is False


def test_normalize_provider():
    assert normalize_provider(None) == "ollama"
    assert normalize_provider("OPENAI") == "openai"
    assert normalize_provider("bad-provider") == "ollama"


def test_default_models_and_provider_options():
    models = default_models()
    for provider in PROVIDER_OPTIONS:
        assert provider in models
        assert models[provider]
