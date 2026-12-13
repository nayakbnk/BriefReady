"""Google Gemini API adapter using the official google-genai SDK."""

import logging
import re
from typing import Any, Optional

from app.schemas.analysis_response import ANALYSIS_RESPONSE_JSON_SCHEMA
from app.services.llm_errors import LLMServiceError

logger = logging.getLogger(__name__)

_KEY_REDACTION_PATTERN = re.compile(
    r"(AIza[0-9A-Za-z_-]{10,}|sk-[0-9A-Za-z_-]{10,}|([?&]key=)[^&\s]+)"
)


def _scrub_diagnostic_text(value: Any, limit: int = 300) -> str:
    if not isinstance(value, str):
        return ""
    scrubbed = _KEY_REDACTION_PATTERN.sub(
        lambda match: f"{match.group(2)}<REDACTED>" if match.group(2) else "<REDACTED>",
        value,
    )
    compact = " ".join(scrubbed.split())
    return compact[:limit]


def _extract_error_reason(details: Any) -> Optional[str]:
    if not isinstance(details, dict):
        return None
    error_body = details.get("error")
    if not isinstance(error_body, dict):
        return None
    nested = error_body.get("details")
    if not isinstance(nested, list):
        return None
    for entry in nested:
        if isinstance(entry, dict) and isinstance(entry.get("reason"), str):
            return entry["reason"]
    return None


