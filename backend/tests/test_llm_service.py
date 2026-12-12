import pytest

from app.services.llm_errors import LLMServiceError
from app.services.llm_service import create_llm_provider


def configured_settings():
    return {
        "LLM_PROVIDER": "openai",
        "LLM_API_KEY": "test-key-not-used",
        "LLM_MODEL": "test-model",
        "LLM_BASE_URL": "",
        "LLM_TIMEOUT_SECONDS": "30",
    }


@pytest.mark.parametrize(
    ("settings", "expected_code"),
    [
        ({}, "LLM_CONFIGURATION_ERROR"),
        ({"LLM_PROVIDER": "unknown"}, "LLM_UNSUPPORTED_PROVIDER"),
        (
            {
                **configured_settings(),
                "LLM_MODEL": "",
            },
            "LLM_CONFIGURATION_ERROR",
        ),
        (
            {
                **configured_settings(),
                "LLM_API_KEY": "",
            },
            "LLM_CONFIGURATION_ERROR",
        ),
        (
            {
                **configured_settings(),
                "LLM_TIMEOUT_SECONDS": "not-a-number",
            },
            "LLM_CONFIGURATION_ERROR",
        ),
        (
            {
                **configured_settings(),
                "LLM_TIMEOUT_SECONDS": "301",
            },
            "LLM_CONFIGURATION_ERROR",
        ),
        (
            {
                **configured_settings(),
                "LLM_BASE_URL": "http://example.invalid/v1",
            },
            "LLM_CONFIGURATION_ERROR",
        ),
    ],
)
def test_invalid_or_missing_provider_settings_are_rejected(settings, expected_code):
    with pytest.raises(LLMServiceError) as error:
        create_llm_provider(settings)

    assert error.value.code == expected_code
    assert error.value.status_code == 503


def test_openai_compatible_provider_requires_a_base_url():
    settings = configured_settings()
    settings["LLM_PROVIDER"] = "openai_compatible"

    with pytest.raises(LLMServiceError, match="LLM_BASE_URL is required"):
        create_llm_provider(settings)


def test_local_loopback_http_is_allowed_for_compatible_development_services(monkeypatch):
    settings = configured_settings()
    settings.update(
        {
            "LLM_PROVIDER": "openai_compatible",
            "LLM_BASE_URL": "http://localhost:1234/v1",
        }
    )

    from app.services import llm_service

    monkeypatch.setattr(
        llm_service,
        "OpenAICompatibleProvider",
        lambda **options: options,
    )
    provider_options = create_llm_provider(settings)

    assert provider_options["base_url"] == "http://localhost:1234/v1"


def test_gemini_provider_is_selected_without_requiring_base_url(monkeypatch):
    settings = {
        "LLM_PROVIDER": "gemini",
        "LLM_API_KEY": "test-key-not-used",
        "LLM_MODEL": "gemini-2.5-flash",
        "LLM_BASE_URL": "",
        "LLM_TIMEOUT_SECONDS": "45",
    }

    from app.services import llm_service

    monkeypatch.setattr(
        llm_service,
        "GeminiProvider",
        lambda **options: options,
    )
    provider_options = create_llm_provider(settings)

    assert provider_options == {
        "api_key": "test-key-not-used",
        "model": "gemini-2.5-flash",
        "timeout": 45.0,
    }
