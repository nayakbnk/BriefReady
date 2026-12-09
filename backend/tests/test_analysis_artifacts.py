import pytest

from app import create_app


@pytest.fixture
def client():
    return create_app({"TESTING": True}).test_client()


def verified_analysis():
    return {
        "projectOverview": "A website project.",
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
                    "reason": "Source words match.",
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


def test_artifact_endpoints_build_results_from_supplied_analysis(client):
    source = "Build a website for our small business."
    analysis = verified_analysis()
    analysis["missingInformation"] = [
        {
            "id": "MIS-001",
            "field": "Budget",
            "reason": "The project budget is not stated.",
            "status": "missing",
            "verification": {},
        }
    ]
    payload = {"projectDescription": source, "analysis": analysis}

    checklist = client.post("/api/deliverables", json=payload)
    questions = client.post("/api/questions", json=payload)

    assert checklist.status_code == 200
    assert checklist.get_json()["data"]["deliverables"][0]["sourceRequirementId"] == "REQ-001"
    assert questions.status_code == 200
    generated_questions = questions.get_json()["data"]["questions"]
    assert generated_questions[0]["relatedField"] == "Budget"
    assert generated_questions[0]["sourceType"] == "missing_information"


@pytest.mark.parametrize("endpoint", ["/api/deliverables", "/api/questions"])
def test_artifact_endpoints_reject_invalid_analysis(client, endpoint):
    response = client.post(
        endpoint,
        json={
            "projectDescription": "Build a website for our small business.",
            "analysis": {"projectOverview": "Incomplete."},
        },
    )

    assert response.status_code == 400
    assert response.get_json()["errors"][0]["code"] == "INVALID_ANALYSIS"
