"""Generate checklist entries from independently re-verified confirmed requirements."""

from typing import Any, Dict, List

from app.schemas.deliverables import DeliverableItem, validate_deliverables
from app.services.requirement_resolution_service import build_synchronized_baseline


def _build_deliverables(analysis: Dict[str, Any]) -> List[DeliverableItem]:
    items: List[Dict[str, Any]] = []
    for requirement in analysis["confirmedRequirements"]:
        prefix, requirement_number = requirement["id"].split("-", 1)
        evidence = requirement["verification"]["matchedEvidence"]
        if not evidence:
            continue
        deliverable_id = (
            f"DEL-{requirement_number}"
            if prefix == "REQ"
            else f"DEL-{prefix}-{requirement_number}"
        )
        description = (
            f"Clarified by user: {requirement['clarificationAnswer']}"
            if requirement.get("clarifiedByUser") and requirement.get("clarificationAnswer")
            else ""
        )
        items.append(
            {
                "id": deliverable_id,
                "title": requirement["requirement"],
                "description": description,
                "sourceRequirementId": requirement["id"],
                "evidence": evidence,
                "status": "pending",
                "source": "generated",
            }
        )
    return validate_deliverables(items)


def generate_deliverables(
    project_description: str,
    supplied_analysis: Any,
    resolutions: Any = None,
) -> List[DeliverableItem]:
    """Return one traceable checklist item per requirement re-verified as confirmed."""
    verified = build_synchronized_baseline(
        project_description,
        supplied_analysis,
        resolutions,
    )
    return _build_deliverables(verified)
