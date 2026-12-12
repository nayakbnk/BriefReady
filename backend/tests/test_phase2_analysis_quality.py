"""Phase 2 regression and analysis quality tests."""

import json

import pytest

from app.schemas.analysis_response import validate_analysis_response
from app.services import analysis_service
from app.services.clarification_service import generate_clarification_questions
from app.services.verified_analysis import reverify_analysis
from app.validators.contradiction_analyzer import analyze_contradictions
from app.validators.evidence_verifier import verify_analysis_response


def base_llm_analysis():
    return {
        "projectOverview": "A business platform project request.",
        "confirmedRequirements": [],
        "unclearRequirements": [],
        "missingInformation": [],
        "contradictions": [],
        "constraints": [],
        "deadlines": [],
        "responsibilities": [],
        "potentialDeliverables": [],
        "clarificationQuestions": [],
        "requirementRelationships": [],
    }


def test_long_project_request_with_mixed_findings_and_relationships(monkeypatch):
    long_context = " ".join(
        [
            "Our regional retail team operates 12 neighborhood stores and wants to replace "
            "spreadsheets with one web portal for inventory and order tracking."
        ]
        * 35
    )
    source = (
        f"{long_context} "
        "Staff must log in before editing inventory counts, and admins must approve purchase orders over $1,000. "
        "The portal must respond within 2 seconds during checkout. "
        "The launch budget must not exceed $25,000. "
        "The launch deadline is October 15, 2027. "
        "The client will provide product catalog CSV files. "
        "The interface should feel modern and scalable."
    )
    assert len(source) > 5000

    llm_output = base_llm_analysis()
    llm_output["confirmedRequirements"] = [
        {
            "id": "REQ-001",
            "requirement": "Staff must log in before editing inventory counts.",
            "evidence": "Staff must log in before editing inventory counts",
            "category": "functional",
        },
        {
            "id": "REQ-002",
            "requirement": "Admins must approve purchase orders over $1,000.",
            "evidence": "admins must approve purchase orders over $1,000.",
            "category": "functional",
        },
        {
            "id": "REQ-003",
            "requirement": "The portal must respond within 2 seconds during checkout.",
            "evidence": "The portal must respond within 2 seconds during checkout.",
            "category": "performance",
        },
    ]
    llm_output["unclearRequirements"] = [
        {
            "id": "UNC-001",
            "requirement": "The interface should feel modern and scalable.",
            "evidence": "The interface should feel modern and scalable.",
            "reason": "Clarify visual branding guidelines and expected concurrent user volume.",
        }
    ]
    llm_output["constraints"] = [
        {
            "id": "CST-001",
            "constraint": "The launch budget must not exceed $25,000.",
            "evidence": "The launch budget must not exceed $25,000.",
        }
    ]
    llm_output["deadlines"] = [
        {
            "id": "DDL-001",
            "deadline": "The launch deadline is October 15, 2027.",
            "evidence": "The launch deadline is October 15, 2027.",
        }
    ]
    llm_output["responsibilities"] = [
        {
            "id": "RES-001",
            "responsibility": "The client will provide product catalog CSV files.",
            "evidence": "The client will provide product catalog CSV files.",
        }
    ]
    llm_output["requirementRelationships"] = [
        {
            "id": "REL-001",
            "sourceId": "REQ-001",
            "targetId": "REQ-002",
            "type": "prerequisite_for",
            "description": "Staff authentication precedes inventory and order approval workflows.",
            "certainty": "explicit",
            "evidence": "Staff must log in before editing inventory counts",
        }
    ]

    monkeypatch.setattr(
        analysis_service,
        "request_json_completion",
        lambda *_args: json.dumps(llm_output),
    )

    result = analysis_service.analyze_project_description(source, {"LLM_PROVIDER": "gemini"})

    assert len(result["confirmedRequirements"]) == 3
    assert len(result["unclearRequirements"]) == 1
    assert len(result["constraints"]) == 1
    assert len(result["deadlines"]) == 1
    assert len(result["responsibilities"]) == 1
    assert result["requirementRelationships"][0]["certainty"] == "explicit"
    assert result["requirementRelationships"][0]["status"] == "confirmed"
    assert reverify_analysis(source, result) == result


