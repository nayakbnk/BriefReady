"""Rebuild and independently verify analysis supplied by API clients."""

from typing import Any, Dict, List, Mapping, Optional, Set

from app.schemas.analysis_response import (
    AnalysisResponse,
    AnalysisSchemaError,
)
from app.validators.evidence_verifier import verify_analysis_response

_ANALYSIS_FIELDS = {
    "projectOverview",
    "confirmedRequirements",
    "unclearRequirements",
    "missingInformation",
    "unverifiedRequirements",
    "contradictions",
    "constraints",
    "deadlines",
    "responsibilities",
    "potentialDeliverables",
    "clarificationQuestions",
}
_OPTIONAL_ANALYSIS_FIELDS = {"requirementRelationships"}
_ARRAY_FIELDS = _ANALYSIS_FIELDS - {"projectOverview"}


class VerifiedAnalysisInputError(ValueError):
    """Raised when supplied analysis cannot be safely re-verified."""


def _require_mapping(value: Any, path: str) -> Mapping[str, Any]:
    if not isinstance(value, dict):
        raise VerifiedAnalysisInputError(f"{path} must be an object.")
    return value


def _require_array(value: Any, path: str) -> List[Any]:
    if not isinstance(value, list):
        raise VerifiedAnalysisInputError(f"{path} must be an array.")
    return value


def _require_status(item: Mapping[str, Any], expected: Set[str], path: str) -> None:
    status = item.get("status")
    if not isinstance(status, str) or status not in expected:
        raise VerifiedAnalysisInputError(f"{path}.status is invalid.")


def _candidate(
    item: Mapping[str, Any],
    path: str,
    required_fields: Set[str],
    statuses: Optional[Set[str]],
) -> Dict[str, Any]:
    if not required_fields.issubset(item):
        raise VerifiedAnalysisInputError(f"{path} is missing required fields.")
    if statuses is not None:
        _require_status(item, statuses, path)
    return {key: item[key] for key in required_fields if key != "status"}


def _rebuild_llm_analysis(value: Any) -> Dict[str, Any]:
    supplied = _require_mapping(value, "analysis")
    supplied_keys = set(supplied)
    if not _ANALYSIS_FIELDS.issubset(supplied_keys) or not supplied_keys.issubset(
        _ANALYSIS_FIELDS | _OPTIONAL_ANALYSIS_FIELDS
    ):
        raise VerifiedAnalysisInputError("analysis has missing or unexpected fields.")
    if not isinstance(supplied["projectOverview"], str) or not supplied[
        "projectOverview"
    ].strip():
        raise VerifiedAnalysisInputError(
            "analysis.projectOverview must be a non-empty string."
        )
    for field in _ARRAY_FIELDS:
        _require_array(supplied[field], f"analysis.{field}")
    if "requirementRelationships" in supplied:
        _require_array(
            supplied["requirementRelationships"],
            "analysis.requirementRelationships",
        )

    def candidates(
        field: str,
        required_fields: Set[str],
        statuses: Optional[Set[str]],
    ) -> List[Dict[str, Any]]:
        return [
            _candidate(item, f"analysis.{field}[{index}]", required_fields, statuses)
            for index, raw_item in enumerate(supplied[field])
            for item in [
                _require_mapping(raw_item, f"analysis.{field}[{index}]")
            ]
        ]

    contradictions = []
    for index, raw_item in enumerate(supplied["contradictions"]):
        item = _require_mapping(raw_item, f"analysis.contradictions[{index}]")
        verification = _require_mapping(
            item.get("verification"),
            f"analysis.contradictions[{index}].verification",
        )
        contradictions.append(
            _candidate(
                {**item, "status": verification.get("status")},
                f"analysis.contradictions[{index}]",
                {"id", "description", "evidence", "reason", "status"},
                {"confirmed"},
            )
        )

    rebuilt: Dict[str, Any] = {
        "projectOverview": supplied["projectOverview"],
        "confirmedRequirements": candidates(
            "confirmedRequirements",
            {"id", "requirement", "evidence", "category", "status"},
            {"confirmed"},
        ),
        "unclearRequirements": candidates(
            "unclearRequirements",
            {"id", "requirement", "evidence", "reason", "status"},
            {"unclear"},
        ),
        "missingInformation": candidates(
            "missingInformation",
            {"id", "field", "reason", "status"},
            {"missing"},
        ),
        "contradictions": contradictions,
        "constraints": candidates(
            "constraints",
            {"id", "constraint", "evidence", "status"},
            {"confirmed", "unclear"},
        ),
        "deadlines": candidates(
            "deadlines",
            {"id", "deadline", "evidence", "status"},
            {"confirmed", "unclear"},
        ),
        "responsibilities": candidates(
            "responsibilities",
            {"id", "responsibility", "evidence", "status"},
            {"confirmed", "unclear"},
        ),
        "potentialDeliverables": candidates(
            "potentialDeliverables",
            {"id", "deliverable", "evidence", "status"},
            {"confirmed", "unclear"},
        ),
        "clarificationQuestions": supplied["clarificationQuestions"],
    }
    if "requirementRelationships" in supplied:
        relationships = []
        for index, raw_item in enumerate(supplied["requirementRelationships"]):
            item = _require_mapping(
                raw_item, f"analysis.requirementRelationships[{index}]"
            )
            rel = _candidate(
                item,
                f"analysis.requirementRelationships[{index}]",
                {"id", "sourceId", "targetId", "type", "description", "certainty"},
                None,
            )
            rel["evidence"] = item.get("evidence")
            relationships.append(rel)
        rebuilt["requirementRelationships"] = relationships
    return rebuilt


def reverify_analysis(
    project_description: str,
    supplied_analysis: Any,
) -> AnalysisResponse:
    """Ignore submitted verification metadata and verify claims against source text."""
    try:
        rebuilt = _rebuild_llm_analysis(supplied_analysis)
        return verify_analysis_response(project_description, rebuilt)
    except VerifiedAnalysisInputError:
        raise
    except (AnalysisSchemaError, IndexError, KeyError, TypeError, ValueError) as error:
        raise VerifiedAnalysisInputError(
            "The supplied analysis could not be verified against the original request."
        ) from error
