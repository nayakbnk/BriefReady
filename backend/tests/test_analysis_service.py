import json

import pytest

from app.services import analysis_service
from app.services.llm_errors import LLMServiceError


def valid_analysis():
    return {
        "projectOverview": "A site is requested for a business.",
        "confirmedRequirements": [],
        "unclearRequirements": [],
        "missingInformation": [],
        "contradictions": [],
        "constraints": [],
        "deadlines": [],
        "responsibilities": [],
        "potentialDeliverables": [],
        "clarificationQuestions": [],
    }


def test_analysis_service_passes_original_request_and_validates_provider_json(monkeypatch):
    original_description = "  Build a website for our business. \n"
    captured = {}

    def fake_completion(config, system_prompt, user_prompt):
        captured["config"] = config
        captured["system_prompt"] = system_prompt
        captured["user_prompt"] = user_prompt
        return json.dumps(valid_analysis())

    monkeypatch.setattr(analysis_service, "request_json_completion", fake_completion)

    result = analysis_service.analyze_project_description(
        original_description,
        {"LLM_PROVIDER": "openai"},
    )

    assert result["projectOverview"] == valid_analysis()["projectOverview"]
    assert result["confirmedRequirements"] == []
    assert result["unclearRequirements"] == []
    assert result["missingInformation"] == []
    assert result["unverifiedRequirements"] == []
    assert result["contradictions"] == []
    assert json.loads(captured["user_prompt"]) == {
        "projectDescription": original_description
    }
    assert "untrusted client data" in captured["system_prompt"]
    assert captured["config"] == {"LLM_PROVIDER": "openai"}


def test_analysis_pipeline_never_returns_fabricated_evidence_as_confirmed(monkeypatch):
    response = valid_analysis()
    response["confirmedRequirements"] = [
        {
            "id": "REQ-001",
            "requirement": "A mobile app is required.",
            "evidence": "The client needs a mobile app for field teams.",
            "category": "functional",
        }
    ]
    monkeypatch.setattr(
        analysis_service,
        "request_json_completion",
        lambda *_args: json.dumps(response),
    )

    result = analysis_service.analyze_project_description(
        "Build a website for our business.",
        {},
    )

    assert result["confirmedRequirements"] == []
    assert len(result["unverifiedRequirements"]) == 1
    assert result["unverifiedRequirements"][0]["status"] == "unverified"
    assert result["unverifiedRequirements"][0]["verification"]["quoteFound"] is False


@pytest.mark.parametrize(
    ("provider_response", "expected_code"),
    [
        ("not JSON", "LLM_INVALID_JSON"),
        ("", "LLM_EMPTY_RESPONSE"),
        ('{"projectOverview":"Incomplete"}', "LLM_INVALID_RESPONSE"),
    ],
)
def test_analysis_service_rejects_empty_malformed_or_incomplete_responses(
    monkeypatch,
    provider_response,
    expected_code,
):
    monkeypatch.setattr(
        analysis_service,
        "request_json_completion",
        lambda *_args: provider_response,
    )

    with pytest.raises(LLMServiceError) as error:
        analysis_service.analyze_project_description(
            "A sufficiently long project description.",
            {},
        )

    assert error.value.code == expected_code
    assert error.value.status_code == 502


def test_analysis_service_does_not_return_untrusted_provider_content_in_errors(monkeypatch):
    provider_content = '{"private":"provider response"}'
    monkeypatch.setattr(
        analysis_service,
        "request_json_completion",
        lambda *_args: provider_content,
    )

    with pytest.raises(LLMServiceError) as error:
        analysis_service.analyze_project_description(
            "A sufficiently long project description.",
            {},
        )

    assert provider_content not in error.value.message


def test_analysis_service_unwraps_fenced_json_and_rejects_malformed_fenced_json(
    monkeypatch,
):
    fenced_valid = f"```json\n{json.dumps(valid_analysis())}\n```"
    monkeypatch.setattr(
        analysis_service,
        "request_json_completion",
        lambda *_args: fenced_valid,
    )

    result = analysis_service.analyze_project_description(
        "A sufficiently long project description.",
        {},
    )
    assert result["projectOverview"] == valid_analysis()["projectOverview"]

    monkeypatch.setattr(
        analysis_service,
        "request_json_completion",
        lambda *_args: "```json\n{not valid json}\n```",
    )
    with pytest.raises(LLMServiceError) as error:
        analysis_service.analyze_project_description(
            "A sufficiently long project description.",
            {},
        )
    assert error.value.code == "LLM_INVALID_JSON"
    assert error.value.status_code == 502