def test_multiple_requirements_in_one_sentence_are_individually_verified():
    source = (
        "Customers can search products by category, add items to a wishlist, "
        "and export order invoices as PDF."
    )
    llm_output = base_llm_analysis()
    llm_output["confirmedRequirements"] = [
        {
            "id": "REQ-001",
            "requirement": "Customers can search products by category.",
            "evidence": "Customers can search products by category",
            "category": "functional",
        },
        {
            "id": "REQ-002",
            "requirement": "Add items to a wishlist.",
            "evidence": "add items to a wishlist",
            "category": "functional",
        },
        {
            "id": "REQ-003",
            "requirement": "Export order invoices as PDF.",
            "evidence": "export order invoices as PDF.",
            "category": "functional",
        },
    ]

    result = verify_analysis_response(source, llm_output)

    assert [item["id"] for item in result["confirmedRequirements"]] == [
        "REQ-001",
        "REQ-002",
        "REQ-003",
    ]


def test_conflicting_deadlines_and_compatible_durations():
    conflicting, _ = analyze_contradictions(
        "The project deadline is May 1, 2027. "
        "However, the final due date is May 20, 2027."
    )
    assert len(conflicting) == 1
    assert conflicting[0]["description"] == "Conflicting deadline dates"
    assert len(conflicting[0]["evidence"]) == 2

    time_conflict, _ = analyze_contradictions(
        "Deliver the portal within 2 weeks. Delivery will require at least 30 days."
    )
    assert len(time_conflict) == 1
    assert time_conflict[0]["description"] == "Conflicting time constraints"

    non_conflicting, _ = analyze_contradictions(
        "Deliver the portal within 6 weeks. Deliver the portal within 4 weeks."
    )
    assert non_conflicting == []


def test_conflicting_budgets_across_terms_and_shorthand_are_detected():
    shorthand_conflict, _ = analyze_contradictions(
        "Our total budget is $5k. Maximum spend is $2,500."
    )
    assert len(shorthand_conflict) == 1
    assert shorthand_conflict[0]["description"] == "Conflicting budget limits"

    # Non-conflicting separate aspects (per-user fee vs total budget) must not conflict.
    unrelated, _ = analyze_contradictions(
        "The total budget is $10,000. Licensing costs $20 per user."
    )
    assert unrelated == []


def test_negated_requirements_and_cross_sentence_opposing_instructions():
    source = (
        "Include a blog section for company news. "
        "Guests do not need an account to browse. "
        "Do not include a blog section on the website."
    )
    contradictions, _ = analyze_contradictions(source)
    assert len(contradictions) == 1
    assert contradictions[0]["description"] == "Conflicting instructions"

    # Actor-specific differences must not be flagged as contradictions.
    actor_specific, _ = analyze_contradictions(
        "Admins must log in before editing. Guests do not need to log in."
    )
    assert actor_specific == []

    # Negation must be preserved during requirement verification.
    llm_output = base_llm_analysis()
    llm_output["confirmedRequirements"] = [
        {
            "id": "REQ-001",
            "requirement": "Guests do not need an account to browse.",
            "evidence": "Guests do not need an account to browse.",
            "category": "functional",
        },
        {
            "id": "REQ-002",
            "requirement": "Guests need an account to browse.",
            "evidence": "Guests do not need an account to browse.",
            "category": "functional",
        },
    ]
    verified = verify_analysis_response(source, llm_output)
    assert [item["id"] for item in verified["confirmedRequirements"]] == ["REQ-001"]
    assert [item["id"] for item in verified["unverifiedRequirements"]] == ["REQ-002"]