class GeminiProvider:
    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: float,
        sdk: Any = None,
        types_module: Any = None,
        errors_module: Any = None,
        httpx_module: Any = None,
        client: Any = None,
    ) -> None:
        if sdk is None or types_module is None or errors_module is None:
            try:
                from google import genai
                from google.genai import errors as genai_errors
                from google.genai import types as genai_types
            except ImportError as error:
                raise LLMServiceError(
                    "The configured LLM provider dependency is unavailable on the server.",
                    "LLM_DEPENDENCY_MISSING",
                    503,
                ) from error
            sdk = sdk or genai
            types_module = types_module or genai_types
            errors_module = errors_module or genai_errors

        if httpx_module is None:
            try:
                import httpx as httpx_module
            except ImportError:
                httpx_module = None

        self._sdk = sdk
        self._types = types_module
        self._errors = errors_module
        self._httpx = httpx_module
        self._model = model

        if client is None:
            client_class = getattr(sdk, "Client", None)
            if client_class is None:
                raise LLMServiceError(
                    "The configured LLM provider is unavailable on the server.",
                    "LLM_PROVIDER_UNAVAILABLE",
                    503,
                )

            http_options_class = getattr(types_module, "HttpOptions", None)
            client_options: dict[str, Any] = {"api_key": api_key}
            if http_options_class is not None:
                timeout_ms = max(1, int(round(timeout * 1000)))
                client_options["http_options"] = http_options_class(timeout=timeout_ms)

            try:
                client = client_class(**client_options)
            except (TypeError, ValueError) as error:
                raise LLMServiceError(
                    "The LLM provider configuration is invalid. Check the backend settings.",
                    "LLM_CONFIGURATION_ERROR",
                    503,
                ) from error

        self._client = client

    def _map_api_error(self, error: Exception) -> LLMServiceError:
        status_code = getattr(error, "code", None)
        status_text = str(getattr(error, "status", "") or "").strip().upper()
        details = getattr(error, "details", None)
        error_reason = _extract_error_reason(details)
        raw_message = getattr(error, "message", None)
        if raw_message is None and isinstance(details, dict):
            error_body = details.get("error")
            if isinstance(error_body, dict):
                raw_message = error_body.get("message")
        diagnostic_message = _scrub_diagnostic_text(raw_message)

        is_invalid_api_key = (
            error_reason == "API_KEY_INVALID"
            or "api key not valid" in diagnostic_message.lower()
            or "api_key_invalid" in diagnostic_message.lower()
        )

        if status_code in {408, 504} or status_text == "DEADLINE_EXCEEDED":
            mapped = LLMServiceError(
                "The LLM provider timed out. Please try again.",
                "LLM_TIMEOUT",
                504,
            )
        elif (
            status_code in {401, 403}
            or status_text in {"UNAUTHENTICATED", "PERMISSION_DENIED"}
            or is_invalid_api_key
        ):
            mapped = LLMServiceError(
                "The LLM provider rejected its backend credentials. Check LLM_API_KEY.",
                "LLM_AUTHENTICATION_ERROR",
                502,
            )
        elif status_code == 429 or status_text == "RESOURCE_EXHAUSTED":
            mapped = LLMServiceError(
                "The LLM provider is temporarily rate limiting requests. Please try again later.",
                "LLM_RATE_LIMITED",
                503,
            )
        elif status_code in {400, 404} or status_text in {
            "INVALID_ARGUMENT",
            "NOT_FOUND",
        }:
            mapped = LLMServiceError(
                "The LLM provider rejected the configured model or request. Check LLM_MODEL.",
                "LLM_PROVIDER_CONFIGURATION_ERROR",
                502,
            )
        else:
            mapped = LLMServiceError(
                "The LLM provider could not complete the analysis. Please try again later.",
                "LLM_PROVIDER_ERROR",
                502,
            )

        logger.warning(
            "Gemini API request failed: category=%s exception=%s model=%s http_code=%s api_status=%s reason=%s detail=%s",
            mapped.code,
            type(error).__name__,
            self._model,
            status_code,
            status_text or None,
            error_reason,
            diagnostic_message or None,
        )
        return mapped

    def _extract_response_text(self, response: Any) -> Optional[str]:
        text = getattr(response, "text", None)
        if isinstance(text, str) and text.strip():
            return text

        candidates = getattr(response, "candidates", None)
        if not isinstance(candidates, (list, tuple)) or not candidates:
            return None

        content = getattr(candidates[0], "content", None)
        parts = getattr(content, "parts", None)
        if not isinstance(parts, (list, tuple)):
            return None

        collected = [
            part_text
            for part in parts
            if not getattr(part, "thought", False)
            for part_text in [getattr(part, "text", None)]
            if isinstance(part_text, str) and part_text
        ]
        joined = "".join(collected)
        return joined if joined.strip() else None

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        models = getattr(self._client, "models", None)
        generate_content = getattr(models, "generate_content", None)
        config_class = getattr(self._types, "GenerateContentConfig", None)
        if not callable(generate_content) or config_class is None:
            raise LLMServiceError(
                "The configured LLM provider returned an unsupported client interface.",
                "LLM_PROVIDER_UNAVAILABLE",
                503,
            )

        config_kwargs: dict[str, Any] = {
            "system_instruction": system_prompt,
            "response_mime_type": "application/json",
            "temperature": 0.1,
        }
        if "projectOverview" in system_prompt and "confirmedRequirements" in system_prompt:
            config_kwargs["response_json_schema"] = ANALYSIS_RESPONSE_JSON_SCHEMA

        try:
            config = config_class(**config_kwargs)
        except (TypeError, ValueError):
            config_kwargs.pop("response_json_schema", None)
            config = config_class(**config_kwargs)

        api_error_class = getattr(self._errors, "APIError", None)
        timeout_exceptions: list[type[BaseException]] = [TimeoutError]
        connection_exceptions: list[type[BaseException]] = [ConnectionError, OSError]
        if self._httpx is not None:
            timeout_exc = getattr(self._httpx, "TimeoutException", None)
            if isinstance(timeout_exc, type) and issubclass(timeout_exc, BaseException):
                timeout_exceptions.append(timeout_exc)
            http_error = getattr(self._httpx, "HTTPError", None)
            if isinstance(http_error, type) and issubclass(http_error, BaseException):
                connection_exceptions.append(http_error)

        try:
            response = generate_content(
                model=self._model,
                contents=user_prompt,
                config=config,
            )
        except tuple(timeout_exceptions) as error:
            logger.warning(
                "Gemini API request failed: category=LLM_TIMEOUT exception=%s model=%s",
                type(error).__name__,
                self._model,
            )
            raise LLMServiceError(
                "The LLM provider timed out. Please try again.",
                "LLM_TIMEOUT",
                504,
            ) from error
        except tuple(connection_exceptions) as error:
            logger.warning(
                "Gemini API request failed: category=LLM_CONNECTION_ERROR exception=%s model=%s",
                type(error).__name__,
                self._model,
            )
            raise LLMServiceError(
                "The LLM provider could not be reached. Please try again later.",
                "LLM_CONNECTION_ERROR",
                502,
            ) from error
        except Exception as error:
            if (
                isinstance(api_error_class, type)
                and issubclass(api_error_class, BaseException)
                and isinstance(error, api_error_class)
            ):
                raise self._map_api_error(error) from error
            logger.error(
                "Gemini API request failed: category=LLM_PROVIDER_ERROR exception=%s model=%s",
                type(error).__name__,
                self._model,
            )
            raise LLMServiceError(
                "The LLM provider could not complete the analysis. Please try again later.",
                "LLM_PROVIDER_ERROR",
                502,
            ) from error

        text = self._extract_response_text(response)
        if not text:
            logger.warning(
                "Gemini API request failed: category=LLM_EMPTY_RESPONSE model=%s",
                self._model,
            )
            raise LLMServiceError(
                "The LLM provider returned an empty response.",
                "LLM_EMPTY_RESPONSE",
                502,
            )
        return text
