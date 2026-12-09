from types import SimpleNamespace

import pytest

from app.services.llm_errors import LLMServiceError
from app.services.providers.openai_compatible import OpenAICompatibleProvider


class FakeAPIError(Exception):
    pass


class FakeAPITimeoutError(FakeAPIError):
    pass


class FakeAuthenticationError(FakeAPIError):
    pass


class FakeRateLimitError(FakeAPIError):
    pass


class FakeBadRequestError(FakeAPIError):
    pass


class FakeAPIConnectionError(FakeAPIError):
    pass


class FakeSDK:
    APIError = FakeAPIError
    APITimeoutError = FakeAPITimeoutError
    AuthenticationError = FakeAuthenticationError
    RateLimitError = FakeRateLimitError
    BadRequestError = FakeBadRequestError
    APIConnectionError = FakeAPIConnectionError


class FakeCompletions:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.options = None

    def create(self, **options):
        self.options = options
        if self.error:
            raise self.error
        return self.response


def make_provider(completions):
    client = SimpleNamespace(
        chat=SimpleNamespace(completions=completions),
    )
    return OpenAICompatibleProvider(
        api_key="test-key-not-used",
        model="test-model",
        timeout=1,
        sdk=FakeSDK,
        client=client,
    )


def test_provider_requests_json_and_returns_content():
    completions = FakeCompletions(
        response=SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content='{"projectOverview":"A website."}')
                )
            ]
        )
    )
    provider = make_provider(completions)

    response = provider.generate_json("system prompt", "user prompt")

    assert response == '{"projectOverview":"A website."}'
    assert completions.options["model"] == "test-model"
    assert completions.options["response_format"] == {"type": "json_object"}


@pytest.mark.parametrize(
    ("provider_error", "expected_code", "expected_status"),
    [
        (FakeAPITimeoutError("private timeout detail"), "LLM_TIMEOUT", 504),
        (
            FakeAuthenticationError("private authentication detail"),
            "LLM_AUTHENTICATION_ERROR",
            502,
        ),
        (
            FakeRateLimitError("private rate limit detail"),
            "LLM_RATE_LIMITED",
            503,
        ),
        (
            FakeBadRequestError("private invalid model detail"),
            "LLM_PROVIDER_CONFIGURATION_ERROR",
            502,
        ),
        (
            FakeAPIConnectionError("private connection detail"),
            "LLM_CONNECTION_ERROR",
            502,
        ),
    ],
)
def test_provider_errors_are_mapped_to_safe_messages(
    provider_error,
    expected_code,
    expected_status,
):
    provider = make_provider(FakeCompletions(error=provider_error))

    with pytest.raises(LLMServiceError) as error:
        provider.generate_json("system prompt", "user prompt")

    assert error.value.code == expected_code
    assert error.value.status_code == expected_status
    assert "private" not in error.value.message


def test_provider_rejects_empty_response():
    provider = make_provider(FakeCompletions(response=SimpleNamespace(choices=[])))

    with pytest.raises(LLMServiceError) as error:
        provider.generate_json("system prompt", "user prompt")

    assert error.value.code == "LLM_EMPTY_RESPONSE"