@pytest.mark.parametrize(
    ("term", "expected_hint"),
    [
        ("modern", "visual style"),
        ("user-friendly", "user workflows"),
        ("fast", "response and load-time"),
        ("secure", "authentication"),
        ("simple", "workflows"),
        ("scalable", "traffic/data volume"),
        ("ASAP", "delivery date"),
    ],
)
def test_ambiguous_terms_provide_actionable_clarification_guidance(term, expected_hint):
    source = f"Build a {term} web portal for customer orders."
    llm_output = base_llm_analysis()
    llm_output["confirmedRequirements"] = [
        {
            "id": "REQ-001",
            "requirement": f"Build a {term} web portal for customer orders.",
            "evidence": source,
            "category": "non-functional",
        }
    ]

    result = verify_analysis_response(source, llm_output)

    assert result["confirmedRequirements"] == []
    assert len(result["unclearRequirements"]) == 1
    reason = result["unclearRequirements"][0]["reason"]
    assert term.casefold() in reason.casefold()
    assert expected_hint in reason.casefold()

    questions = generate_clarification_questions(source, result)
    assert len(questions) == 1
    assert questions[0]["sourceType"] == "unclear_requirement"


def test_missing_actors_and_responsibilities_with_blocked_relationship():
    source = (
        "Build a portal that sends automated payment alerts and generates monthly reports."
    )
    llm_output = base_llm_analysis()
    llm_output["confirmedRequirements"] = [
        {
            "id": "REQ-001",
            "requirement": "Send automated payment alerts.",
            "evidence": "sends automated payment alerts",
            "category": "functional",
        }
    ]
    llm_output["missingInformation"] = [
        {
            "id": "MIS-001",
            "field": "Payment alert recipients and approval responsibility",
            "reason": "The request does not state which actors receive or approve payment alerts.",
        }
    ]

    result = verify_analysis_response(source, llm_output)

    assert len(result["missingInformation"]) == 1
    blocked = [
        rel
        for rel in result["requirementRelationships"]
        if rel["type"] == "blocked_by_unresolved"
    ]
    assert len(blocked) == 1
    assert blocked[0]["sourceId"] == "REQ-001"
    assert blocked[0]["targetId"] == "MIS-001"
    assert blocked[0]["certainty"] == "uncertain"
    assert blocked[0]["status"] == "uncertain"


def test_repeated_requirements_do_not_trigger_false_contradictions_or_duplicate_questions():
    source = (
        "The portal must support CSV export. "
        "Please make sure the portal must support CSV export. "
        "The website should look modern."
    )
    contradictions, _ = analyze_contradictions(source)
    assert contradictions == []

    llm_output = base_llm_analysis()
    llm_output["unclearRequirements"] = [
        {
            "id": "UNC-001",
            "requirement": "The website should look modern.",
            "evidence": "The website should look modern.",
            "reason": "Clarify visual style guidelines.",
        }
    ]
    llm_output["missingInformation"] = [
        {
            "id": "MIS-001",
            "field": "Target audience",
            "reason": "No target audience specified.",
        },
        {
            "id": "MIS-002",
            "field": "Target audience",
            "reason": "Audience missing.",
        },
    ]

    verified = verify_analysis_response(source, llm_output)
    questions = generate_clarification_questions(source, verified)
    assert len(questions) == 2


