from app.services.clarification_service import generate_clarification_questions


def analysis_response():
    return {
        "projectOverview": "A website project.",
        "confirmedRequirements": [
            {
                "id": "REQ-001",
                "requirement": "A mobile application is required.",
                "evidence": "Build a website",
                "category": "functional",
                "status": "confirmed",
                "verification": {},
            }
        ],
        "unclearRequirements": [
            {
                "id": "UNC-001",
                "requirement": "The website should look modern.",
                "evidence": "The website should look modern.",
                "reason": "Modern has no measurable visual criteria.",
                "status": "unclear",
                "verification": {},
            }
        ],
        "missingInformation": [
            {
                "id": "MIS-001",
                "field": "Target audience",
                "reason": "No intended audience is given.",
                "status": "missing",
                "verification": {},
            },
            {
                "id": "MIS-002",
                "field": "Budget",
                "reason": "No project budget is given.",
                "status": "missing",
                "verification": {},
            },
        ],
        "unverifiedRequirements": [],
        "contradictions": [],
        "constraints": [],
        "deadlines": [],
        "responsibilities": [],
        "potentialDeliverables": [],
        "clarificationQuestions": [],
    }


def test_questions_cover_missing_and_unclear_information_with_priorities():
    questions = generate_clarification_questions(
        "Build a website for my business. The website should look modern.",
        analysis_response(),
    )

    by_source = {item["sourceType"]: item for item in questions}
    missing = [
        item for item in questions if item["sourceType"] == "missing_information"
    ]
    unclear = by_source["unclear_requirement"]

    assert any(item["question"] == "Who is the intended target audience?" for item in missing)
    assert any(item["priority"] == "high" for item in missing)
    assert any(item["relatedField"] == "Budget" for item in missing)
    assert unclear["priority"] == "low"
    assert unclear["relatedRequirementId"] == "UNC-001"
    assert unclear["evidence"] == ["The website should look modern."]


def test_questions_cover_verified_contradictions_and_source_backed_unsupported_claims():
    questions = generate_clarification_questions(
        "Build a website. The launch deadline is June 10, 2027. "
        "The launch deadline is June 12, 2027.",
        analysis_response(),
    )

    contradiction = next(item for item in questions if item["sourceType"] == "contradiction")
    unsupported = next(
        item for item in questions
        if item["sourceType"] == "unsupported_specification"
    )

    assert contradiction["priority"] == "high"
    assert len(contradiction["evidence"]) == 2
    assert "which of these conflicting statements" in contradiction["question"].casefold()
    assert unsupported["evidence"] == ["Build a website"]
    assert unsupported["relatedRequirementId"] == "REQ-001"
    assert len({item["id"] for item in questions}) == len(questions)


def test_phase_five_unverified_finding_is_rechecked_before_generating_a_question():
    analysis = analysis_response()
    analysis["confirmedRequirements"] = []
    analysis["unclearRequirements"] = []
    analysis["missingInformation"] = []
    analysis["unverifiedRequirements"] = [
        {
            "id": "REQ-001",
            "sourceType": "requirement",
            "requirement": "A mobile application is required.",
            "evidence": "Build a website",
            "evidenceQuotes": None,
            "category": "functional",
            "reason": "The quotation does not support a mobile application.",
            "status": "unverified",
            "verification": {
                "quoteFound": True,
                "matchType": "exact",
                "interpretationSupported": False,
                "matchedEvidence": "Build a website",
                "status": "unverified",
                "reason": "The claim is unsupported.",
            },
        }
    ]

    questions = generate_clarification_questions(
        "Build a website for our business.",
        analysis,
    )

    assert len(questions) == 1
    assert questions[0]["sourceType"] == "unsupported_specification"
    assert questions[0]["evidence"] == ["Build a website"]


def test_duplicate_questions_are_removed_and_answered_missing_fields_are_not_asked():
    analysis = analysis_response()
    analysis["missingInformation"] = [
        {
            "id": "MIS-001",
            "field": "Target audience",
            "reason": "Missing audience.",
            "status": "missing",
            "verification": {},
        },
        {
            "id": "MIS-002",
            "field": "Target audience",
            "reason": "Missing audience.",
            "status": "missing",
            "verification": {},
        },
    ]
    analysis["unclearRequirements"] = []
    analysis["confirmedRequirements"] = []

    unanswered = generate_clarification_questions(
        "Build a website for my business.",
        analysis,
    )
    already_answered = generate_clarification_questions(
        "Build a website for my customers.",
        analysis,
    )

    assert len(unanswered) == 1
    assert unanswered[0]["id"] == "Q-001"
    assert already_answered == []


def test_empty_verified_analysis_produces_no_questions():
    analysis = analysis_response()
    for field in (
        "confirmedRequirements",
        "unclearRequirements",
        "missingInformation",
        "unverifiedRequirements",
        "contradictions",
    ):
        analysis[field] = []

    assert generate_clarification_questions(
        "Build a website for my business.",
        analysis,
    ) == []


def test_unclear_deadline_produces_a_source_backed_high_priority_question():
    analysis = analysis_response()
    analysis["confirmedRequirements"] = []
    analysis["unclearRequirements"] = []
    analysis["missingInformation"] = []
    analysis["deadlines"] = [
        {
            "id": "DDL-001",
            "deadline": "The launch should happen soon.",
            "evidence": "The launch should happen soon.",
            "status": "unclear",
            "verification": {},
        }
    ]

    questions = generate_clarification_questions(
        "The launch should happen soon. This is for our business.",
        analysis,
    )

    assert len(questions) == 1
    assert questions[0]["priority"] == "high"
    assert questions[0]["relatedField"] == "Deadline"
    assert questions[0]["evidence"] == ["The launch should happen soon."]


def test_unverified_unc_requirement_ids_are_supported_without_error():
    analysis = analysis_response()
    analysis["confirmedRequirements"] = []
    analysis["unclearRequirements"] = []
    analysis["missingInformation"] = []
    analysis["unverifiedRequirements"] = [
        {
            "id": "UNC-001",
            "sourceType": "requirement",
            "requirement": "A mobile app should be fast.",
            "evidence": "Build a website",
            "evidenceQuotes": None,
            "category": None,
            "reason": "The quotation does not support a mobile app.",
            "status": "unverified",
            "verification": {
                "quoteFound": True,
                "matchType": "exact",
                "interpretationSupported": False,
                "matchedEvidence": "Build a website",
                "status": "unverified",
                "reason": "The quotation does not support a mobile app.",
            },
        },
        {
            "id": "UNC-002",
            "sourceType": "requirement",
            "requirement": "Use a sleek theme.",
            "evidence": "Not present in text.",
            "evidenceQuotes": None,
            "category": None,
            "reason": "The quotation was not found.",
            "status": "unverified",
            "verification": {
                "quoteFound": False,
                "matchType": "none",
                "interpretationSupported": False,
                "matchedEvidence": None,
                "status": "unverified",
                "reason": "The quotation was not found.",
            },
        },
    ]

    questions = generate_clarification_questions(
        "Build a website for our business.",
        analysis,
    )

    assert len(questions) == 1
    assert questions[0]["sourceType"] == "unsupported_specification"
    assert questions[0]["relatedRequirementId"] == "UNC-001"
    assert questions[0]["evidence"] == ["Build a website"]
