from backend.app.llm_factory import normalize_provider, provider_defaults


def test_normalize_provider_defaults_to_ollama_on_unknown():
    assert normalize_provider(None) == "ollama"
    assert normalize_provider("unknown") == "ollama"


def test_normalize_provider_supported_values():
    assert normalize_provider("openai") == "openai"
    assert normalize_provider("deepseek") == "deepseek"
    assert normalize_provider("qwen") == "qwen"
    assert normalize_provider("anthropic") == "anthropic"
    assert normalize_provider("ollama") == "ollama"


def test_provider_defaults_contains_expected_keys():
    defaults = provider_defaults()
    assert defaults["ollama"]
    assert defaults["openai"]
    assert defaults["deepseek"]
    assert defaults["qwen"]
    assert defaults["anthropic"]
