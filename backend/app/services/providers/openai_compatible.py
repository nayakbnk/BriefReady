"""OpenAI Chat Completions adapter, also usable with compatible API endpoints."""

from typing import Any, Optional

from app.services.llm_errors import LLMServiceError


class OpenAICompatibleProvider:
    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: float,
        base_url: Optional[str] = None,
        sdk: Any = None,
        client: Any = None,
    ) -> None:
        if sdk is None:
            try:
                import openai as sdk
            except ImportError as error:
                raise LLMServiceError(
                    "The configured LLM provider dependency is unavailable on the server.",
                    "LLM_DEPENDENCY_MISSING",
                    503,
                ) from error

        self._sdk = sdk
        self._model = model
        if client is None:
            client_class = getattr(sdk, "OpenAI", None)
            if client_class is None:
                raise LLMServiceError(
                    "The configured LLM provider is unavailable on the server.",
                    "LLM_PROVIDER_UNAVAILABLE",
                    503,
                )

            client_options = {
                "api_key": api_key,
                "timeout": timeout,
                "max_retries": 0,
            }
            if base_url:
                client_options["base_url"] = base_url
            try:
                client = client_class(**client_options)
            except (TypeError, ValueError) as error:
                raise LLMServiceError(
                    "The LLM provider configuration is invalid. Check the backend settings.",
                    "LLM_CONFIGURATION_ERROR",
                    503,
                ) from error
        self._client = client

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        chat = getattr(self._client, "chat", None)
        completions = getattr(chat, "completions", None)
        create_completion = getattr(completions, "create", None)
        if not callable(create_completion):
            raise LLMServiceError(
                "The configured LLM provider returned an unsupported client interface.",
                "LLM_PROVIDER_UNAVAILABLE",
                503,
            )

        try:
            response = create_completion(
                model=self._model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
            )
        except self._sdk.APITimeoutError as error:
            raise LLMServiceError(
                "The LLM provider timed out. Please try again.",
                "LLM_TIMEOUT",
                504,
            ) from error
        except self._sdk.AuthenticationError as error:
            raise LLMServiceError(
                "The LLM provider rejected its backend credentials. Check LLM_API_KEY.",
                "LLM_AUTHENTICATION_ERROR",
                502,
            ) from error
        except self._sdk.RateLimitError as error:
            raise LLMServiceError(
                "The LLM provider is temporarily rate limiting requests. Please try again later.",
                "LLM_RATE_LIMITED",
                503,
            ) from error
        except self._sdk.BadRequestError as error:
            raise LLMServiceError(
                "The LLM provider rejected the configured model or request. Check LLM_MODEL and LLM_BASE_URL.",
                "LLM_PROVIDER_CONFIGURATION_ERROR",
                502,
            ) from error
        except self._sdk.APIConnectionError as error:
            raise LLMServiceError(
                "The LLM provider could not be reached. Please try again later.",
                "LLM_CONNECTION_ERROR",
                502,
            ) from error
        except self._sdk.APIError as error:
            raise LLMServiceError(
                "The LLM provider could not complete the analysis. Please try again later.",
                "LLM_PROVIDER_ERROR",
                502,
            ) from error

        choices = getattr(response, "choices", None)
        if not isinstance(choices, (list, tuple)) or not choices:
            raise LLMServiceError(
                "The LLM provider returned an empty response.",
                "LLM_EMPTY_RESPONSE",
                502,
            )

        message = getattr(choices[0], "message", None)
        content = getattr(message, "content", None)
        if not isinstance(content, str) or not content.strip():
            raise LLMServiceError(
                "The LLM provider returned an empty response.",
                "LLM_EMPTY_RESPONSE",
                502,
            )
        return content
