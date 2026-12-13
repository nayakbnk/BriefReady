from types import SimpleNamespace

import pytest

from app.services.llm_errors import LLMServiceError
from app.services.providers.gemini import GeminiProvider


class FakeAPIError(Exception):
    def __init__(self, message: str, *, code=None, status=None, details=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status = status
        self.details = details


class FakeTimeoutException(Exception):
    pass


class FakeHTTPError(Exception):
    pass


class FakeHttpx:
    TimeoutException = FakeTimeoutException
    HTTPError = FakeHTTPError


class FakeErrors:
    APIError = FakeAPIError


class FakeGenerateContentConfig:
    def __init__(self, **kwargs):
        self.kwargs = kwargs


class FakeHttpOptions:
    def __init__(self, **kwargs):
        self.kwargs = kwargs


class FakeTypes:
    GenerateContentConfig = FakeGenerateContentConfig
    HttpOptions = FakeHttpOptions


class FakeModels:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return self.response


def make_provider(models):
    client = SimpleNamespace(models=models)
    return GeminiProvider(
        api_key="test-key-not-used",
        model="gemini-2.5-flash",
        timeout=30,
        sdk=SimpleNamespace(),
        types_module=FakeTypes,
        errors_module=FakeErrors,
        httpx_module=FakeHttpx,
        client=client,
    )


def test_gemini_provider_initializes_client_with_millisecond_timeout():
    captured = {}

    class FakeClient:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    GeminiProvider(
        api_key="test-key-not-used",
        model="gemini-2.5-flash",
        timeout=12.5,
        sdk=SimpleNamespace(Client=FakeClient),
        types_module=FakeTypes,
        errors_module=FakeErrors,
        httpx_module=FakeHttpx,
    )

    assert captured["api_key"] == "test-key-not-used"
    assert isinstance(captured["http_options"], FakeHttpOptions)
    assert captured["http_options"].kwargs == {"timeout": 12500}


def test_gemini_provider_requests_json_and_returns_text():
    models = FakeModels(
        response=SimpleNamespace(text='{"projectOverview":"A website."}'),
    )
    provider = make_provider(models)

    result = provider.generate_json("system prompt", "user prompt")

    assert result == '{"projectOverview":"A website."}'
    assert len(models.calls) == 1
    call = models.calls[0]
    assert call["model"] == "gemini-2.5-flash"
    assert call["contents"] == "user prompt"
    assert isinstance(call["config"], FakeGenerateContentConfig)
    assert call["config"].kwargs["system_instruction"] == "system prompt"
    assert call["config"].kwargs["response_mime_type"] == "application/json"


def test_gemini_provider_falls_back_to_candidate_parts_when_text_is_none():
    models = FakeModels(
        response=SimpleNamespace(
            text=None,
            candidates=[
                SimpleNamespace(
                    content=SimpleNamespace(
                        parts=[SimpleNamespace(text='{"projectOverview":"Fallback."}'),]
                    )
                )
            ],
        )
    )
    provider = make_provider(models)

    assert provider.generate_json("system", "user") == '{"projectOverview":"Fallback."}'


def test_gemini_provider_rejects_empty_response():
    provider = make_provider(FakeModels(response=SimpleNamespace(text="  ", candidates=[])))

    with pytest.raises(LLMServiceError) as error:
        provider.generate_json("system", "user")

    assert error.value.code == "LLM_EMPTY_RESPONSE"
    assert error.value.status_code == 502


@pytest.mark.parametrize(
    ("provider_error", "expected_code", "expected_status"),
    [
        (
            FakeAPIError("private invalid key detail", code=401, status="UNAUTHENTICATED"),
            "LLM_AUTHENTICATION_ERROR",
            502,
        ),
        (
            FakeAPIError("private permission detail", code=403, status="PERMISSION_DENIED"),
            "LLM_AUTHENTICATION_ERROR",
            502,
        ),
        (
            FakeAPIError("private quota detail", code=429, status="RESOURCE_EXHAUSTED"),
            "LLM_RATE_LIMITED",
            503,
        ),
        (
            FakeAPIError("private bad model detail", code=404, status="NOT_FOUND"),
            "LLM_PROVIDER_CONFIGURATION_ERROR",
            502,
        ),
        (
            FakeAPIError("private deadline detail", code=504, status="DEADLINE_EXCEEDED"),
            "LLM_TIMEOUT",
            504,
        ),
        (
            FakeAPIError("private server detail", code=500, status="INTERNAL"),
            "LLM_PROVIDER_ERROR",
            502,
        ),
        (
            FakeTimeoutException("private socket timeout"),
            "LLM_TIMEOUT",
            504,
        ),
        (
            TimeoutError("private builtin timeout"),
            "LLM_TIMEOUT",
            504,
        ),
        (
            FakeHTTPError("private network error"),
            "LLM_CONNECTION_ERROR",
            502,
        ),
    ],
)
def test_gemini_provider_maps_errors_without_leaking_details(
    provider_error,
    expected_code,
    expected_status,
):
    provider = make_provider(FakeModels(error=provider_error))

    with pytest.raises(LLMServiceError) as error:
        provider.generate_json("system", "user")

    assert error.value.code == expected_code
    assert error.value.status_code == expected_status
    assert "private" not in error.value.message


def test_gemini_provider_maps_invalid_api_key_400_to_authentication_error():
    provider = make_provider(
        FakeModels(
            error=FakeAPIError(
                "API key not valid. Please pass a valid API key.",
                code=400,
                status="INVALID_ARGUMENT",
                details={
                    "error": {
                        "code": 400,
                        "message": "API key not valid. Please pass a valid API key.",
                        "status": "INVALID_ARGUMENT",
                        "details": [{"reason": "API_KEY_INVALID"}],
                    }
                },
            )
        )
    )

    with pytest.raises(LLMServiceError) as error:
        provider.generate_json("system", "user")

    assert error.value.code == "LLM_AUTHENTICATION_ERROR"
    assert error.value.status_code == 502


def test_gemini_provider_logs_safe_diagnostics_without_keys_or_prompt_data(caplog):
    provider = make_provider(
        FakeModels(
            error=FakeAPIError(
                "Model models/gemini-2.5-flash not found for AIzaSyTestFakeKey1234567890",
                code=404,
                status="NOT_FOUND",
            )
        )
    )

    with caplog.at_level("WARNING"):
        with pytest.raises(LLMServiceError):
            provider.generate_json("secret-system-prompt", "secret-client-request")

    log_output = caplog.text
    assert "category=LLM_PROVIDER_CONFIGURATION_ERROR" in log_output
    assert "http_code=404" in log_output
    assert "api_status=NOT_FOUND" in log_output
    assert "model=gemini-2.5-flash" in log_output
    assert "AIzaSyTestFakeKey1234567890" not in log_output
    assert "secret-system-prompt" not in log_output
    assert "secret-client-request" not in log_output


def test_gemini_provider_passes_response_json_schema_for_analysis_prompt():
    from app.prompts.analysis_system_prompt import SYSTEM_PROMPT
    from app.schemas.analysis_response import ANALYSIS_RESPONSE_JSON_SCHEMA

    models = FakeModels(response=SimpleNamespace(text='{"projectOverview":"Ok"}'))
    provider = make_provider(models)

    provider.generate_json(SYSTEM_PROMPT, '{"projectDescription":"Build a site."}')

    cfg = models.calls[0]["config"].kwargs
    assert cfg["response_mime_type"] == "application/json"
    assert cfg["response_json_schema"] == ANALYSIS_RESPONSE_JSON_SCHEMA


def test_gemini_provider_skips_thought_parts_in_fallback_extraction():
    models = FakeModels(
        response=SimpleNamespace(
            text=None,
            candidates=[
                SimpleNamespace(
                    content=SimpleNamespace(
                        parts=[
                            SimpleNamespace(text="internal reasoning", thought=True),
                            SimpleNamespace(text='{"projectOverview":"Clean JSON."}'),
                        ]
                    )
                )
            ],
        )
    )
    provider = make_provider(models)

    assert provider.generate_json("system", "user") == '{"projectOverview":"Clean JSON."}'


def test_gemini_provider_falls_back_when_sdk_rejects_response_json_schema():
    from app.prompts.analysis_system_prompt import SYSTEM_PROMPT

    class StrictConfig:
        def __init__(self, **kwargs):
            if "response_json_schema" in kwargs:
                raise ValueError("Extra inputs are not permitted")
            self.kwargs = kwargs

    class StrictTypes:
        GenerateContentConfig = StrictConfig
        HttpOptions = FakeHttpOptions

    models = FakeModels(response=SimpleNamespace(text='{"projectOverview":"Fallback OK"}'))
    provider = GeminiProvider(
        api_key="test-key-not-used",
        model="gemini-3.5-flash-lite",
        timeout=30,
        sdk=SimpleNamespace(),
        types_module=StrictTypes,
        errors_module=FakeErrors,
        httpx_module=FakeHttpx,
        client=SimpleNamespace(models=models),
    )

    assert provider.generate_json(SYSTEM_PROMPT, '{"projectDescription":"Build a site."}') == (
        '{"projectOverview":"Fallback OK"}'
    )
    assert "response_json_schema" not in models.calls[0]["config"].kwargs
