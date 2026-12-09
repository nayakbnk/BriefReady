import copy

import pytest

from app.schemas.analysis_response import (
    AnalysisSchemaError,
    validate_analysis_response,
)


def valid_analysis():
    return {
        "projectOverview": "A site is requested for a business.",
        "confirmedRequirements": [
            {
                "id": "REQ-001",
                "requirement": "A website is requested.",
                "evidence": "Build a website for our business.",
                "category": "functional",
            }
        ],
        "unclearRequirements": [
            {
                "id": "UNC-001",
                "requirement": "The website should look modern.",
                "evidence": "It should look modern.",
                "reason": "The term modern has no defined design criteria.",
            }
        ],
        "missingInformation": [
            {
                "id": "MIS-001",
                "field": "Target audience",
                "reason": "The request does not identify intended users.",
            }
        ],
        "contradictions": [
            {
                "id": "CON-001",
                "description": "Two statements conflict.",
                "evidence": ["Finish in one week.", "Do not finish before next month."],
                "reason": "The stated delivery dates conflict.",
            }
        ],
        "constraints": [
            {
                "id": "CST-001",
                "constraint": "Use the supplied copy.",
                "evidence": "Use the supplied copy.",
            }
        ],
        "deadlines": [
            {
                "id": "DDL-001",
                "deadline": "By Friday.",
                "evidence": "Deliver it by Friday.",
            }
        ],
        "responsibilities": [
            {
                "id": "RES-001",
                "responsibility": "The client supplies images.",
                "evidence": "I will send the images.",
            }
        ],
        "potentialDeliverables": [
            {
                "id": "DEL-001",
                "deliverable": "A business website.",
                "evidence": "Build a website for our business.",
            }
        ],
        "clarificationQuestions": [
            {
                "id": "QST-001",
                "question": "Who is the target audience?",
                "relatedField": "Target audience",
                "priority": "high",
                "reason": "The audience is not described.",
            }
        ],
    }


def test_valid_analysis_response_is_preserved_without_rewriting():
    response = valid_analysis()

    validated = validate_analysis_response(response)

    assert validated == response
    assert validated["confirmedRequirements"][0]["evidence"] == (
        "Build a website for our business."
    )


@pytest.mark.parametrize(
    "mutate",
    [
        lambda value: value.pop("deadlines"),
        lambda value: value["confirmedRequirements"][0].update(category=[]),
        lambda value: value["clarificationQuestions"][0].update(priority=[]),
        lambda value: value["contradictions"][0].update(evidence=["one"]),
        lambda value: value["unclearRequirements"][0].update(id="REQ-001"),
    ],
)
def test_invalid_analysis_shapes_are_rejected(mutate):
    response = valid_analysis()
    mutate(response)

    with pytest.raises(AnalysisSchemaError):
        validate_analysis_response(response)


def test_duplicate_entry_ids_are_rejected():
    response = valid_analysis()
    response["confirmedRequirements"].append(
        copy.deepcopy(response["confirmedRequirements"][0])
    )

    with pytest.raises(AnalysisSchemaError, match="unique"):
        validate_analysis_response(response)
