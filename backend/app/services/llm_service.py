"""Provider selection and configuration for LLM requests."""

import math
from typing import Any, Mapping, Optional, Union
from urllib.parse import urlparse

from app.services.llm_errors import LLMServiceError
from app.services.providers.gemini import GeminiProvider
from app.services.providers.openai_compatible import OpenAICompatibleProvider


def _required_setting(config: Mapping[str, Any], key: str) -> str:
    value = config.get(key)
    if not isinstance(value, str) or not value.strip():
        raise LLMServiceError(
            f"{key} must be configured in the backend environment.",
            "LLM_CONFIGURATION_ERROR",
            503,
        )
    return value.strip()


def _optional_base_url(config: Mapping[str, Any]) -> Optional[str]:
    value = config.get("LLM_BASE_URL", "")
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise LLMServiceError(
            "LLM_BASE_URL must be a valid HTTPS URL.",
            "LLM_CONFIGURATION_ERROR",
            503,
        )
    base_url = value.strip()
    parsed_url = urlparse(base_url)
    is_loopback_http = (
        parsed_url.scheme == "http"
        and parsed_url.hostname is not None
        and parsed_url.hostname.lower() in {"localhost", "127.0.0.1", "::1"}
    )
    if (
        (parsed_url.scheme != "https" and not is_loopback_http)
        or not parsed_url.netloc
        or parsed_url.username is not None
        or parsed_url.password is not None
    ):
        raise LLMServiceError(
            "LLM_BASE_URL must use HTTPS; HTTP is allowed only for a local loopback service.",
            "LLM_CONFIGURATION_ERROR",
            503,
        )
    return base_url


def create_llm_provider(
    config: Mapping[str, Any],
) -> Union[GeminiProvider, OpenAICompatibleProvider]:
    provider_value = config.get("LLM_PROVIDER")
    if not isinstance(provider_value, str) or not provider_value.strip():
        raise LLMServiceError(
            "LLM_PROVIDER must be configured in the backend environment.",
            "LLM_CONFIGURATION_ERROR",
            503,
        )
    provider_name = provider_value.strip().lower()
    if provider_name not in {"gemini", "openai", "openai_compatible"}:
        raise LLMServiceError(
            "The configured LLM provider is not supported.",
            "LLM_UNSUPPORTED_PROVIDER",
            503,
        )

    api_key = _required_setting(config, "LLM_API_KEY")
    model = _required_setting(config, "LLM_MODEL")
    base_url = _optional_base_url(config)
    if provider_name == "openai_compatible" and base_url is None:
        raise LLMServiceError(
            "LLM_BASE_URL is required for the openai_compatible provider.",
            "LLM_CONFIGURATION_ERROR",
            503,
        )

    timeout_value = config.get("LLM_TIMEOUT_SECONDS", 30)
    try:
        timeout = float(timeout_value)
    except (TypeError, ValueError) as error:
        raise LLMServiceError(
            "LLM_TIMEOUT_SECONDS must be a positive number no greater than 300.",
            "LLM_CONFIGURATION_ERROR",
            503,
        ) from error
    if not math.isfinite(timeout) or timeout <= 0 or timeout > 300:
        raise LLMServiceError(
            "LLM_TIMEOUT_SECONDS must be a positive number no greater than 300.",
            "LLM_CONFIGURATION_ERROR",
            503,
        )

    if provider_name == "gemini":
        return GeminiProvider(
            api_key=api_key,
            model=model,
            timeout=timeout,
        )

    return OpenAICompatibleProvider(
        api_key=api_key,
        model=model,
        timeout=timeout,
        base_url=base_url,
    )


def request_json_completion(
    config: Mapping[str, Any],
    system_prompt: str,
    user_prompt: str,
) -> str:
    provider = create_llm_provider(config)
    return provider.generate_json(system_prompt, user_prompt)
