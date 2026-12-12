"""Strict request validation for project document exports."""

from typing import Any, Dict, List, Literal, Optional, Set, TypedDict, cast

_TEXT_LIMIT = 10_000
_ITEM_LIMIT = 200

BriefItemStatus = Literal["confirmed", "unclear", "potential", "missing"]
QuestionSourceType = Literal[
    "missing_information",
    "unclear_requirement",
    "contradiction",
    "unsupported_specification",
]
BriefListField = Literal[
    "objectives",
    "confirmedRequirements",
    "functionalRequirements",
    "potentialDeliverables",
    "constraints",
    "deadlines",
    "milestones",
    "responsibilities",
    "acceptanceCriteria",
    "unclearRequirements",
    "missingInformation",
]


class ExportBriefItem(TypedDict):
    id: str
    sourceId: Optional[str]
    text: str
    status: BriefItemStatus
    evidence: Optional[str]
    note: Optional[str]


class ExportBrief(TypedDict):
    title: str
    overview: str
    objectives: List[ExportBriefItem]
    confirmedRequirements: List[ExportBriefItem]
    functionalRequirements: List[ExportBriefItem]
    potentialDeliverables: List[ExportBriefItem]
    constraints: List[ExportBriefItem]
    deadlines: List[ExportBriefItem]
    milestones: List[ExportBriefItem]
    responsibilities: List[ExportBriefItem]
    acceptanceCriteria: List[ExportBriefItem]
    unclearRequirements: List[ExportBriefItem]
    missingInformation: List[ExportBriefItem]


class ExportDeliverable(TypedDict):
    id: str
    title: str
    description: str
    sourceRequirementId: Optional[str]
    evidence: Optional[str]
    status: Literal["pending", "completed"]
    source: Literal["generated", "user"]


class ExportQuestion(TypedDict):
    id: str
    question: str
    priority: Literal["high", "medium", "low"]
    reason: str
    relatedRequirementId: Optional[str]
    relatedField: Optional[str]
    sourceType: QuestionSourceType
    evidence: Optional[List[str]]
    resolved: bool
    note: str


class _OptionalExportFields(TypedDict, total=False):
    resolutions: Optional[Dict[str, Any]]


class DocumentExportRequest(_OptionalExportFields):
    projectDescription: str
    analysis: Dict[str, Any]
    brief: ExportBrief
    deliverables: Optional[List[ExportDeliverable]]
    questions: Optional[List[ExportQuestion]]


class DocumentExportSchemaError(ValueError):
    """Raised when an export request does not match the supported schema."""


_BRIEF_LIST_FIELDS = (
    "objectives",
    "confirmedRequirements",
    "functionalRequirements",
    "potentialDeliverables",
    "constraints",
    "deadlines",
    "milestones",
    "responsibilities",
    "acceptanceCriteria",
    "unclearRequirements",
    "missingInformation",
)
_ITEM_STATUSES = {"confirmed", "unclear", "potential", "missing"}
_QUESTION_PRIORITIES = {"high", "medium", "low"}
_QUESTION_SOURCE_TYPES = {
    "missing_information",
    "unclear_requirement",
    "contradiction",
    "unsupported_specification",
}


def _require_text(
    value: Any,
    path: str,
    *,
    allow_empty: bool = False,
    max_length: int = _TEXT_LIMIT,
) -> str:
    if (
        not isinstance(value, str)
        or (not allow_empty and not value.strip())
        or len(value) > max_length
    ):
        raise DocumentExportSchemaError(f"{path} is invalid.")
    return value


def _require_exact_fields(
    value: Any,
    fields: Set[str],
    path: str,
) -> Dict[str, Any]:
    if not isinstance(value, dict) or set(value) != fields:
        raise DocumentExportSchemaError(f"{path} has missing or unexpected fields.")
    return value


