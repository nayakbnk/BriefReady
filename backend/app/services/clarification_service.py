"""Generate source-grounded questions from verified uncertainty."""

import re
from typing import Any, Dict, List, Mapping, Optional, Sequence

from app.schemas.analysis_response import AnalysisResponse, AnalysisSchemaError
from app.schemas.clarification_questions import (
    ClientClarificationQuestion,
    validate_clarification_questions,
)
from app.services.requirement_resolution_service import build_synchronized_baseline
from app.services.verified_analysis import VerifiedAnalysisInputError
from app.validators.evidence_verifier import verify_analysis_response

_HIGH_PRIORITY_TERMS = (
    "audience",
    "budget",
    "deadline",
    "feasibility",
    "platform",
    "scope",
    "timeline",
    "purpose",
    "core functionality",
)
_LOW_PRIORITY_TERMS = (
    "color",
    "colour",
    "font",
    "modern",
    "professional",
    "style",
    "visual preference",
)


def _normalize_question(value: str) -> str:
    return re.sub(r"\W+", " ", value.casefold()).strip()


def _priority_for_text(value: str) -> str:
    normalized = value.casefold()
    if any(term in normalized for term in _HIGH_PRIORITY_TERMS):
        return "high"
    if any(term in normalized for term in _LOW_PRIORITY_TERMS):
        return "low"
    return "medium"


def _missing_question(field: str) -> str:
    normalized = re.sub(r"\s+", " ", field).strip().casefold()
    if normalized in {"target audience", "audience", "intended users", "users"}:
        return "Who is the intended target audience?"
    if normalized == "budget":
        return "What budget has been allocated for this project?"
    if normalized in {"deadline", "due date", "delivery date", "timeline"}:
        return "What date or timeframe should the project meet?"
    if normalized == "platform":
        return "Which platform should the project support?"
    if normalized in {"page count", "number of pages"}:
        return "How many pages or screens are required?"
    if normalized in {"project purpose", "purpose", "primary goal", "objectives"}:
        return "What primary outcome should the project achieve?"
    return f"What should the project specify for {field.strip()}?"


def _unclear_question(requirement: str) -> str:
    normalized = requirement.casefold()
    if any(term in normalized for term in ("modern", "professional", "beautiful", "clean")):
        return f"What specific visual criteria should “{requirement}” meet?"
    if any(term in normalized for term in ("quick", "fast", "soon", "asap", "urgent")):
        return f"What measurable timeframe should “{requirement}” meet?"
    if any(term in normalized for term in ("easy", "user-friendly", "user friendly", "intuitive")):
        return f"Which user tasks should “{requirement}” make easier to complete?"
    if "secure" in normalized:
        return (
            f"What specific authentication, access control, encryption, or compliance "
            f"requirements should “{requirement}” satisfy?"
        )
    if any(term in normalized for term in ("scalable", "robust", "efficient", "seamless")):
        return (
            f"What expected user volume, data scale, or reliability benchmarks should "
            f"“{requirement}” support?"
        )
    if "responsive" in normalized:
        return f"Which device types or screen breakpoints should “{requirement}” support?"
    if "simple" in normalized:
        return f"Which workflows or steps should “{requirement}” keep minimal or streamline?"
    if "flexible" in normalized:
        return f"Which specific options or limits should remain adjustable for “{requirement}”?"
    return f"What specific, measurable criteria should “{requirement}” meet?"


def _question(
    *,
    question_id: str,
    text: str,
    priority: str,
    reason: str,
    related_requirement_id: Optional[str],
    related_field: Optional[str],
    source_type: str,
    evidence: Optional[Sequence[str]],
) -> Dict[str, Any]:
    return {
        "id": question_id,
        "question": text,
        "priority": priority,
        "reason": reason,
        "relatedRequirementId": related_requirement_id,
        "relatedField": related_field,
        "sourceType": source_type,
        "evidence": list(evidence) if evidence else None,
    }


