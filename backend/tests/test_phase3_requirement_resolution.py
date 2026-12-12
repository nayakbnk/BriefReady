"""Phase 3 tests for requirement resolution, traceability, and artifact sync."""

import pytest

from app import create_app


@pytest.fixture
def client():
    return create_app({"TESTING": True}).test_client()


def sample_source():
    return (
        "Build a website for customer orders. "
        "The interface should look modern and respond fast."
    )


def sample_analysis():
    return {
        "projectOverview": "A customer ordering website.",
        "confirmedRequirements": [
            {
                "id": "REQ-001",
                "requirement": "Build a website for customer orders.",
                "evidence": "Build a website for customer orders.",
                "category": "functional",
                "status": "confirmed",
                "verification": {
                    "quoteFound": True,
                    "matchType": "exact",
                    "interpretationSupported": True,
                    "matchedEvidence": "Build a website for customer orders.",
                    "status": "confirmed",
                    "reason": "The source quotation is present.",
                },
            }
        ],
        "unclearRequirements": [
            {
                "id": "UNC-001",
                "requirement": "The interface should look modern and respond fast.",
                "evidence": "The interface should look modern and respond fast.",
                "reason": "Clarify visual style and response-time targets.",
                "status": "unclear",
                "verification": {
                    "quoteFound": True,
                    "matchType": "exact",
                    "interpretationSupported": True,
                    "matchedEvidence": "The interface should look modern and respond fast.",
                    "status": "unclear",
                    "reason": "Clarify visual style and response-time targets.",
                },
            }
        ],
        "missingInformation": [
            {
                "id": "MIS-001",
                "field": "Order confirmation recipients",
                "reason": "The request does not state who receives order notifications.",
                "status": "missing",
                "verification": {
                    "quoteFound": False,
                    "matchType": "none",
                    "interpretationSupported": False,
                    "matchedEvidence": None,
                    "status": "missing",
                    "reason": "No specific value found.",
                },
            }
        ],
        "unverifiedRequirements": [],
        "contradictions": [],
        "constraints": [],
        "deadlines": [],
        "responsibilities": [],
        "potentialDeliverables": [],
        "clarificationQuestions": [],
        "requirementRelationships": [
            {
                "id": "REL-001",
                "sourceId": "REQ-001",
                "targetId": "MIS-001",
                "type": "blocked_by_unresolved",
                "description": "Order workflow depends on knowing confirmation recipients.",
                "certainty": "uncertain",
                "evidence": None,
                "status": "uncertain",
                "verification": {
                    "quoteFound": False,
                    "matchType": "none",
                    "interpretationSupported": False,
                    "matchedEvidence": None,
                    "status": "unverified",
                    "reason": "Uncertain dependency on unresolved decision.",
                },
            }
        ],
    }


def test_resolve_endpoint_promotes_unclear_requirement_only_with_concrete_support(client):
    response = client.post(
        "/api/requirements/resolve",
        json={
            "projectDescription": sample_source(),
            "analysis": sample_analysis(),
            "targetId": "UNC-001",
            "editedText": "Use warm cream palette (#F8F5EC) and respond under 2 seconds.",
            "category": "performance",
            "answer": "Use warm cream palette (#F8F5EC) and respond under 2 seconds.",
        },
    )

    assert response.status_code == 200
    res = response.get_json()["data"]["resolution"]
    assert res["id"] == "UNC-001"
    assert res["originalClassification"] == "unclear"
    assert res["currentClassification"] == "confirmed"
    assert res["verificationStatus"] == "clarified_by_user"
    assert res["promoted"] is True
    assert res["currentCategory"] == "performance"
    assert res["sourceQuote"] == "The interface should look modern and respond fast."
    assert res["originalText"] == "The interface should look modern and respond fast."


@pytest.mark.parametrize(
    "bad_answer",
    [
        "",
        "TBD",
        "Make it sleek and quick",
        "yes",
        "soon",
    ],
)
def test_resolve_endpoint_rejects_unsupported_or_vague_promotion(client, bad_answer):
    response = client.post(
        "/api/requirements/resolve",
        json={
            "projectDescription": sample_source(),
            "analysis": sample_analysis(),
            "targetId": "UNC-001",
            "answer": bad_answer,
        },
    )

    assert response.status_code == 200
    res = response.get_json()["data"]["resolution"]
    assert res["promoted"] is False
    assert res["resolved"] is False
    assert res["currentClassification"] == "unclear"
    assert res["verificationStatus"] == "unresolved"


