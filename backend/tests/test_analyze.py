import pytest

from app import create_app
from app.services.llm_errors import LLMServiceError


@pytest.fixture
def client():
    return create_app(
        {
            "TESTING": True,
            "LLM_PROVIDER": "",
            "LLM_API_KEY": "",
            "LLM_MODEL": "",
            "LLM_BASE_URL": "",
            "LLM_TIMEOUT_SECONDS": "30",
        }
    ).test_client()


def analysis_payload():
    return {
        "projectOverview": "A website is requested for a business.",
        "confirmedRequirements": [],
        "unclearRequirements": [],
        "missingInformation": [],
        "unverifiedRequirements": [],
        "contradictions": [],
        "constraints": [],
        "deadlines": [],
        "responsibilities": [],
        "potentialDeliverables": [],
        "clarificationQuestions": [],
    }


def assert_validation_error(response, code, message):
    assert response.status_code == 400
    assert response.get_json() == {
        "success": False,
        "message": message,
        "errors": [{"code": code, "message": message}],
    }


def test_analyze_rejects_missing_request_body(client):
    response = client.post("/api/analyze")

    assert_validation_error(
        response,
        "MISSING_BODY",
        "A JSON request body is required.",
    )


def test_analyze_rejects_invalid_json(client):
    response = client.post(
        "/api/analyze",
        data="{invalid json",
        content_type="application/json",
    )

    assert_validation_error(
        response,
        "INVALID_JSON",
        "Request body must be valid JSON.",
    )


def test_analyze_rejects_a_non_json_content_type(client):
    response = client.post(
        "/api/analyze",
        data='{"projectDescription":"A sufficiently long project request."}',
        content_type="text/plain",
    )

    assert_validation_error(
        response,
        "INVALID_JSON",
        "Request body must be valid JSON.",
    )


def test_analyze_rejects_a_non_object_json_body(client):
    response = client.post("/api/analyze", json=["not", "an", "object"])

    assert_validation_error(
        response,
        "INVALID_BODY",
        "Request body must be a JSON object.",
    )


def test_analyze_rejects_missing_project_description(client):
    response = client.post("/api/analyze", json={})

    assert_validation_error(
        response,
        "MISSING_PROJECT_DESCRIPTION",
        "projectDescription is required.",
    )


@pytest.mark.parametrize("value", [None, 42, ["description"], {"text": "description"}])
def test_analyze_rejects_non_string_project_description(client, value):
    response = client.post(
        "/api/analyze",
        json={"projectDescription": value},
    )

    assert_validation_error(
        response,
        "INVALID_PROJECT_DESCRIPTION",
        "projectDescription must be a string.",
    )


@pytest.mark.parametrize("value", ["", " \t\n "])
def test_analyze_rejects_empty_or_whitespace_only_description(client, value):
    response = client.post(
        "/api/analyze",
        json={"projectDescription": value},
    )

    assert_validation_error(
        response,
        "EMPTY_PROJECT_DESCRIPTION",
        "projectDescription must not be empty.",
    )


def test_analyze_rejects_descriptions_under_twenty_trimmed_characters(client):
    response = client.post(
        "/api/analyze",
        json={"projectDescription": "  too short  "},
    )

    assert_validation_error(
        response,
        "PROJECT_DESCRIPTION_TOO_SHORT",
        "projectDescription must contain at least 20 characters.",
    )


def test_analyze_returns_structured_analysis(client, monkeypatch):
    description = "  Build a modern website for my business quickly.  \n"
    captured = {}

    def fake_analysis(project_description, config):
        captured["description"] = project_description
        captured["provider"] = config["LLM_PROVIDER"]
        return analysis_payload()

    monkeypatch.setattr(
        "app.routes.analysis_routes.analyze_project_description",
        fake_analysis,
    )

    response = client.post(
        "/api/analyze",
        json={"projectDescription": description},
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "success": True,
        "message": "Project request analyzed successfully.",
        "data": analysis_payload(),
    }
    assert captured == {"description": description, "provider": ""}


def test_analyze_accepts_exactly_ten_thousand_characters(client, monkeypatch):
    description = "a" * 10000
    captured = {}

    def fake_analysis(project_description, _config):
        captured["description"] = project_description
        return analysis_payload()

    monkeypatch.setattr(
        "app.routes.analysis_routes.analyze_project_description",
        fake_analysis,
    )

    response = client.post(
        "/api/analyze",
        json={"projectDescription": description},
    )

    assert response.status_code == 200
    assert response.get_json()["data"] == analysis_payload()
    assert captured["description"] == description


def test_analyze_rejects_more_than_ten_thousand_characters(client):
    response = client.post(
        "/api/analyze",
        json={"projectDescription": "a" * 10001},
    )

    assert_validation_error(
        response,
        "PROJECT_DESCRIPTION_TOO_LONG",
        "projectDescription must not exceed 10,000 characters.",
    )


def test_analyze_returns_a_safe_configuration_error_when_provider_is_unconfigured(client):
    response = client.post(
        "/api/analyze",
        json={"projectDescription": "A valid project request description."},
    )

    assert response.status_code == 503
    assert response.get_json() == {
        "success": False,
        "message": "LLM_PROVIDER must be configured in the backend environment.",
        "errors": [
            {
                "code": "LLM_CONFIGURATION_ERROR",
                "message": "LLM_PROVIDER must be configured in the backend environment.",
            }
        ],
    }


def test_analyze_returns_safe_provider_errors(client, monkeypatch):
    def failed_analysis(_project_description, _config):
        raise LLMServiceError(
            "The LLM provider timed out. Please try again.",
            "LLM_TIMEOUT",
            504,
        )

    monkeypatch.setattr(
        "app.routes.analysis_routes.analyze_project_description",
        failed_analysis,
    )

    response = client.post(
        "/api/analyze",
        json={"projectDescription": "A valid project request description."},
    )

    assert response.status_code == 504
    assert response.get_json() == {
        "success": False,
        "message": "The LLM provider timed out. Please try again.",
        "errors": [
            {
                "code": "LLM_TIMEOUT",
                "message": "The LLM provider timed out. Please try again.",
            }
        ],
    }


def test_analyze_rate_limits_excessive_requests(monkeypatch):
    rate_limited_client = create_app(
        {
            "TESTING": True,
            "ANALYZE_RATE_LIMIT_MAX_REQUESTS": 2,
            "ANALYZE_RATE_LIMIT_WINDOW_SECONDS": 60,
        }
    ).test_client()

    monkeypatch.setattr(
        "app.routes.analysis_routes.analyze_project_description",
        lambda *_args: analysis_payload(),
    )

    payload = {"projectDescription": "Build a website for our small business."}
    assert rate_limited_client.post("/api/analyze", json=payload).status_code == 200
    assert rate_limited_client.post("/api/analyze", json=payload).status_code == 200

    limited = rate_limited_client.post("/api/analyze", json=payload)

    assert limited.status_code == 429
    assert int(limited.headers["Retry-After"]) >= 1
    assert limited.get_json() == {
        "success": False,
        "message": "Too many analysis requests. Please wait a moment before trying again.",
        "errors": [
            {
                "code": "RATE_LIMIT_EXCEEDED",
                "message": "Too many analysis requests. Please wait a moment before trying again.",
            }
        ],
    }
