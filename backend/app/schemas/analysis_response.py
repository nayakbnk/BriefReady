"""Analysis response types and strict validation for provider-generated JSON."""

import re
from typing import Any, Dict, List, Literal, Optional, Set, TypedDict, cast

RequirementCategory = Literal[
    "functional",
    "non-functional",
    "content",
    "design",
    "integration",
    "security",
    "performance",
    "other",
]
QuestionPriority = Literal["high", "medium", "low"]


class LLMConfirmedRequirement(TypedDict):
    id: str
    requirement: str
    evidence: Optional[str]
    category: RequirementCategory


class LLMUnclearRequirement(TypedDict):
    id: str
    requirement: str
    evidence: Optional[str]
    reason: str


class LLMMissingInformation(TypedDict):
    id: str
    field: str
    reason: str


class LLMContradiction(TypedDict):
    id: str
    description: str
    evidence: List[str]
    reason: str


class LLMConstraint(TypedDict):
    id: str
    constraint: str
    evidence: str


class LLMDeadline(TypedDict):
    id: str
    deadline: str
    evidence: str


class LLMResponsibility(TypedDict):
    id: str
    responsibility: str
    evidence: str


class LLMPotentialDeliverable(TypedDict):
    id: str
    deliverable: str
    evidence: str


class LLMClarificationQuestion(TypedDict):
    id: str
    question: str
    relatedField: str
    priority: QuestionPriority
    reason: str


class LLMAnalysisResponse(TypedDict):
    projectOverview: str
    confirmedRequirements: List[LLMConfirmedRequirement]
    unclearRequirements: List[LLMUnclearRequirement]
    missingInformation: List[LLMMissingInformation]
    contradictions: List[LLMContradiction]
    constraints: List[LLMConstraint]
    deadlines: List[LLMDeadline]
    responsibilities: List[LLMResponsibility]
    potentialDeliverables: List[LLMPotentialDeliverable]
    clarificationQuestions: List[LLMClarificationQuestion]


RequirementStatus = Literal["confirmed", "unclear", "missing", "unverified"]
EvidenceMatchType = Literal["exact", "normalized", "none"]


class EvidenceVerification(TypedDict):
    quoteFound: bool
    matchType: EvidenceMatchType
    interpretationSupported: bool
    matchedEvidence: Optional[str]
    status: RequirementStatus
    reason: str


class ConfirmedRequirement(TypedDict):
    id: str
    requirement: str
    evidence: str
    category: RequirementCategory
    status: Literal["confirmed"]
    verification: EvidenceVerification


class UnclearRequirement(TypedDict):
    id: str
    requirement: str
    evidence: str
    reason: str
    status: Literal["unclear"]
    verification: EvidenceVerification


UnverifiedSourceType = Literal[
    "requirement",
    "constraint",
    "deadline",
    "responsibility",
    "deliverable",
    "missingInformation",
    "contradiction",
]


class UnverifiedRequirement(TypedDict):
    id: str
    sourceType: UnverifiedSourceType
    requirement: str
    evidence: Optional[str]
    evidenceQuotes: Optional[List[str]]
    category: Optional[RequirementCategory]
    reason: str
    status: Literal["unverified"]
    verification: EvidenceVerification


class MissingInformation(TypedDict):
    id: str
    field: str
    reason: str
    status: Literal["missing"]
    verification: EvidenceVerification


class EvidenceMatchVerification(TypedDict):
    quoteFound: Literal[True]
    matchType: Literal["exact", "normalized"]
    matchedEvidence: str


class ContradictionVerification(TypedDict):
    status: Literal["confirmed"]
    interpretationSupported: Literal[True]
    evidenceMatches: List[EvidenceMatchVerification]
    reason: str


class Contradiction(TypedDict):
    id: str
    description: str
    evidence: List[str]
    reason: str
    verification: ContradictionVerification


class VerifiedConstraint(TypedDict):
    id: str
    constraint: str
    evidence: str
    status: Literal["confirmed", "unclear"]
    verification: EvidenceVerification


class VerifiedDeadline(TypedDict):
    id: str
    deadline: str
    evidence: str
    status: Literal["confirmed", "unclear"]
    verification: EvidenceVerification


class VerifiedResponsibility(TypedDict):
    id: str
    responsibility: str
    evidence: str
    status: Literal["confirmed", "unclear"]
    verification: EvidenceVerification


class VerifiedPotentialDeliverable(TypedDict):
    id: str
    deliverable: str
    evidence: str
    status: Literal["confirmed", "unclear"]
    verification: EvidenceVerification


class ClarificationQuestion(TypedDict):
    id: str
    question: str
    relatedField: str
    priority: QuestionPriority
    reason: str


class AnalysisResponse(TypedDict):
    projectOverview: str
    confirmedRequirements: List[ConfirmedRequirement]
    unclearRequirements: List[UnclearRequirement]
    missingInformation: List[MissingInformation]
    unverifiedRequirements: List[UnverifiedRequirement]
    contradictions: List[Contradiction]
    constraints: List[VerifiedConstraint]
    deadlines: List[VerifiedDeadline]
    responsibilities: List[VerifiedResponsibility]
    potentialDeliverables: List[VerifiedPotentialDeliverable]
    clarificationQuestions: List[ClarificationQuestion]