def test_unsupported_ai_interpretations_and_fabricated_relationships_are_rejected():
    source = "Build a website for our bakery with a contact form."
    llm_output = base_llm_analysis()
    llm_output["confirmedRequirements"] = [
        {
            "id": "REQ-001",
            "requirement": "Include a contact form.",
            "evidence": "with a contact form.",
            "category": "functional",
        },
        {
            "id": "REQ-002",
            "requirement": "Support Stripe recurring subscriptions.",
            "evidence": "Accept recurring credit card billing via Stripe.",
            "category": "integration",
        },
    ]
    llm_output["requirementRelationships"] = [
        {
            "id": "REL-001",
            "sourceId": "REQ-001",
            "targetId": "REQ-002",
            "type": "depends_on",
            "description": "Contact form triggers Stripe subscription.",
            "certainty": "explicit",
            "evidence": "Contact form triggers billing.",
        },
        {
            "id": "REL-002",
            "sourceId": "REQ-001",
            "targetId": "REQ-001",
            "type": "related_to",
            "description": "Self-link.",
            "certainty": "uncertain",
            "evidence": None,
        },
    ]

    with pytest.raises(Exception):
        # Self-links are rejected right at schema validation.
        validate_analysis_response(llm_output)

    llm_output["requirementRelationships"] = [llm_output["requirementRelationships"][0]]
    result = verify_analysis_response(source, llm_output)

    assert [item["id"] for item in result["confirmedRequirements"]] == ["REQ-001"]
    assert [item["id"] for item in result["unverifiedRequirements"]] == ["REQ-002"]
    assert result["requirementRelationships"] == []


def test_similar_wording_with_different_meaning_is_never_confirmed():
    source = (
        "Admins can export monthly reports before launch. "
        "Include up to 10 pages. "
        "Customers can create user accounts."
    )
    llm_output = base_llm_analysis()
    llm_output["confirmedRequirements"] = [
        {
            "id": "REQ-001",
            "requirement": "Customers can export monthly reports before launch.",
            "evidence": "Admins can export monthly reports before launch.",
            "category": "functional",
        },
        {
            "id": "REQ-002",
            "requirement": "Admins can export monthly reports after launch.",
            "evidence": "Admins can export monthly reports before launch.",
            "category": "functional",
        },
        {
            "id": "REQ-003",
            "requirement": "Include up to 100 pages.",
            "evidence": "Include up to 10 pages.",
            "category": "functional",
        },
        {
            "id": "REQ-004",
            "requirement": "Customers can delete user accounts.",
            "evidence": "Customers can create user accounts.",
            "category": "functional",
        },
    ]

    result = verify_analysis_response(source, llm_output)

    assert result["confirmedRequirements"] == []
    assert [item["id"] for item in result["unverifiedRequirements"]] == [
        "REQ-001",
        "REQ-002",
        "REQ-003",
        "REQ-004",
    ]


def test_explicit_vs_uncertain_relationship_verification():
    source = (
        "Users must verify their email before accessing the dashboard. "
        "The dashboard displays weekly sales totals."
    )
    llm_output = base_llm_analysis()
    llm_output["confirmedRequirements"] = [
        {
            "id": "REQ-001",
            "requirement": "Users must verify their email.",
            "evidence": "Users must verify their email before accessing the dashboard.",
            "category": "security",
        },
        {
            "id": "REQ-002",
            "requirement": "The dashboard displays weekly sales totals.",
            "evidence": "The dashboard displays weekly sales totals.",
            "category": "functional",
        },
    ]
    llm_output["requirementRelationships"] = [
        {
            "id": "REL-001",
            "sourceId": "REQ-002",
            "targetId": "REQ-001",
            "type": "depends_on",
            "description": "Dashboard access requires email verification first.",
            "certainty": "explicit",
            "evidence": "Users must verify their email before accessing the dashboard.",
        },
        {
            "id": "REL-002",
            "sourceId": "REQ-001",
            "targetId": "REQ-002",
            "type": "prerequisite_for",
            "description": "Claimed explicit dependency without dependency wording in evidence.",
            "certainty": "explicit",
            "evidence": "The dashboard displays weekly sales totals.",
        },
    ]

    result = verify_analysis_response(source, llm_output)

    assert len(result["requirementRelationships"]) == 2
    rel1, rel2 = result["requirementRelationships"]
    assert rel1["certainty"] == "explicit"
    assert rel1["status"] == "confirmed"
    assert rel1["verification"]["quoteFound"] is True
    assert rel2["certainty"] == "uncertain"
    assert rel2["status"] == "uncertain"
    assert rel2["verification"]["interpretationSupported"] is False