def _append_unclear_supplementary_questions(
    candidates: List[Dict[str, Any]],
    items: Sequence[Mapping[str, Any]],
    *,
    claim_field: str,
    question_template: str,
    related_field: str,
) -> None:
    for item in sorted(items, key=lambda entry: entry["id"]):
        if item["status"] != "unclear":
            continue
        evidence = item["verification"]["matchedEvidence"]
        if not evidence:
            continue
        claim = item[claim_field]
        candidates.append(
            _question(
                question_id="",
                text=question_template.format(claim=claim),
                priority=_priority_for_text(f"{related_field} {claim}"),
                reason=(
                    f"The request mentions this {related_field.casefold()}, "
                    "but its details remain unclear."
                ),
                related_requirement_id=None,
                related_field=related_field,
                source_type="unclear_requirement",
                evidence=[evidence],
            )
        )


def _analysis_questions(analysis: AnalysisResponse) -> List[ClientClarificationQuestion]:
    candidates: List[Dict[str, Any]] = []

    for item in sorted(analysis["missingInformation"], key=lambda entry: entry["id"]):
        if item.get("resolvedByUser"):
            continue
        field = re.sub(r"\s+", " ", item["field"]).strip()
        if not field or len(field) > 120:
            continue
        candidates.append(
            _question(
                question_id="",
                text=_missing_question(field),
                priority=_priority_for_text(field),
                reason=f"The original request does not provide a value for {field}.",
                related_requirement_id=None,
                related_field=field,
                source_type="missing_information",
                evidence=None,
            )
        )

    for item in sorted(analysis["unclearRequirements"], key=lambda entry: entry["id"]):
        evidence = item["verification"]["matchedEvidence"]
        if not evidence:
            continue
        candidates.append(
            _question(
                question_id="",
                text=_unclear_question(item["requirement"]),
                priority=_priority_for_text(item["requirement"]),
                reason=(
                    "The request includes this wording, but its intended meaning or "
                    "measurable criteria remain unclear."
                ),
                related_requirement_id=item["id"],
                related_field=None,
                source_type="unclear_requirement",
                evidence=[evidence],
            )
        )

    _append_unclear_supplementary_questions(
        candidates,
        analysis["constraints"],
        claim_field="constraint",
        question_template="What specific measurable limit should “{claim}” follow?",
        related_field="Constraint",
    )
    _append_unclear_supplementary_questions(
        candidates,
        analysis["deadlines"],
        claim_field="deadline",
        question_template="What specific date or timeframe should “{claim}” meet?",
        related_field="Deadline",
    )
    _append_unclear_supplementary_questions(
        candidates,
        analysis["responsibilities"],
        claim_field="responsibility",
        question_template="Who will be responsible for “{claim}”?",
        related_field="Responsibility",
    )
    _append_unclear_supplementary_questions(
        candidates,
        analysis["potentialDeliverables"],
        claim_field="deliverable",
        question_template=(
            "Should “{claim}” be included in the agreed project deliverables?"
        ),
        related_field="Potential deliverable",
    )

    for item in sorted(analysis["contradictions"], key=lambda entry: entry["id"]):
        quotes = item["evidence"]
        if len(quotes) < 2:
            continue
        quoted_statements = " or ".join(f"“{quote}”" for quote in quotes)
        candidates.append(
            _question(
                question_id="",
                text=f"Which of these conflicting statements should govern: {quoted_statements}?",
                priority="high",
                reason=item["reason"],
                related_requirement_id=None,
                related_field=None,
                source_type="contradiction",
                evidence=quotes,
            )
        )

    for item in sorted(
        analysis["unverifiedRequirements"],
        key=lambda entry: (entry["sourceType"], entry["id"]),
    ):
        if item["sourceType"] == "missingInformation":
            continue
        verification = item["verification"]
        evidence = verification["matchedEvidence"]
        if not verification["quoteFound"] or not evidence:
            continue
        candidates.append(
            _question(
                question_id="",
                text=(
                    f"The source states “{evidence}.” Is the additional specification "
                    f"“{item['requirement']}” intended?"
                ),
                priority=_priority_for_text(f"{item['requirement']} {evidence}"),
                reason=(
                    "The source quotation exists, but it does not support the AI-generated "
                    "interpretation."
                ),
                related_requirement_id=(
                    item["id"] if item["sourceType"] == "requirement" else None
                ),
                related_field=None,
                source_type="unsupported_specification",
                evidence=[evidence],
            )
        )

    questions: List[Dict[str, Any]] = []
    seen = set()
    for candidate in candidates:
        key = _normalize_question(candidate["question"])
        if not key or key in seen:
            continue
        seen.add(key)
        candidate["id"] = f"Q-{len(questions) + 1:03d}"
        questions.append(candidate)

    return validate_clarification_questions(questions)


