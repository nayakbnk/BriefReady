"""Typed project brief response and runtime validation."""

from typing import Any, List, Literal, Optional, Set, TypedDict, cast

BriefItemStatus = Literal["confirmed", "unclear", "potential", "missing"]


class BriefItem(TypedDict):
    id: str
    sourceId: Optional[str]
    text: str
    status: BriefItemStatus
    evidence: Optional[str]
    note: Optional[str]


class ProjectBrief(TypedDict):
    title: str
    overview: str
    objectives: List[BriefItem]
    confirmedRequirements: List[BriefItem]
    functionalRequirements: List[BriefItem]
    potentialDeliverables: List[BriefItem]
    constraints: List[BriefItem]
    deadlines: List[BriefItem]
    milestones: List[BriefItem]
    responsibilities: List[BriefItem]
    acceptanceCriteria: List[BriefItem]
    unclearRequirements: List[BriefItem]
    missingInformation: List[BriefItem]


class BriefSchemaError(ValueError):
    """Raised when a generated or supplied project brief has an invalid shape."""


_BRIEF_FIELDS: Set[str] = {
    "title",
    "overview",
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
}
_ITEM_FIELDS = {"id", "sourceId", "text", "status", "evidence", "note"}
_ITEM_STATUSES = {"confirmed", "unclear", "potential", "missing"}


def _require_text(value: Any, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise BriefSchemaError(f"{path} must be a non-empty string.")
    return value


def validate_project_brief(value: Any) -> ProjectBrief:
    """Validate all sections and evidence fields before returning the brief."""
    if not isinstance(value, dict) or set(value) != _BRIEF_FIELDS:
        raise BriefSchemaError("Project brief has missing or unexpected fields.")

    _require_text(value["title"], "title")
    _require_text(value["overview"], "overview")

    validated = dict(value)
    for field in _BRIEF_FIELDS - {"title", "overview"}:
        entries = value[field]
        if not isinstance(entries, list):
            raise BriefSchemaError(f"{field} must be an array.")

        validated_entries = []
        for index, entry in enumerate(entries):
            path = f"{field}[{index}]"
            if not isinstance(entry, dict) or set(entry) != _ITEM_FIELDS:
                raise BriefSchemaError(f"{path} has an invalid structure.")

            _require_text(entry["id"], f"{path}.id")
            _require_text(entry["text"], f"{path}.text")
            if not isinstance(entry["status"], str) or entry["status"] not in _ITEM_STATUSES:
                raise BriefSchemaError(f"{path}.status is not supported.")
            if entry["sourceId"] is not None:
                _require_text(entry["sourceId"], f"{path}.sourceId")
            if entry["evidence"] is not None:
                _require_text(entry["evidence"], f"{path}.evidence")
            if entry["note"] is not None:
                _require_text(entry["note"], f"{path}.note")
            validated_entries.append(dict(entry))
        validated[field] = validated_entries

    return cast(ProjectBrief, validated)
