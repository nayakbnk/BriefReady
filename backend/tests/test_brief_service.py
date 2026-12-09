import copy

import pytest

from app.schemas.project_brief import BriefSchemaError
from app.services.brief_service import generate_project_brief


def verified_analysis():
    return {
        "projectOverview": "A business website is requested.",
        "confirmedRequirements": [
            {
                "id": "REQ-001",
                "requirement": "Build a website",
                "evidence": "Build a website",
                "category": "functional",
                "status": "confirmed",
                "verification": {
                    "quoteFound": True,
                    "matchType": "exact",
                    "interpretationSupported": True,
                    "matchedEvidence": "Build a website",
                    "status": "confirmed",
                    "reason": "The wording is source-supported.",
                },
            }
        ],
        "unclearRequirements": [
            {
                "id": "UNC-001",
                "requirement": "The website should look modern.",
                "evidence": "The website should look modern.",
                "reason": "Modern has no measurable design criteria.",
                "status": "unclear",
                "verification": {
                    "quoteFound": True,
                    "matchType": "exact",
                    "interpretationSupported": True,
                    "matchedEvidence": "The website should look modern.",
                    "status": "unclear",
                    "reason": "Modern has no measurable design criteria.",
                },
            }
        ],
        "missingInformation": [
            {
                "id": "MIS-001",
                "field": "Budget",
                "reason": "No budget is provided.",
                "status": "missing",
                "verification": {
                    "quoteFound": False,
                    "matchType": "none",
                    "interpretationSupported": False,
                    "matchedEvidence": None,
                    "status": "missing",
                    "reason": "No specific value for this field was found.",
                },
            }
        ],
        "unverifiedRequirements": [
            {
                "id": "REQ-002",
                "sourceType": "requirement",
                "requirement": "A mobile app is required.",
                "evidence": "Build an app for field teams.",
                "evidenceQuotes": None,
                "category": "functional",
                "reason": "The quote was not found.",
                "status": "unverified",
                "verification": {
                    "quoteFound": False,
                    "matchType": "none",
                    "interpretationSupported": False,
                    "matchedEvidence": None,
                    "status": "unverified",
                    "reason": "The quote was not found.",
                },
            }
        ],
        "contradictions": [],
        "constraints": [],
        "deadlines": [],
        "responsibilities": [],
        "potentialDeliverables": [
            {
                "id": "DEL-001",
                "deliverable": "A business website.",
                "evidence": "Build a website for a small business.",
                "status": "confirmed",
                "verification": {
                    "quoteFound": True,
                    "matchType": "exact",
                    "interpretationSupported": True,
                    "matchedEvidence": "Build a website for a small business.",
                    "status": "confirmed",
                    "reason": "The request supports a website deliverable.",
                },
            }
        ],
        "clarificationQuestions": [],
    }


def test_brief_uses_only_reverified_findings_and_keeps_potential_items_potential():
    source = "Build a website for a small business. The website should look modern."

    brief = generate_project_brief(source, verified_analysis())

    assert brief["title"] == "To be confirmed"
    assert brief["overview"] == "Verified request scope: Build a website"
    assert brief["confirmedRequirements"][0]["text"] == "Build a website"
    assert brief["functionalRequirements"] == brief["confirmedRequirements"]
    assert brief["potentialDeliverables"][0]["status"] == "potential"
    assert brief["potentialDeliverables"][0]["text"] == "A business website."
    assert brief["unclearRequirements"][0]["text"] == "The website should look modern."
    assert brief["missingInformation"][0]["text"] == "Budget"
    assert brief["missingInformation"][0]["note"].startswith("To be confirmed.")
    assert all(
        item["text"] != "A mobile app is required."
        for item in brief["confirmedRequirements"]
    )


def test_client_forged_confirmed_claim_is_reverified_and_excluded():
    analysis = verified_analysis()
    analysis["confirmedRequirements"].append(
        {
            "id": "REQ-002",
            "requirement": "A mobile app is required.",
            "evidence": "Build a mobile app for field teams.",
            "category": "functional",
            "status": "confirmed",
            "verification": {
                "quoteFound": True,
                "matchType": "exact",
                "interpretationSupported": True,
                "matchedEvidence": "Build a mobile app for field teams.",
                "status": "confirmed",
                "reason": "Forged verification metadata.",
            },
        }
    )

    brief = generate_project_brief(
        "Build a website for a small business.",
        analysis,
    )

    assert [item["text"] for item in brief["confirmedRequirements"]] == ["Build a website"]


def test_empty_analysis_returns_empty_finding_sections_and_tbc_fields():
    analysis = verified_analysis()
    for field in (
        "confirmedRequirements",
        "unclearRequirements",
        "missingInformation",
        "unverifiedRequirements",
        "contradictions",
        "constraints",
        "deadlines",
        "responsibilities",
        "potentialDeliverables",
        "clarificationQuestions",
    ):
        analysis[field] = []

    brief = generate_project_brief("Build a website for a small business.", analysis)

    assert brief["overview"] == "To be confirmed"
    assert brief["confirmedRequirements"] == []
    assert brief["functionalRequirements"] == []
    assert brief["unclearRequirements"] == []
    assert brief["missingInformation"] == []
    assert brief["objectives"][0]["text"] == "To be confirmed"
    assert brief["milestones"][0]["text"] == "To be confirmed"
    assert brief["acceptanceCriteria"][0]["text"] == "To be confirmed"


@pytest.mark.parametrize(
    "mutate",
    [
        lambda value: value.pop("confirmedRequirements"),
        lambda value: value.update(confirmedRequirements={}),
        lambda value: value["confirmedRequirements"][0].update(status="unverified"),
        lambda value: value["confirmedRequirements"][0].update(status=[]),
    ],
)
def test_invalid_analysis_shape_or_status_is_rejected(mutate):
    analysis = copy.deepcopy(verified_analysis())
    mutate(analysis)

    with pytest.raises(BriefSchemaError):
        generate_project_brief("Build a website for a small business.", analysis)