class AnalysisSchemaError(ValueError):
    """Raised when an LLM response does not match the analysis response schema."""


_ROOT_FIELDS = {
    "projectOverview",
    "confirmedRequirements",
    "unclearRequirements",
    "missingInformation",
    "contradictions",
    "constraints",
    "deadlines",
    "responsibilities",
    "potentialDeliverables",
    "clarificationQuestions",
}
_CATEGORY_VALUES = {
    "functional",
    "non-functional",
    "content",
    "design",
    "integration",
    "security",
    "performance",
    "other",
}
_PRIORITY_VALUES = {"high", "medium", "low"}


def _require_text(value: Any, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AnalysisSchemaError(f"{path} must be a non-empty string.")
    return value


def _validate_entries(
    payload: Dict[str, Any],
    field: str,
    id_prefix: str,
    expected_fields: Set[str],
    used_ids: Set[str],
    *,
    optional_evidence: bool = False,
) -> List[Dict[str, Any]]:
    entries = payload[field]
    if not isinstance(entries, list):
        raise AnalysisSchemaError(f"{field} must be an array.")

    validated_entries = []
    for index, entry in enumerate(entries):
        path = f"{field}[{index}]"
        if not isinstance(entry, dict):
            raise AnalysisSchemaError(f"{path} must be an object.")
        entry_fields = set(entry)
        if optional_evidence and entry_fields == expected_fields - {"evidence"}:
            validated_entry = dict(entry)
            validated_entry["evidence"] = None
        elif entry_fields == expected_fields:
            validated_entry = dict(entry)
        else:
            raise AnalysisSchemaError(f"{path} has an unexpected field structure.")

        entry_id = _require_text(validated_entry["id"], f"{path}.id")
        if re.fullmatch(rf"{id_prefix}-\d{{3}}", entry_id) is None:
            raise AnalysisSchemaError(f"{path}.id has an invalid format.")
        if entry_id in used_ids:
            raise AnalysisSchemaError(f"{path}.id must be unique.")
        used_ids.add(entry_id)

        for key in expected_fields - {"id", "category", "priority", "evidence"}:
            _require_text(validated_entry[key], f"{path}.{key}")

        if "category" in expected_fields:
            category = validated_entry["category"]
            if not isinstance(category, str) or category not in _CATEGORY_VALUES:
                raise AnalysisSchemaError(f"{path}.category is not supported.")

        if "priority" in expected_fields:
            priority = validated_entry["priority"]
            if not isinstance(priority, str) or priority not in _PRIORITY_VALUES:
                raise AnalysisSchemaError(f"{path}.priority is not supported.")

        if "evidence" in expected_fields:
            evidence = validated_entry["evidence"]
            if optional_evidence:
                if evidence is not None and not isinstance(evidence, str):
                    raise AnalysisSchemaError(f"{path}.evidence must be a string when provided.")
            elif field == "contradictions":
                if (
                    not isinstance(evidence, list)
                    or len(evidence) < 2
                    or any(not isinstance(quote, str) or not quote.strip() for quote in evidence)
                ):
                    raise AnalysisSchemaError(
                        f"{path}.evidence must contain at least two non-empty quotations."
                    )
            else:
                _require_text(evidence, f"{path}.evidence")

        validated_entries.append(validated_entry)

    return validated_entries


def validate_analysis_response(value: Any) -> LLMAnalysisResponse:
    """Validate Phase 4 model output; absent requirement evidence is retained as None."""
    if not isinstance(value, dict):
        raise AnalysisSchemaError("Analysis response must be a JSON object.")
    if set(value) != _ROOT_FIELDS:
        raise AnalysisSchemaError("Analysis response has missing or unexpected fields.")

    _require_text(value["projectOverview"], "projectOverview")
    used_ids: Set[str] = set()
    entry_specs = (
        ("confirmedRequirements", "REQ", {"id", "requirement", "evidence", "category"}, True),
        ("unclearRequirements", "UNC", {"id", "requirement", "evidence", "reason"}, True),
        ("missingInformation", "MIS", {"id", "field", "reason"}, False),
        ("contradictions", "CON", {"id", "description", "evidence", "reason"}, False),
        ("constraints", "CST", {"id", "constraint", "evidence"}, False),
        ("deadlines", "DDL", {"id", "deadline", "evidence"}, False),
        ("responsibilities", "RES", {"id", "responsibility", "evidence"}, False),
        ("potentialDeliverables", "DEL", {"id", "deliverable", "evidence"}, False),
        (
            "clarificationQuestions",
            "QST",
            {"id", "question", "relatedField", "priority", "reason"},
            False,
        ),
    )
    validated_payload = dict(value)

    for field, id_prefix, expected_fields, optional_evidence in entry_specs:
        validated_payload[field] = _validate_entries(
            value,
            field,
            id_prefix,
            expected_fields,
            used_ids,
            optional_evidence=optional_evidence,
        )

    return cast(LLMAnalysisResponse, validated_payload)