def _validate_brief(value: Any) -> ExportBrief:
    fields = {"title", "overview", *_BRIEF_LIST_FIELDS}
    brief = _require_exact_fields(value, fields, "brief")
    _require_text(brief["title"], "brief.title", allow_empty=True)
    _require_text(brief["overview"], "brief.overview", allow_empty=True)
    validated: Dict[str, Any] = {
        "title": brief["title"],
        "overview": brief["overview"],
    }

    for field in _BRIEF_LIST_FIELDS:
        entries = brief[field]
        if not isinstance(entries, list) or len(entries) > _ITEM_LIMIT:
            raise DocumentExportSchemaError(f"brief.{field} is invalid.")
        expected_item_fields = {"id", "sourceId", "text", "status", "evidence", "note"}
        seen_ids = set()
        validated_entries: List[ExportBriefItem] = []
        for index, raw_item in enumerate(entries):
            path = f"brief.{field}[{index}]"
            item = _require_exact_fields(raw_item, expected_item_fields, path)
            item_id = _require_text(item["id"], f"{path}.id", max_length=120)
            if item_id in seen_ids:
                raise DocumentExportSchemaError(f"{path}.id must be unique.")
            seen_ids.add(item_id)
            source_id = item["sourceId"]
            if source_id is not None:
                _require_text(source_id, f"{path}.sourceId", max_length=120)
            text = _require_text(item["text"], f"{path}.text", allow_empty=True)
            status = item["status"]
            if not isinstance(status, str) or status not in _ITEM_STATUSES:
                raise DocumentExportSchemaError(f"{path}.status is invalid.")
            evidence = item["evidence"]
            note = item["note"]
            if evidence is not None:
                _require_text(evidence, f"{path}.evidence", allow_empty=True)
            if note is not None:
                _require_text(note, f"{path}.note", allow_empty=True)
            validated_entries.append(
                {
                    "id": item_id,
                    "sourceId": source_id,
                    "text": text,
                    "status": cast(BriefItemStatus, status),
                    "evidence": evidence,
                    "note": note,
                }
            )
        validated[field] = validated_entries
    return cast(ExportBrief, validated)


def _validate_deliverables(value: Any) -> Optional[List[ExportDeliverable]]:
    if value is None:
        return None
    if not isinstance(value, list) or len(value) > _ITEM_LIMIT:
        raise DocumentExportSchemaError("deliverables is invalid.")

    expected_fields = {
        "id",
        "title",
        "description",
        "sourceRequirementId",
        "evidence",
        "status",
        "source",
    }
    validated: List[ExportDeliverable] = []
    seen_ids = set()
    for index, raw_item in enumerate(value):
        path = f"deliverables[{index}]"
        item = _require_exact_fields(raw_item, expected_fields, path)
        item_id = _require_text(item["id"], f"{path}.id", max_length=120)
        if item_id in seen_ids:
            raise DocumentExportSchemaError("deliverable IDs must be unique.")
        seen_ids.add(item_id)
        title = _require_text(item["title"], f"{path}.title")
        description = _require_text(
            item["description"],
            f"{path}.description",
            allow_empty=True,
        )
        requirement_id = item["sourceRequirementId"]
        if requirement_id is not None:
            _require_text(requirement_id, f"{path}.sourceRequirementId", max_length=120)
        evidence = item["evidence"]
        if evidence is not None:
            _require_text(evidence, f"{path}.evidence", allow_empty=True)
        if not isinstance(item["status"], str) or item["status"] not in {
            "pending",
            "completed",
        }:
            raise DocumentExportSchemaError(f"{path}.status is invalid.")
        if not isinstance(item["source"], str) or item["source"] not in {
            "generated",
            "user",
        }:
            raise DocumentExportSchemaError(f"{path}.source is invalid.")
        validated.append(
            {
                "id": item_id,
                "title": title,
                "description": description,
                "sourceRequirementId": requirement_id,
                "evidence": evidence,
                "status": cast(Literal["pending", "completed"], item["status"]),
                "source": cast(Literal["generated", "user"], item["source"]),
            }
        )
    return validated