def _reverify_unverified_findings(
    project_description: str,
    supplied_analysis: Any,
) -> AnalysisResponse:
    if not isinstance(supplied_analysis, dict):
        raise VerifiedAnalysisInputError("analysis must be an object.")
    supplied_items = supplied_analysis.get("unverifiedRequirements")
    if not isinstance(supplied_items, list):
        raise VerifiedAnalysisInputError(
            "analysis.unverifiedRequirements must be an array."
        )

    source_prefix_patterns = {
        "requirement": r"(?:REQ|UNC)",
        "constraint": "CST",
        "deadline": "DDL",
        "responsibility": "RES",
        "deliverable": "DEL",
        "missingInformation": "MIS",
        "contradiction": "CON",
    }
    categories = {
        "functional",
        "non-functional",
        "content",
        "design",
        "integration",
        "security",
        "performance",
        "other",
    }
    expected_fields = {
        "id",
        "sourceType",
        "requirement",
        "evidence",
        "evidenceQuotes",
        "category",
        "reason",
        "status",
        "verification",
    }
    verification_fields = {
        "quoteFound",
        "matchType",
        "interpretationSupported",
        "matchedEvidence",
        "status",
        "reason",
    }
    raw_analysis: Dict[str, Any] = {
        "projectOverview": "Source-backed unverified findings.",
        "confirmedRequirements": [],
        "unclearRequirements": [],
        "missingInformation": [],
        "contradictions": [],
        "constraints": [],
        "deadlines": [],
        "responsibilities": [],
        "potentialDeliverables": [],
        "clarificationQuestions": [],
    }
    seen_ids = set()

    for index, item in enumerate(supplied_items):
        path = f"analysis.unverifiedRequirements[{index}]"
        if not isinstance(item, dict) or set(item) != expected_fields:
            raise VerifiedAnalysisInputError(f"{path} has an invalid structure.")
        source_type = item["sourceType"]
        prefix_pattern = (
            source_prefix_patterns.get(source_type)
            if isinstance(source_type, str)
            else None
        )
        if (
            prefix_pattern is None
            or not isinstance(item["id"], str)
            or not re.fullmatch(rf"{prefix_pattern}-\d{{3,}}", item["id"])
            or item["id"] in seen_ids
        ):
            raise VerifiedAnalysisInputError(f"{path}.id or sourceType is invalid.")
        seen_ids.add(item["id"])
        if (
            not isinstance(item["requirement"], str)
            or not item["requirement"].strip()
            or not isinstance(item["reason"], str)
            or not item["reason"].strip()
            or item["status"] != "unverified"
        ):
            raise VerifiedAnalysisInputError(f"{path} contains invalid text or status.")
        if item["evidence"] is not None and not isinstance(item["evidence"], str):
            raise VerifiedAnalysisInputError(f"{path}.evidence is invalid.")
        evidence_quotes = item["evidenceQuotes"]
        if evidence_quotes is not None and (
            not isinstance(evidence_quotes, list)
            or any(not isinstance(quote, str) or not quote.strip() for quote in evidence_quotes)
        ):
            raise VerifiedAnalysisInputError(f"{path}.evidenceQuotes is invalid.")
        if item["category"] is not None and (
            not isinstance(item["category"], str)
            or item["category"] not in categories
        ):
            raise VerifiedAnalysisInputError(f"{path}.category is invalid.")
        verification = item["verification"]
        if not isinstance(verification, dict) or set(verification) != verification_fields:
            raise VerifiedAnalysisInputError(f"{path}.verification is invalid.")
        if (
            not isinstance(verification["quoteFound"], bool)
            or not isinstance(verification["interpretationSupported"], bool)
            or not isinstance(verification["matchType"], str)
            or verification["matchType"] not in {"exact", "normalized", "none"}
            or verification["status"] != "unverified"
            or not isinstance(verification["reason"], str)
            or (
                verification["matchedEvidence"] is not None
                and not isinstance(verification["matchedEvidence"], str)
            )
        ):
            raise VerifiedAnalysisInputError(f"{path}.verification is invalid.")

        candidate = {"id": item["id"]}
        if source_type == "requirement":
            if item["id"].startswith("UNC-"):
                candidate.update(
                    {
                        "requirement": item["requirement"],
                        "evidence": item["evidence"],
                        "reason": item["reason"],
                    }
                )
                raw_analysis["unclearRequirements"].append(candidate)
            else:
                candidate.update(
                    {
                        "requirement": item["requirement"],
                        "evidence": item["evidence"],
                        "category": item["category"],
                    }
                )
                raw_analysis["confirmedRequirements"].append(candidate)
        elif source_type == "constraint" and item["evidence"]:
            candidate.update(
                {"constraint": item["requirement"], "evidence": item["evidence"]}
            )
            raw_analysis["constraints"].append(candidate)
        elif source_type == "deadline" and item["evidence"]:
            candidate.update(
                {"deadline": item["requirement"], "evidence": item["evidence"]}
            )
            raw_analysis["deadlines"].append(candidate)
        elif source_type == "responsibility" and item["evidence"]:
            candidate.update(
                {
                    "responsibility": item["requirement"],
                    "evidence": item["evidence"],
                }
            )
            raw_analysis["responsibilities"].append(candidate)
        elif source_type == "deliverable" and item["evidence"]:
            candidate.update(
                {"deliverable": item["requirement"], "evidence": item["evidence"]}
            )
            raw_analysis["potentialDeliverables"].append(candidate)
        elif source_type == "missingInformation":
            candidate.update(
                {"field": item["requirement"], "reason": item["reason"]}
            )
            raw_analysis["missingInformation"].append(candidate)
        elif source_type == "contradiction" and evidence_quotes and len(evidence_quotes) >= 2:
            candidate.update(
                {
                    "description": item["requirement"],
                    "evidence": evidence_quotes,
                    "reason": item["reason"],
                }
            )
            raw_analysis["contradictions"].append(candidate)

    try:
        return verify_analysis_response(project_description, raw_analysis)
    except (AnalysisSchemaError, IndexError, KeyError, TypeError, ValueError) as error:
        raise VerifiedAnalysisInputError(
            "The supplied unverified findings could not be checked against the original request."
        ) from error


def generate_clarification_questions(
    project_description: str,
    supplied_analysis: Any,
    resolutions: Any = None,
) -> List[ClientClarificationQuestion]:
    """Return questions based only on independently re-verified uncertainty."""
    verified = build_synchronized_baseline(
        project_description,
        supplied_analysis,
        resolutions,
    )
    unverified_candidates = _reverify_unverified_findings(
        project_description,
        supplied_analysis,
    )
    question_analysis = dict(verified)
    for field in (
        "unclearRequirements",
        "missingInformation",
        "contradictions",
        "unverifiedRequirements",
        "constraints",
        "deadlines",
        "responsibilities",
        "potentialDeliverables",
    ):
        existing_ids = {item["id"] for item in question_analysis[field]}
        question_analysis[field] = [
            *question_analysis[field],
            *(
                item
                for item in unverified_candidates[field]
                if item["id"] not in existing_ids
            ),
        ]
    return _analysis_questions(question_analysis)
