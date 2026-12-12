"""Create a deterministic editable brief from Phase 5 verified analysis."""

from typing import Any, List, Literal, Mapping, Optional

from app.schemas.project_brief import (
    BriefItem,
    BriefItemStatus,
    BriefSchemaError,
    ProjectBrief,
    validate_project_brief,
)
from app.services.requirement_resolution_service import (
    ResolutionInputError,
    build_synchronized_baseline,
)
from app.services.verified_analysis import VerifiedAnalysisInputError

_TO_BE_CONFIRMED = "To be confirmed"


def _item(
    *,
    item_id: str,
    source_id: Optional[str],
    text: str,
    status: BriefItemStatus,
    evidence: Optional[str] = None,
    note: Optional[str] = None,
) -> BriefItem:
    return {
        "id": item_id,
        "sourceId": source_id,
        "text": text,
        "status": status,  # validated against the BriefItem status enum below
        "evidence": evidence,
        "note": note,
    }


def _placeholder(identifier: str, note: str) -> BriefItem:
    return _item(
        item_id=identifier,
        source_id=None,
        text=_TO_BE_CONFIRMED,
        status="missing",
        note=note,
    )


def _map_items(
    entries: List[Mapping[str, Any]],
    *,
    text_field: str,
    status: Literal["confirmed", "unclear", "potential", "missing", "source"],
    note_field: Optional[str] = None,
) -> List[BriefItem]:
    mapped = []
    for entry in entries:
        verification = entry.get("verification")
        note = (
            entry.get(note_field)
            if note_field
            else verification.get("reason")
            if isinstance(verification, dict)
            else None
        )
        mapped.append(
            _item(
                item_id=f"brief-{entry['id']}",
                source_id=entry["id"],
                text=entry[text_field],
                status=status if status != "source" else entry["status"],
                evidence=(
                    verification.get("matchedEvidence")
                    if isinstance(verification, dict)
                    else None
                ),
                note=note,
            )
        )
    return mapped


def generate_project_brief(
    project_description: str,
    supplied_analysis: Any,
    resolutions: Any = None,
) -> ProjectBrief:
    """Reverify caller-supplied analysis, then project only supported findings."""
    try:
        verified = build_synchronized_baseline(
            project_description,
            supplied_analysis,
            resolutions,
        )
    except (VerifiedAnalysisInputError, ResolutionInputError) as error:
        raise BriefSchemaError(
            "The supplied analysis could not be verified against the original request."
        ) from error

    confirmed = verified["confirmedRequirements"]
    overview = (
        f"Verified request scope: {'; '.join(item['requirement'] for item in confirmed)}"
        if confirmed
        else _TO_BE_CONFIRMED
    )
    objectives = [
        _placeholder("brief-objective-tbc", "No verified objective was provided.")
    ]
    milestones = [
        _placeholder("brief-milestone-tbc", "No verified project milestones were provided.")
    ]
    acceptance_criteria = [
        _placeholder(
            "brief-acceptance-tbc",
            "Acceptance criteria were not present in the verified analysis.",
        )
    ]

    brief = {
        "title": _TO_BE_CONFIRMED,
        "overview": overview,
        "objectives": objectives,
        "confirmedRequirements": _map_items(
            confirmed,
            text_field="requirement",
            status="confirmed",
        ),
        "functionalRequirements": _map_items(
            [
                item
                for item in confirmed
                if item["category"] == "functional"
            ],
            text_field="requirement",
            status="confirmed",
        ),
        "potentialDeliverables": _map_items(
            verified["potentialDeliverables"],
            text_field="deliverable",
            status="potential",
            note_field=None,
        ),
        "constraints": _map_items(
            verified["constraints"],
            text_field="constraint",
            status="source",
        ),
        "deadlines": _map_items(
            verified["deadlines"],
            text_field="deadline",
            status="source",
        ),
        "milestones": milestones,
        "responsibilities": _map_items(
            verified["responsibilities"],
            text_field="responsibility",
            status="source",
        ),
        "acceptanceCriteria": acceptance_criteria,
        "unclearRequirements": _map_items(
            verified["unclearRequirements"],
            text_field="requirement",
            status="unclear",
            note_field="reason",
        ),
        "missingInformation": [
            _item(
                item_id=f"brief-{item['id']}",
                source_id=item["id"],
                text=item["field"],
                status="missing",
                note=(
                    f"Resolved by user decision: {item['decisionAnswer']}"
                    if item.get("resolvedByUser") and item.get("decisionAnswer")
                    else f"{_TO_BE_CONFIRMED}. {item['reason']}"
                ),
            )
            for item in verified["missingInformation"]
        ],
    }

    return validate_project_brief(brief)