def _validate_questions(value: Any) -> Optional[List[ExportQuestion]]:
    if value is None:
        return None
    if not isinstance(value, list) or len(value) > _ITEM_LIMIT:
        raise DocumentExportSchemaError("questions is invalid.")

    expected_fields = {
        "id",
        "question",
        "priority",
        "reason",
        "relatedRequirementId",
        "relatedField",
        "sourceType",
        "evidence",
        "resolved",
        "note",
    }
    validated: List[ExportQuestion] = []
    seen_ids = set()
    for index, raw_item in enumerate(value):
        path = f"questions[{index}]"
        item = _require_exact_fields(raw_item, expected_fields, path)
        item_id = _require_text(item["id"], f"{path}.id", max_length=120)
        if item_id in seen_ids:
            raise DocumentExportSchemaError("question IDs must be unique.")
        seen_ids.add(item_id)
        question = _require_text(item["question"], f"{path}.question")
        reason = _require_text(item["reason"], f"{path}.reason")
        priority = item["priority"]
        source_type = item["sourceType"]
        if not isinstance(priority, str) or priority not in _QUESTION_PRIORITIES:
            raise DocumentExportSchemaError(f"{path}.priority is invalid.")
        if not isinstance(source_type, str) or source_type not in _QUESTION_SOURCE_TYPES:
            raise DocumentExportSchemaError(f"{path}.sourceType is invalid.")
        requirement_id = item["relatedRequirementId"]
        related_field = item["relatedField"]
        if requirement_id is not None:
            _require_text(requirement_id, f"{path}.relatedRequirementId", max_length=120)
        if related_field is not None:
            _require_text(related_field, f"{path}.relatedField")
        evidence = item["evidence"]
        if evidence is not None:
            if not isinstance(evidence, list) or len(evidence) > _ITEM_LIMIT:
                raise DocumentExportSchemaError(f"{path}.evidence is invalid.")
            for quote_index, quote in enumerate(evidence):
                _require_text(quote, f"{path}.evidence[{quote_index}]")
        if type(item["resolved"]) is not bool:
            raise DocumentExportSchemaError(f"{path}.resolved is invalid.")
        note = _require_text(item["note"], f"{path}.note", allow_empty=True)
        validated.append(
            {
                "id": item_id,
                "question": question,
                "priority": cast(Literal["high", "medium", "low"], priority),
                "reason": reason,
                "relatedRequirementId": requirement_id,
                "relatedField": related_field,
                "sourceType": cast(QuestionSourceType, source_type),
                "evidence": evidence,
                "resolved": item["resolved"],
                "note": note,
            }
        )
    return validated


def validate_document_export_payload(value: Any) -> DocumentExportRequest:
    """Validate all client-supplied export fields without interpreting HTML."""
    required_fields = {
        "projectDescription",
        "analysis",
        "brief",
        "deliverables",
        "questions",
    }
    optional_fields = {"resolutions"}
    if (
        not isinstance(value, dict)
        or not required_fields.issubset(value)
        or set(value) - (required_fields | optional_fields)
    ):
        raise DocumentExportSchemaError("request has missing or unexpected fields.")
    payload = value
    description = _require_text(payload["projectDescription"], "projectDescription")
    if len(description.strip()) < 20:
        raise DocumentExportSchemaError(
            "projectDescription must contain at least 20 characters."
        )
    analysis = payload["analysis"]
    if not isinstance(analysis, dict):
        raise DocumentExportSchemaError("analysis must be an object.")
    resolutions = payload.get("resolutions")
    if resolutions is not None and not isinstance(resolutions, dict):
        raise DocumentExportSchemaError("resolutions must be an object.")

    validated: DocumentExportRequest = {
        "projectDescription": description,
        "analysis": analysis,
        "brief": _validate_brief(payload["brief"]),
        "deliverables": _validate_deliverables(payload["deliverables"]),
        "questions": _validate_questions(payload["questions"]),
    }
    if "resolutions" in payload:
        validated["resolutions"] = resolutions
    return validated
