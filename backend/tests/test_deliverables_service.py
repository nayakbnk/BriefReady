import copy

from app.services.deliverables_service import generate_deliverables


def analysis_response():
    return {
        "projectOverview": "A business website is requested.",
        "confirmedRequirements": [
            {
                "id": "REQ-001",
                "requirement": "Build a website",
                "evidence": "Build a website",
                "category": "functional",
                "status": "confirmed",
                "verification": {},
            },
            {
                "id": "REQ-002",
                "requirement": "Include a contact page",
                "evidence": "Include a contact page",
                "category": "functional",
                "status": "confirmed",
                "verification": {},
            },
            {
                "id": "REQ-003",
                "requirement": "A mobile app is required.",
                "evidence": "Build a website",
                "category": "functional",
                "status": "confirmed",
                "verification": {},
            },
        ],
        "unclearRequirements": [],
        "missingInformation": [],
        "unverifiedRequirements": [],
        "contradictions": [],
        "constraints": [],
        "deadlines": [],
        "responsibilities": [],
        "potentialDeliverables": [
            {
                "id": "DEL-001",
                "deliverable": "A mobile app.",
                "evidence": "Potential deliverables include a mobile app.",
                "status": "confirmed",
                "verification": {},
            }
        ],
        "clarificationQuestions": [],
    }


SOURCE = (
    "Build a website. Include a contact page. "
    "Potential deliverables include a mobile app."
)


def test_deliverables_use_confirmed_requirement_evidence_only():
    items = generate_deliverables(SOURCE, analysis_response())

    assert [item["title"] for item in items] == [
        "Build a website",
        "Include a contact page",
    ]
    assert [item["sourceRequirementId"] for item in items] == [
        "REQ-001",
        "REQ-002",
    ]
    assert [item["evidence"] for item in items] == [
        "Build a website",
        "Include a contact page",
    ]
    assert all(item["source"] == "generated" for item in items)
    assert all(item["status"] == "pending" for item in items)
    assert all(item["title"] != "A mobile app is required." for item in items)


def test_deliverables_are_empty_when_analysis_has_no_confirmed_requirements():
    analysis = analysis_response()
    analysis["confirmedRequirements"] = []

    assert generate_deliverables(SOURCE, analysis) == []


def test_deliverable_ids_are_unique_and_stable_for_the_same_analysis():
    analysis = analysis_response()

    first = generate_deliverables(SOURCE, analysis)
    second = generate_deliverables(SOURCE, copy.deepcopy(analysis))

    assert [item["id"] for item in first] == ["DEL-001", "DEL-002"]
    assert [item["id"] for item in first] == [item["id"] for item in second]