def test_resolve_endpoint_tracks_missing_decisions_and_rejects_invalid_targets(client):
    valid = client.post(
        "/api/requirements/resolve",
        json={
            "projectDescription": sample_source(),
            "analysis": sample_analysis(),
            "targetId": "MIS-001",
            "answer": "Send order confirmation emails to store managers and customers.",
        },
    )
    assert valid.status_code == 200
    assert valid.get_json()["data"]["resolution"]["resolved"] is True

    missing_target = client.post(
        "/api/requirements/resolve",
        json={
            "projectDescription": sample_source(),
            "analysis": sample_analysis(),
            "targetId": "REQ-999",
            "answer": "Anything",
        },
    )
    assert missing_target.status_code == 400
    assert missing_target.get_json()["errors"][0]["code"] == "INVALID_TARGET_ID"


def test_brief_deliverables_and_questions_synchronize_with_validated_resolutions(client):
    resolutions = {
        "requirements": {
            "REQ-001": {
                "text": "Build an authenticated customer ordering portal.",
                "category": "security",
            },
            "UNC-001": {
                "text": "Respond under 2 seconds using high-contrast cream UI.",
                "category": "performance",
                "clarificationAnswer": "Respond under 2 seconds with WCAG AA contrast.",
                "promote": True,
            },
        },
        "decisions": {
            "MIS-001": {
                "answer": "Store managers receive order confirmation emails.",
            }
        },
    }
    payload = {
        "projectDescription": sample_source(),
        "analysis": sample_analysis(),
        "resolutions": resolutions,
    }

    brief_resp = client.post("/api/brief", json=payload)
    assert brief_resp.status_code == 200
    brief = brief_resp.get_json()["data"]["projectBrief"]
    assert [item["text"] for item in brief["confirmedRequirements"]] == [
        "Build an authenticated customer ordering portal.",
        "Respond under 2 seconds using high-contrast cream UI.",
    ]
    assert brief["confirmedRequirements"][0]["evidence"] == "Build a website for customer orders."
    assert brief["functionalRequirements"] == []
    assert brief["unclearRequirements"] == []
    assert brief["missingInformation"][0]["note"].startswith("Resolved by user decision:")

    deliv_resp = client.post("/api/deliverables", json=payload)
    assert deliv_resp.status_code == 200
    deliverables = deliv_resp.get_json()["data"]["deliverables"]
    assert [item["sourceRequirementId"] for item in deliverables] == ["REQ-001", "UNC-001"]
    assert deliverables[1]["id"] == "DEL-UNC-001"
    assert deliverables[1]["evidence"] == "The interface should look modern and respond fast."

    questions_resp = client.post("/api/questions", json=payload)
    assert questions_resp.status_code == 200
    assert questions_resp.get_json()["data"]["questions"] == []


def test_artifact_endpoints_never_promote_unclear_requirement_with_insufficient_overlay(client):
    payload = {
        "projectDescription": sample_source(),
        "analysis": sample_analysis(),
        "resolutions": {
            "requirements": {
                "UNC-001": {
                    "clarificationAnswer": "TBD",
                    "promote": True,
                }
            },
            "decisions": {},
        },
    }

    brief = client.post("/api/brief", json=payload).get_json()["data"]["projectBrief"]
    deliverables = client.post("/api/deliverables", json=payload).get_json()["data"]["deliverables"]

    assert [item["sourceId"] for item in brief["confirmedRequirements"]] == ["REQ-001"]
    assert [item["sourceId"] for item in brief["unclearRequirements"]] == ["UNC-001"]
    assert [item["sourceRequirementId"] for item in deliverables] == ["REQ-001"]


def test_deliverables_and_questions_routes_return_400_on_schema_errors(client, monkeypatch):
    from app.routes import deliverables_routes, questions_routes
    from app.schemas.clarification_questions import ClarificationQuestionsSchemaError
    from app.schemas.deliverables import DeliverablesSchemaError

    def raise_deliverables_schema(*_args, **_kwargs):
        raise DeliverablesSchemaError("invalid deliverables schema")

    def raise_questions_schema(*_args, **_kwargs):
        raise ClarificationQuestionsSchemaError("invalid questions schema")

    monkeypatch.setattr(
        deliverables_routes,
        "generate_deliverables",
        raise_deliverables_schema,
    )
    monkeypatch.setattr(
        questions_routes,
        "generate_clarification_questions",
        raise_questions_schema,
    )

    payload = {
        "projectDescription": sample_source(),
        "analysis": sample_analysis(),
    }

    deliv_resp = client.post("/api/deliverables", json=payload)
    assert deliv_resp.status_code == 400
    assert deliv_resp.get_json()["errors"][0]["code"] == "INVALID_ANALYSIS"

    quest_resp = client.post("/api/questions", json=payload)
    assert quest_resp.status_code == 400
    assert quest_resp.get_json()["errors"][0]["code"] == "INVALID_ANALYSIS"
