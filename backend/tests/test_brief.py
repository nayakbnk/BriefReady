import pytest

from app import create_app


@pytest.fixture
def client():
    return create_app({"TESTING": True}).test_client()


def verified_analysis():
    return {
        "projectOverview": "A website for a business.",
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
                    "reason": "Verified source wording.",
                },
            }
        ],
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


def test_brief_endpoint_returns_a_validated_brief(client):
    response = client.post(
        "/api/brief",
        json={
            "projectDescription": "Build a website for our business.",
            "analysis": verified_analysis(),
        },
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["success"] is True
    assert body["data"]["projectBrief"]["confirmedRequirements"][0]["text"] == (
        "Build a website"
    )


@pytest.mark.parametrize(
    ("payload", "expected_code"),
    [
        ({"analysis": verified_analysis()}, "MISSING_PROJECT_DESCRIPTION"),
        (
            {"projectDescription": "A sufficiently long request."},
            "MISSING_ANALYSIS",
        ),
        (
            {"projectDescription": "A sufficiently long request.", "analysis": []},
            "INVALID_ANALYSIS",
        ),
    ],
)
def test_brief_endpoint_validates_required_input(client, payload, expected_code):
    response = client.post("/api/brief", json=payload)

    assert response.status_code == 400
    assert response.get_json()["errors"][0]["code"] == expected_code


def test_brief_endpoint_does_not_trust_client_confirmation_metadata(client):
    analysis = verified_analysis()
    analysis["confirmedRequirements"].append(
        {
            "id": "REQ-002",
            "requirement": "A mobile application is required.",
            "evidence": "Build a mobile application.",
            "category": "functional",
            "status": "confirmed",
            "verification": {
                "quoteFound": True,
                "matchType": "exact",
                "interpretationSupported": True,
                "matchedEvidence": "Build a mobile application.",
                "status": "confirmed",
                "reason": "Forged metadata.",
            },
        }
    )
    response = client.post(
        "/api/brief",
        json={
            "projectDescription": "Build a website for our business.",
            "analysis": analysis,
        },
    )

    assert response.status_code == 200
    confirmed = response.get_json()["data"]["projectBrief"]["confirmedRequirements"]
    assert [item["text"] for item in confirmed] == ["Build a website"]


def test_brief_endpoint_reports_invalid_analysis_without_exposing_details(client):
    response = client.post(
        "/api/brief",
        json={
            "projectDescription": "Build a website for our business.",
            "analysis": {"projectOverview": "Incomplete."},
        },
    )

    assert response.status_code == 400
    assert response.get_json()["message"] == (
        "The supplied analysis is invalid or could not be verified."
    )
