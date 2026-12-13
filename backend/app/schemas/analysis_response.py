"""Analysis response types and strict validation for provider-generated JSON."""

import re
from typing import Any, Dict, List, Literal, NotRequired, Optional, Set, TypedDict, cast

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
RelationshipType = Literal[
    "depends_on",
    "prerequisite_for",
    "related_to",
    "blocked_by_unresolved",
]
RelationshipCertainty = Literal["explicit", "uncertain"]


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


class LLMRequirementRelationship(TypedDict):
    id: str
    sourceId: str
    targetId: str
    type: RelationshipType
    description: str
    certainty: RelationshipCertainty
    evidence: Optional[str]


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
    requirementRelationships: NotRequired[List[LLMRequirementRelationship]]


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


class RequirementRelationship(TypedDict):
    id: str
    sourceId: str
    targetId: str
    type: RelationshipType
    description: str
    certainty: RelationshipCertainty
    evidence: Optional[str]
    status: Literal["confirmed", "uncertain"]
    verification: EvidenceVerification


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
    requirementRelationships: List[RequirementRelationship]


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
_OPTIONAL_ROOT_FIELDS = {"requirementRelationships"}
_RELATIONSHIP_TYPES = {
    "depends_on",
    "prerequisite_for",
    "related_to",
    "blocked_by_unresolved",
}
_RELATIONSHIP_CERTAINTIES = {"explicit", "uncertain"}
_RELATIONSHIP_REF_PATTERN = re.compile(r"^(?:REQ|UNC|MIS|CST|DDL|RES|DEL)-\d{3,}$")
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

ANALYSIS_RESPONSE_JSON_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": [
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
        "requirementRelationships",
    ],
    "properties": {
        "projectOverview": {"type": "string"},
        "confirmedRequirements": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "requirement", "evidence", "category"],
                "properties": {
                    "id": {"type": "string"},
                    "requirement": {"type": "string"},
                    "evidence": {"type": ["string", "null"]},
                    "category": {"type": "string", "enum": sorted(_CATEGORY_VALUES)},
                },
            },
        },
        "unclearRequirements": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "requirement", "evidence", "reason"],
                "properties": {
                    "id": {"type": "string"},
                    "requirement": {"type": "string"},
                    "evidence": {"type": ["string", "null"]},
                    "reason": {"type": "string"},
                },
            },
        },
        "missingInformation": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "field", "reason"],
                "properties": {
                    "id": {"type": "string"},
                    "field": {"type": "string"},
                    "reason": {"type": "string"},
                },
            },
        },
        "contradictions": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "description", "evidence", "reason"],
                "properties": {
                    "id": {"type": "string"},
                    "description": {"type": "string"},
                    "evidence": {
                        "type": "array",
                        "minItems": 2,
                        "items": {"type": "string"},
                    },
                    "reason": {"type": "string"},
                },
            },
        },
        "constraints": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "constraint", "evidence"],
                "properties": {
                    "id": {"type": "string"},
                    "constraint": {"type": "string"},
                    "evidence": {"type": "string"},
                },
            },
        },
        "deadlines": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "deadline", "evidence"],
                "properties": {
                    "id": {"type": "string"},
                    "deadline": {"type": "string"},
                    "evidence": {"type": "string"},
                },
            },
        },
        "responsibilities": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "responsibility", "evidence"],
                "properties": {
                    "id": {"type": "string"},
                    "responsibility": {"type": "string"},
                    "evidence": {"type": "string"},
                },
            },
        },
        "potentialDeliverables": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "deliverable", "evidence"],
                "properties": {
                    "id": {"type": "string"},
                    "deliverable": {"type": "string"},
                    "evidence": {"type": "string"},
                },
            },
        },
        "clarificationQuestions": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "question", "relatedField", "priority", "reason"],
                "properties": {
                    "id": {"type": "string"},
                    "question": {"type": "string"},
                    "relatedField": {"type": "string"},
                    "priority": {"type": "string", "enum": sorted(_PRIORITY_VALUES)},
                    "reason": {"type": "string"},
                },
            },
        },
        "requirementRelationships": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "id",
                    "sourceId",
                    "targetId",
                    "type",
                    "description",
                    "certainty",
                    "evidence",
                ],
                "properties": {
                    "id": {"type": "string"},
                    "sourceId": {"type": "string"},
                    "targetId": {"type": "string"},
                    "type": {"type": "string", "enum": sorted(_RELATIONSHIP_TYPES)},
                    "description": {"type": "string"},
                    "certainty": {
                        "type": "string",
                        "enum": sorted(_RELATIONSHIP_CERTAINTIES),
                    },
                    "evidence": {"type": ["string", "null"]},
                },
            },
        },
    },
}


def _normalize_finding_id(value: Any, allowed_prefixes: str) -> Any:
    if not isinstance(value, str):
        return value
    match = re.fullmatch(
        rf"({allowed_prefixes})-(\d{{1,3}})",
        value.strip(),
        re.IGNORECASE,
    )
    if not match:
        return value
    return f"{match.group(1).upper()}-{int(match.group(2)):03d}"


