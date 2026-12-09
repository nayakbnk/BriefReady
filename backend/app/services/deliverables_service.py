"""Generate checklist entries from independently re-verified confirmed requirements."""

from typing import Any, Dict, List

from app.schemas.analysis_response import AnalysisResponse
from app.schemas.deliverables import DeliverableItem, validate_deliverables
from app.services.verified_analysis import reverify_analysis


def _build_deliverables(analysis: AnalysisResponse) -> List[DeliverableItem]:
    items: List[Dict[str, Any]] = []
    for requirement in analysis["confirmedRequirements"]:
        requirement_number = requirement["id"].split("-", 1)[1]
        evidence = requirement["verification"]["matchedEvidence"]
        if not evidence:
            continue
        items.append(
            {
                "id": f"DEL-{requirement_number}",
                "title": requirement["requirement"],
                "description": "",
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
) -> List[DeliverableItem]:
    """Return one traceable checklist item per requirement re-verified as confirmed."""
    verified = reverify_analysis(project_description, supplied_analysis)
    return _build_deliverables(verified)
