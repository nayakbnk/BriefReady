"""Typed and validated clarification question response."""

import re
from typing import Any, List, Literal, Optional, TypedDict, cast

QuestionPriority = Literal["high", "medium", "low"]
QuestionSourceType = Literal[
    "missing_information",
    "unclear_requirement",
    "contradiction",
    "unsupported_specification",
]


class ClientClarificationQuestion(TypedDict):
    id: str
    question: str
    priority: QuestionPriority
    reason: str
    relatedRequirementId: Optional[str]
    relatedField: Optional[str]
    sourceType: QuestionSourceType
    evidence: Optional[List[str]]


class ClarificationQuestionsSchemaError(ValueError):
    """Raised when generated clarification questions are invalid."""


def validate_clarification_questions(
    value: Any,
) -> List[ClientClarificationQuestion]:
    if not isinstance(value, list):
        raise ClarificationQuestionsSchemaError(
            "clarificationQuestions must be an array."
        )

    validated: List[ClientClarificationQuestion] = []
    ids = set()
    normalized_questions = set()
    expected_fields = {
        "id",
        "question",
        "priority",
        "reason",
        "relatedRequirementId",
        "relatedField",
        "sourceType",
        "evidence",
    }
    source_types = {
        "missing_information",
        "unclear_requirement",
        "contradiction",
        "unsupported_specification",
    }
    priorities = {"high", "medium", "low"}

    for index, item in enumerate(value):
        if not isinstance(item, dict) or set(item) != expected_fields:
            raise ClarificationQuestionsSchemaError(
                f"clarificationQuestions[{index}] has an invalid structure."
            )
        if not isinstance(item["id"], str) or not re.fullmatch(
            r"Q-\d{3,}", item["id"]
        ):
            raise ClarificationQuestionsSchemaError(
                f"clarificationQuestions[{index}].id is invalid."
            )
        if item["id"] in ids:
            raise ClarificationQuestionsSchemaError("Question IDs must be unique.")
        ids.add(item["id"])
        if not isinstance(item["question"], str) or not item["question"].strip():
            raise ClarificationQuestionsSchemaError(
                f"clarificationQuestions[{index}].question must be non-empty."
            )
        normalized = re.sub(r"\W+", " ", item["question"].casefold()).strip()
        if normalized in normalized_questions:
            raise ClarificationQuestionsSchemaError(
                "Clarification questions must not be duplicated."
            )
        normalized_questions.add(normalized)
        if not isinstance(item["priority"], str) or item["priority"] not in priorities:
            raise ClarificationQuestionsSchemaError(
                f"clarificationQuestions[{index}].priority is invalid."
            )
        if not isinstance(item["reason"], str) or not item["reason"].strip():
            raise ClarificationQuestionsSchemaError(
                f"clarificationQuestions[{index}].reason must be non-empty."
            )
        related_id = item["relatedRequirementId"]
        if related_id is not None and (
            not isinstance(related_id, str)
            or not re.fullmatch(r"(?:REQ|UNC)-\d{3,}", related_id)
        ):
            raise ClarificationQuestionsSchemaError(
                f"clarificationQuestions[{index}].relatedRequirementId is invalid."
            )
        related_field = item["relatedField"]
        if related_field is not None and (
            not isinstance(related_field, str) or not related_field.strip()
        ):
            raise ClarificationQuestionsSchemaError(
                f"clarificationQuestions[{index}].relatedField is invalid."
            )
        if not isinstance(item["sourceType"], str) or item["sourceType"] not in source_types:
            raise ClarificationQuestionsSchemaError(
                f"clarificationQuestions[{index}].sourceType is invalid."
            )
        evidence = item["evidence"]
        if evidence is not None and (
            not isinstance(evidence, list)
            or not evidence
            or any(not isinstance(quote, str) or not quote.strip() for quote in evidence)
        ):
            raise ClarificationQuestionsSchemaError(
                f"clarificationQuestions[{index}].evidence is invalid."
            )
        validated.append(dict(item))

    return cast(List[ClientClarificationQuestion], validated)