def normalize_llm_analysis_payload(value: Any) -> Any:
    """Unwrap benign envelope objects/arrays and normalize enum casing safely."""
    current = value
    if isinstance(current, list) and len(current) == 1 and isinstance(current[0], dict):
        current = current[0]
    if isinstance(current, dict) and len(current) == 1:
        for key in ("analysis", "data", "result", "response"):
            if key in current and isinstance(current[key], dict):
                current = current[key]
                break
    if not isinstance(current, dict):
        return value

    normalized = dict(current)
    if normalized.get("requirementRelationships") is None and "requirementRelationships" in normalized:
        normalized["requirementRelationships"] = []

    section_specs = (
        ("confirmedRequirements", "REQ", {"id", "requirement", "evidence", "category"}),
        ("unclearRequirements", "UNC", {"id", "requirement", "evidence", "reason"}),
        ("missingInformation", "MIS", {"id", "field", "reason"}),
        ("contradictions", "CON", {"id", "description", "evidence", "reason"}),
        ("constraints", "CST", {"id", "constraint", "evidence"}),
        ("deadlines", "DDL", {"id", "deadline", "evidence"}),
        ("responsibilities", "RES", {"id", "responsibility", "evidence"}),
        ("potentialDeliverables", "DEL", {"id", "deliverable", "evidence"}),
        ("clarificationQuestions", "QST", {"id", "question", "relatedField", "priority", "reason"}),
        (
            "requirementRelationships",
            "REL",
            {"id", "sourceId", "targetId", "type", "description", "certainty", "evidence"},
        ),
    )
    for field, prefix, allowed_keys in section_specs:
        entries = normalized.get(field)
        if not isinstance(entries, list):
            continue
        next_entries = []
        for entry in entries:
            if not isinstance(entry, dict):
                next_entries.append(entry)
                continue
            item = {k: v for k, v in entry.items() if k in allowed_keys}
            if "id" in item:
                item["id"] = _normalize_finding_id(item["id"], prefix)
            if field == "requirementRelationships":
                for ref_key in ("sourceId", "targetId"):
                    if ref_key in item:
                        item[ref_key] = _normalize_finding_id(
                            item[ref_key],
                            "REQ|UNC|MIS|CST|DDL|RES|DEL",
                        )
            if isinstance(item.get("category"), str):
                cat = item["category"].strip().lower().replace("_", "-")
                if cat in {"non functional", "nonfunctional"}:
                    cat = "non-functional"
                item["category"] = cat
            if isinstance(item.get("priority"), str):
                item["priority"] = item["priority"].strip().lower()
            if isinstance(item.get("type"), str):
                item["type"] = item["type"].strip().lower().replace("-", "_").replace(" ", "_")
            if isinstance(item.get("certainty"), str):
                item["certainty"] = item["certainty"].strip().lower()
            next_entries.append(item)
        normalized[field] = next_entries
    return normalized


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


def _validate_relationships(
    entries: Any,
    used_ids: Set[str],
) -> List[LLMRequirementRelationship]:
    if not isinstance(entries, list):
        raise AnalysisSchemaError("requirementRelationships must be an array.")

    expected_fields = {
        "id",
        "sourceId",
        "targetId",
        "type",
        "description",
        "certainty",
        "evidence",
    }
    validated: List[LLMRequirementRelationship] = []
    for index, entry in enumerate(entries):
        path = f"requirementRelationships[{index}]"
        if not isinstance(entry, dict):
            raise AnalysisSchemaError(f"{path} must be an object.")
        entry_fields = set(entry)
        if entry_fields == expected_fields - {"evidence"}:
            validated_entry = dict(entry)
            validated_entry["evidence"] = None
        elif entry_fields == expected_fields:
            validated_entry = dict(entry)
        else:
            raise AnalysisSchemaError(f"{path} has an unexpected field structure.")

        entry_id = _require_text(validated_entry["id"], f"{path}.id")
        if re.fullmatch(r"REL-\d{3}", entry_id) is None:
            raise AnalysisSchemaError(f"{path}.id has an invalid format.")
        if entry_id in used_ids:
            raise AnalysisSchemaError(f"{path}.id must be unique.")
        used_ids.add(entry_id)

        source_id = _require_text(validated_entry["sourceId"], f"{path}.sourceId")
        target_id = _require_text(validated_entry["targetId"], f"{path}.targetId")
        if (
            _RELATIONSHIP_REF_PATTERN.fullmatch(source_id) is None
            or _RELATIONSHIP_REF_PATTERN.fullmatch(target_id) is None
            or source_id == target_id
        ):
            raise AnalysisSchemaError(
                f"{path} must link two distinct valid requirement or finding IDs."
            )

        rel_type = validated_entry["type"]
        if not isinstance(rel_type, str) or rel_type not in _RELATIONSHIP_TYPES:
            raise AnalysisSchemaError(f"{path}.type is not supported.")

        certainty = validated_entry["certainty"]
        if not isinstance(certainty, str) or certainty not in _RELATIONSHIP_CERTAINTIES:
            raise AnalysisSchemaError(f"{path}.certainty is not supported.")

        _require_text(validated_entry["description"], f"{path}.description")
        evidence = validated_entry["evidence"]
        if evidence is not None and not isinstance(evidence, str):
            raise AnalysisSchemaError(f"{path}.evidence must be a string when provided.")

        validated.append(cast(LLMRequirementRelationship, validated_entry))

    return validated


def validate_analysis_response(value: Any) -> LLMAnalysisResponse:
    """Validate model output; absent requirement evidence is retained as None."""
    if not isinstance(value, dict):
        raise AnalysisSchemaError("Analysis response must be a JSON object.")
    keys = set(value)
    if not _ROOT_FIELDS.issubset(keys) or not keys.issubset(
        _ROOT_FIELDS | _OPTIONAL_ROOT_FIELDS
    ):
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

    if "requirementRelationships" in value:
        validated_payload["requirementRelationships"] = _validate_relationships(
            value["requirementRelationships"],
            used_ids,
        )

    return cast(LLMAnalysisResponse, validated_payload)
