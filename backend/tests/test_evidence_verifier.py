import pytest

from app.schemas.analysis_response import AnalysisSchemaError, validate_analysis_response
from app.validators.contradiction_analyzer import analyze_contradictions
from app.validators.evidence_verifier import verify_analysis_response


def analysis_response():
    return {
        "projectOverview": "A project request.",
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


def confirmed_requirement(requirement, evidence, *, category="functional"):
    return {
        "id": "REQ-001",
        "requirement": requirement,
        "evidence": evidence,
        "category": category,
    }


def test_exact_quote_is_confirmed_and_returned_from_original_text():
    source = "Build a website for our business."
    response = analysis_response()
    response["confirmedRequirements"] = [
        confirmed_requirement("A website is required.", "Build a website")
    ]

    result = verify_analysis_response(source, response)
    requirement = result["confirmedRequirements"][0]

    assert requirement["status"] == "confirmed"
    assert requirement["verification"]["matchType"] == "exact"
    assert requirement["verification"]["matchedEvidence"] == "Build a website"
    assert requirement["verification"]["interpretationSupported"] is True


def test_case_variation_is_mapped_to_exact_original_casing():
    source = "Build a Website for our business."
    response = analysis_response()
    response["confirmedRequirements"] = [
        confirmed_requirement("A website is required.", "build a website")
    ]

    result = verify_analysis_response(source, response)

    assert result["confirmedRequirements"][0]["verification"]["matchType"] == "normalized"
    assert result["confirmedRequirements"][0]["verification"]["matchedEvidence"] == "Build a Website"


def test_whitespace_variation_maps_to_original_spacing():
    source = "Build a website\tfor our\nbusiness."
    response = analysis_response()
    response["confirmedRequirements"] = [
        confirmed_requirement("A website is required.", "Build a website for our business.")
    ]

    result = verify_analysis_response(source, response)

    assert result["confirmedRequirements"][0]["verification"]["matchedEvidence"] == (
        "Build a website\tfor our\nbusiness."
    )


@pytest.mark.parametrize("evidence", ["", None])
def test_empty_or_missing_evidence_cannot_be_confirmed(evidence):
    source = "Build a website for our business."
    response = analysis_response()
    requirement = confirmed_requirement("A website is required.", "placeholder")
    if evidence is None:
        requirement.pop("evidence")
    else:
        requirement["evidence"] = evidence
    response["confirmedRequirements"] = [requirement]

    result = verify_analysis_response(source, response)

    assert result["confirmedRequirements"] == []
    assert result["unverifiedRequirements"][0]["verification"]["quoteFound"] is False


def test_fabricated_quote_is_unverified_and_never_confirmed():
    source = "Build a website for our business."
    response = analysis_response()
    response["confirmedRequirements"] = [
        confirmed_requirement(
            "A mobile app is required.",
            "The client needs a mobile app for field teams.",
        )
    ]

    result = verify_analysis_response(source, response)

    assert result["confirmedRequirements"] == []
    assert result["unverifiedRequirements"][0]["status"] == "unverified"
    assert result["unverifiedRequirements"][0]["verification"]["quoteFound"] is False
    assert result["unverifiedRequirements"][0]["evidence"] == (
        "The client needs a mobile app for field teams."
    )


def test_existing_quote_that_does_not_support_claim_is_unverified():
    source = "Build a website for our business."
    response = analysis_response()
    response["confirmedRequirements"] = [
        confirmed_requirement(
            "A mobile app must support offline payments.",
            "Build a website for our business.",
        )
    ]

    result = verify_analysis_response(source, response)

    assert result["confirmedRequirements"] == []
    assert result["unverifiedRequirements"][0]["verification"]["quoteFound"] is True
    assert result["unverifiedRequirements"][0]["verification"]["interpretationSupported"] is False


def test_vague_requirement_is_unclear_even_when_its_quote_is_valid():
    source = "Build a professional website."
    response = analysis_response()
    response["confirmedRequirements"] = [
        confirmed_requirement("A professional website is required.", source)
    ]

    result = verify_analysis_response(source, response)

    assert result["confirmedRequirements"] == []
    assert result["unclearRequirements"][0]["status"] == "unclear"
    assert "professional" in result["unclearRequirements"][0]["reason"]


def test_specific_actionable_requirement_can_be_confirmed():
    source = "The website must include online booking."
    response = analysis_response()
    response["confirmedRequirements"] = [
        confirmed_requirement("The website must include online booking.", source)
    ]

    result = verify_analysis_response(source, response)

    assert len(result["confirmedRequirements"]) == 1
    assert result["confirmedRequirements"][0]["verification"]["interpretationSupported"] is True


def test_absent_field_remains_missing_and_a_stated_alias_is_not_missing():
    source = "Build a website for my business."
    response = analysis_response()
    response["missingInformation"] = [
        {
            "id": "MIS-001",
            "field": "Target audience",
            "reason": "The intended users are not specified.",
        }
    ]

    result = verify_analysis_response(source, response)

    assert result["missingInformation"][0]["status"] == "missing"
    assert result["missingInformation"][0]["verification"]["quoteFound"] is False

    response["missingInformation"][0]["field"] = "Target audience"
    result = verify_analysis_response("Build a site for our customers.", response)
    assert result["missingInformation"] == []
    assert result["unverifiedRequirements"][0]["sourceType"] == "missingInformation"


def test_deadline_and_budget_require_values_not_just_field_mentions():
    response = analysis_response()
    response["missingInformation"] = [
        {
            "id": "MIS-001",
            "field": "Deadline",
            "reason": "A delivery date is not stated.",
        },
        {
            "id": "MIS-002",
            "field": "Budget",
            "reason": "A project budget is not stated.",
        },
    ]

    result = verify_analysis_response(
        "Build a website. The deadline is not stated and the budget is not stated.",
        response,
    )
    assert [item["field"] for item in result["missingInformation"]] == [
        "Deadline",
        "Budget",
    ]

    response["missingInformation"] = response["missingInformation"][:1]
    result = verify_analysis_response(
        "Build a website. The launch deadline is June 10, 2027.",
        response,
    )
    assert result["missingInformation"] == []
    assert result["unverifiedRequirements"][0]["sourceType"] == "missingInformation"

    result = verify_analysis_response(
        "Build a website and deliver it in two weeks.",
        response,
    )
    assert result["missingInformation"] == []
    assert result["unverifiedRequirements"][0]["verification"]["matchedEvidence"] == (
        "in two weeks"
    )


def test_vague_field_values_become_unclear_instead_of_missing():
    response = analysis_response()
    response["missingInformation"] = [
        {
            "id": "MIS-001",
            "field": "Deadline",
            "reason": "A date is not stated.",
        },
        {
            "id": "MIS-002",
            "field": "Budget",
            "reason": "A budget is not stated.",
        },
    ]

    result = verify_analysis_response(
        "The delivery should happen soon and the budget is flexible.",
        response,
    )

    assert result["missingInformation"] == []
    assert len(result["unclearRequirements"]) == 2
    assert all(item["status"] == "unclear" for item in result["unclearRequirements"])


def test_source_supported_conflicting_dates_are_detected():
    source = (
        "The launch deadline is June 10, 2027. "
        "The launch deadline is June 12, 2027."
    )

    contradictions, _ = analyze_contradictions(source)

    assert len(contradictions) == 1
    assert contradictions[0]["evidence"] == [
        "The launch deadline is June 10, 2027.",
        "The launch deadline is June 12, 2027.",
    ]


def test_verified_contradiction_response_contains_source_mapped_evidence():
    first = "The launch deadline is June 10, 2027."
    second = "The launch deadline is June 12, 2027."
    source = f"{first} {second}"
    response = analysis_response()
    response["contradictions"] = [
        {
            "id": "CON-001",
            "description": "Conflicting launch dates.",
            "evidence": [first, second],
            "reason": "The launch dates differ.",
        }
    ]

    result = verify_analysis_response(source, response)

    assert len(result["contradictions"]) == 1
    contradiction = result["contradictions"][0]
    assert contradiction["verification"]["status"] == "confirmed"
    assert [
        match["matchedEvidence"]
        for match in contradiction["verification"]["evidenceMatches"]
    ] == contradiction["evidence"]
    assert result["unverifiedRequirements"] == []


def test_source_supported_conflicting_quantities_and_percentages_are_detected():
    quantities, _ = analyze_contradictions(
        "The website must include exactly 5 pages. "
        "The website must include exactly 8 pages."
    )
    percentages, _ = analyze_contradictions(
        "Use a 10% discount. Use a 20% discount."
    )
    budgets, _ = analyze_contradictions(
        "The budget is $5,000. The budget is $10,000."
    )

    assert len(quantities) == 1
    assert len(percentages) == 1
    assert len(budgets) == 1


def test_compatible_quantity_bounds_are_not_misclassified_as_instructions():
    contradictions, _ = analyze_contradictions(
        "Use no more than 5 pages. Use at least 5 pages."
    )
    approximate, _ = analyze_contradictions(
        "Use around 5 pages. Use approximately 8 pages."
    )

    assert contradictions == []
    assert approximate == []


def test_same_month_and_day_with_unspecified_year_is_not_a_date_conflict():
    contradictions, _ = analyze_contradictions(
        "The launch is June 10. The launch is June 10, 2027."
    )

    assert contradictions == []


def test_opposing_instructions_are_detected_but_unrelated_dates_are_not():
    contradictions, _ = analyze_contradictions(
        "Include online payments. Do not include online payments."
    )
    unrelated_dates, _ = analyze_contradictions(
        "The launch date is June 10, 2027. The support deadline is June 12, 2027."
    )

    assert len(contradictions) == 1
    assert contradictions[0]["description"] == "Conflicting instructions"
    assert unrelated_dates == []


def test_unsubstantiated_llm_contradiction_is_not_accepted():
    source = "Build a website for our business. Include online payments."
    response = analysis_response()
    response["contradictions"] = [
        {
            "id": "CON-001",
            "description": "The request contradicts itself.",
            "evidence": ["Build a website for our business.", "Include online payments."],
            "reason": "The statements appear to conflict.",
        }
    ]

    result = verify_analysis_response(source, response)

    assert result["contradictions"] == []
    assert result["unverifiedRequirements"][0]["sourceType"] == "contradiction"
    assert result["unverifiedRequirements"][0]["verification"]["quoteFound"] is True


def test_invalid_requirement_objects_are_rejected_before_verification():
    response = analysis_response()
    response["confirmedRequirements"] = [
        {
            "id": "REQ-001",
            "requirement": "A website is required.",
            "evidence": "Build a website.",
            "category": [],
        }
    ]

    with pytest.raises(AnalysisSchemaError):
        validate_analysis_response(response)


def test_all_confirmed_evidence_is_an_exact_original_substring():
    source = 'Use C++ (v2.0) & "A/B" for the client.'
    response = analysis_response()
    response["confirmedRequirements"] = [
        confirmed_requirement(
            "Use C++ v2.0 and A/B.",
            'Use C++ (v2.0) & "A/B"',
        )
    ]

    result = verify_analysis_response(source, response)

    assert result["confirmedRequirements"][0]["verification"]["matchedEvidence"] == (
        'Use C++ (v2.0) & "A/B"'
    )


def test_ambiguous_missing_field_promotion_is_stable_across_reverification():
    from app.services.verified_analysis import reverify_analysis

    source = (
        "Build a website for everyone with several pages. "
        "The budget is flexible and delivery should happen soon."
    )
    response = analysis_response()
    response["missingInformation"] = [
        {"id": "MIS-001", "field": "Target audience", "reason": "Audience unclear."},
        {"id": "MIS-002", "field": "Page count", "reason": "Page count unclear."},
        {"id": "MIS-003", "field": "Budget", "reason": "Budget unclear."},
        {"id": "MIS-004", "field": "Deadline", "reason": "Deadline unclear."},
    ]

    first_pass = verify_analysis_response(source, response)
    second_pass = reverify_analysis(source, first_pass)
    third_pass = reverify_analysis(source, second_pass)

    assert len(first_pass["unclearRequirements"]) == 4
    assert first_pass["unverifiedRequirements"] == []
    assert second_pass == first_pass
    assert third_pass == first_pass


def test_supported_paraphrases_are_confirmed_while_unsupported_claims_stay_unverified():
    source = (
        "Build a website for our business. Customers can book appointments online. "
        "Users should be able to register. Admin dashboard must export reports."
    )
    response = analysis_response()
    response["confirmedRequirements"] = [
        {
            "id": "REQ-001",
            "requirement": "A website is requested.",
            "evidence": "Build a website for our business.",
            "category": "functional",
        },
        {
            "id": "REQ-002",
            "requirement": "Allow online booking of appointments for customers.",
            "evidence": "Customers can book appointments online.",
            "category": "functional",
        },
        {
            "id": "REQ-003",
            "requirement": "Support user registration.",
            "evidence": "Users should be able to register.",
            "category": "functional",
        },
        {
            "id": "REQ-004",
            "requirement": "Build a website and mobile app.",
            "evidence": "Build a website for our business.",
            "category": "functional",
        },
        {
            "id": "REQ-005",
            "requirement": "User dashboard must export reports.",
            "evidence": "Admin dashboard must export reports.",
            "category": "functional",
        },
    ]

    result = verify_analysis_response(source, response)

    assert [item["id"] for item in result["confirmedRequirements"]] == [
        "REQ-001",
        "REQ-002",
        "REQ-003",
    ]
    assert [item["id"] for item in result["unverifiedRequirements"]] == [
        "REQ-004",
        "REQ-005",
    ]
