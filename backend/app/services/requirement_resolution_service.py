"""Deterministic evaluation and synchronization of user requirement resolutions."""

import copy
import re
from typing import Any, Dict, List, Mapping, Optional, Tuple

from app.schemas.analysis_response import AnalysisResponse
from app.services.verified_analysis import (
    VerifiedAnalysisInputError,
    reverify_analysis,
)
from app.validators.contradiction_analyzer import extract_date_mentions
from app.validators.evidence_verifier import _meaningful_words, _vague_word

_VALID_CATEGORIES = {
    "functional",
    "non-functional",
    "content",
    "design",
    "integration",
    "security",
    "performance",
    "other",
}
_PLACEHOLDER_ANSWERS = {
    "tbd",
    "tbc",
    "unknown",
    "unsure",
    "not sure",
    "maybe",
    "later",
    "n/a",
    "na",
    "none",
    "yes",
    "no",
    "ok",
    "okay",
    "pending",
    "confirm",
    "confirmed",
}
_TIMELINE_TERMS = ("fast", "quick", "asap", "soon", "urgent", "deadline", "due date", "timeline")
_BUDGET_TERMS = ("budget", "cost", "price", "spend", "flexible")
_COUNT_TERMS = ("page count", "pages", "screens")
_CONCRETE_STANDARDS_PATTERN = re.compile(
    r"\b(?:wcag|oauth2?|oidc|sso|saml|tls|ssl|aes|rbac|mfa|2fa|gdpr|hipaa|pci|"
    r"iso|soc2|jwt|rest|graphql|csv|pdf|json|xml|sla|uptime|ms|mb|gb|px|fps)\b|"
    r"#[0-9a-fA-F]{3,8}\b|\d",
    re.IGNORECASE,
)
_CURRENCY_OR_AMOUNT_PATTERN = re.compile(
    r"(?:[$€£]\s*\d|\b\d+(?:,\d{3})*(?:\.\d+)?\s*(?:k|m|usd|eur|gbp|dollars?|euros?|pounds?)\b)",
    re.IGNORECASE,
)
_DURATION_OR_METRIC_PATTERN = re.compile(
    r"\b\d+(?:,\d{3})*(?:\.\d+)?\s*(?:ms|milliseconds?|s|secs?|seconds?|"
    r"mins?|minutes?|hours?|days?|weeks?|months?|years?|%)\b",
    re.IGNORECASE,
)
_COUNT_NUMBER_PATTERN = re.compile(
    r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b",
    re.IGNORECASE,
)


class ResolutionInputError(ValueError):
    """Raised when a resolution request or overlay is malformed."""

    def __init__(self, message: str, code: str = "INVALID_RESOLUTION") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


def assess_clarification_support(
    subject: str,
    answer: str,
) -> Tuple[bool, str]:
    """Check whether a client answer gives concrete, non-vague support."""
    cleaned = re.sub(r"\s+", " ", answer).strip()
    if len(cleaned) < 5:
        return (
            False,
            "Provide a concrete clarification answer (at least 5 characters) before resolving.",
        )

    normalized_answer = cleaned.casefold().strip(".!?")
    if normalized_answer in _PLACEHOLDER_ANSWERS:
        return (
            False,
            "A placeholder reply does not clarify the requirement. Provide specific criteria.",
        )

    normalized_subject = subject.casefold()
    vague_in_answer = _vague_word("", cleaned)
    has_concrete_standard_or_number = bool(_CONCRETE_STANDARDS_PATTERN.search(cleaned))

    if any(term in normalized_subject for term in _BUDGET_TERMS):
        if not _CURRENCY_OR_AMOUNT_PATTERN.search(cleaned) and not re.search(r"\b\d+\b", cleaned):
            return (
                False,
                "Specify a concrete budget amount or spending limit (for example, '$5,000' or 'up to 3,000 USD').",
            )

    if any(term in normalized_subject for term in _COUNT_TERMS):
        if not _COUNT_NUMBER_PATTERN.search(cleaned):
            return (
                False,
                "Specify an exact number of pages or screens (for example, '5 pages').",
            )

    if any(term in normalized_subject for term in _TIMELINE_TERMS):
        has_date = bool(extract_date_mentions(cleaned))
        has_duration_or_metric = bool(_DURATION_OR_METRIC_PATTERN.search(cleaned))
        if not has_date and not has_duration_or_metric:
            return (
                False,
                "Specify a concrete date, timeframe, or measurable response-time target (for example, 'June 15, 2027' or 'under 2 seconds').",
            )

    if vague_in_answer and not has_concrete_standard_or_number:
        return (
            False,
            f"The answer still relies on subjective wording ('{vague_in_answer}') without measurable criteria or standards.",
        )

    meaningful_tokens = _meaningful_words(cleaned)
    if len(meaningful_tokens) < 2 and not has_concrete_standard_or_number:
        return (
            False,
            "Provide enough concrete detail (at least two descriptive terms or measurable criteria) to support confirmation.",
        )

    return True, "Clarification answer provides specific, measurable support."


def _validate_resolutions_payload(resolutions: Any) -> Dict[str, Any]:
    if resolutions is None:
        return {"requirements": {}, "decisions": {}}
    if not isinstance(resolutions, dict):
        raise ResolutionInputError("resolutions must be an object.")
    unexpected = set(resolutions) - {"requirements", "decisions"}
    if unexpected:
        raise ResolutionInputError("resolutions contains unsupported fields.")

    requirements = resolutions.get("requirements", {})
    decisions = resolutions.get("decisions", {})
    if not isinstance(requirements, dict) or not isinstance(decisions, dict):
        raise ResolutionInputError("resolutions.requirements and resolutions.decisions must be objects.")

    validated_requirements: Dict[str, Dict[str, Any]] = {}
    for req_id, raw_entry in requirements.items():
        if not isinstance(req_id, str) or not re.fullmatch(r"(?:REQ|UNC)-\d{3,}", req_id):
            raise ResolutionInputError("resolutions.requirements contains an invalid ID.")
        if not isinstance(raw_entry, dict):
            raise ResolutionInputError(f"resolutions.requirements.{req_id} must be an object.")
        if set(raw_entry) - {"text", "category", "clarificationAnswer", "promote"}:
            raise ResolutionInputError(
                f"resolutions.requirements.{req_id} has unsupported fields."
            )

        entry: Dict[str, Any] = {}
        if "text" in raw_entry and raw_entry["text"] is not None:
            if not isinstance(raw_entry["text"], str) or not raw_entry["text"].strip():
                raise ResolutionInputError("Edited requirement text must be a non-empty string.")
            if len(raw_entry["text"]) > 2000:
                raise ResolutionInputError("Edited requirement text must not exceed 2,000 characters.")
            entry["text"] = raw_entry["text"].strip()

        if "category" in raw_entry and raw_entry["category"] is not None:
            if not isinstance(raw_entry["category"], str) or raw_entry["category"] not in _VALID_CATEGORIES:
                raise ResolutionInputError("Requirement category is not supported.")
            entry["category"] = raw_entry["category"]

        if "clarificationAnswer" in raw_entry and raw_entry["clarificationAnswer"] is not None:
            if not isinstance(raw_entry["clarificationAnswer"], str):
                raise ResolutionInputError("clarificationAnswer must be a string.")
            if len(raw_entry["clarificationAnswer"]) > 2000:
                raise ResolutionInputError("clarificationAnswer must not exceed 2,000 characters.")
            entry["clarificationAnswer"] = raw_entry["clarificationAnswer"].strip()

        if "promote" in raw_entry:
            if type(raw_entry["promote"]) is not bool:
                raise ResolutionInputError("promote must be a boolean.")
            entry["promote"] = raw_entry["promote"]

        validated_requirements[req_id] = entry

    validated_decisions: Dict[str, Dict[str, Any]] = {}
    for dec_id, raw_entry in decisions.items():
        if not isinstance(dec_id, str) or not re.fullmatch(r"MIS-\d{3,}", dec_id):
            raise ResolutionInputError("resolutions.decisions contains an invalid ID.")
        if not isinstance(raw_entry, dict):
            raise ResolutionInputError(f"resolutions.decisions.{dec_id} must be an object.")
        if set(raw_entry) - {"answer"}:
            raise ResolutionInputError(f"resolutions.decisions.{dec_id} has unsupported fields.")
        answer = raw_entry.get("answer")
        if answer is not None:
            if not isinstance(answer, str) or len(answer) > 2000:
                raise ResolutionInputError("Decision answer must be a valid string.")
            validated_decisions[dec_id] = {"answer": answer.strip()}

    return {
        "requirements": validated_requirements,
        "decisions": validated_decisions,
    }


def build_synchronized_baseline(
    project_description: str,
    supplied_analysis: Any,
    resolutions: Any = None,
) -> Dict[str, Any]:
    """Re-verify original analysis, then apply validated user edits and resolutions."""
    verified = copy.deepcopy(reverify_analysis(project_description, supplied_analysis))
    parsed = _validate_resolutions_payload(resolutions)
    req_updates = parsed["requirements"]
    dec_updates = parsed["decisions"]

    for item in verified["confirmedRequirements"]:
        item["userModified"] = False
        item["clarifiedByUser"] = False
        item["clarificationAnswer"] = None
        update = req_updates.get(item["id"])
        if not update:
            continue
        if "text" in update and update["text"] != item["requirement"]:
            item["requirement"] = update["text"]
            item["userModified"] = True
        if "category" in update and update["category"] != item["category"]:
            item["category"] = update["category"]
            item["userModified"] = True
        if item["userModified"]:
            item["verification"]["reason"] = (
                "User-edited requirement; original source quotation preserved."
            )

    remaining_unclear: List[Dict[str, Any]] = []
    for item in verified["unclearRequirements"]:
        item["userModified"] = False
        item["clarifiedByUser"] = False
        item["clarificationAnswer"] = None
        update = req_updates.get(item["id"])
        if not update:
            remaining_unclear.append(item)
            continue

        current_text = update.get("text", item["requirement"])
        if current_text != item["requirement"]:
            item["requirement"] = current_text
            item["userModified"] = True

        answer = update.get("clarificationAnswer", "")
        wants_promote = bool(update.get("promote", False))
        if wants_promote and answer:
            supported, support_reason = assess_clarification_support(
                current_text,
                answer,
            )
            if supported:
                category = update.get("category") or "other"
                source_quote = (
                    item["verification"]["matchedEvidence"] or item["evidence"]
                )
                verified["confirmedRequirements"].append(
                    {
                        "id": item["id"],
                        "requirement": current_text,
                        "evidence": source_quote,
                        "category": category,
                        "status": "confirmed",
                        "verification": {
                            **item["verification"],
                            "status": "confirmed",
                            "reason": (
                                f"Clarified by user decision: {answer} "
                                "(original source quotation preserved)."
                            ),
                        },
                        "userModified": True,
                        "clarifiedByUser": True,
                        "clarificationAnswer": answer,
                    }
                )
                continue
            item["reason"] = f"{item['reason']} Unresolved clarification: {support_reason}"
            item["clarificationAnswer"] = answer
            item["userModified"] = True
        elif answer:
            item["clarificationAnswer"] = answer
            item["userModified"] = True

        remaining_unclear.append(item)

    verified["unclearRequirements"] = remaining_unclear

    resolved_decisions: Dict[str, str] = {}
    for item in verified["missingInformation"]:
        item["resolvedByUser"] = False
        item["decisionAnswer"] = None
        update = dec_updates.get(item["id"])
        if not update or not update.get("answer"):
            continue
        supported, _reason = assess_clarification_support(item["field"], update["answer"])
        if supported:
            item["resolvedByUser"] = True
            item["decisionAnswer"] = update["answer"]
            resolved_decisions[item["id"]] = update["answer"]

    verified["resolvedDecisionIds"] = set(resolved_decisions)
    return verified


def resolve_requirement_or_decision(
    project_description: str,
    supplied_analysis: Any,
    *,
    target_id: str,
    answer: str = "",
    edited_text: Optional[str] = None,
    category: Optional[str] = None,
) -> Dict[str, Any]:
    """Evaluate a requirement edit/promotion or missing decision resolution."""
    try:
        verified: AnalysisResponse = reverify_analysis(
            project_description,
            supplied_analysis,
        )
    except VerifiedAnalysisInputError as error:
        raise ResolutionInputError(
            "The supplied analysis is invalid or could not be verified.",
            "INVALID_ANALYSIS",
        ) from error

    if category is not None and category not in _VALID_CATEGORIES:
        raise ResolutionInputError("The supplied requirement category is invalid.")

    cleaned_edit = edited_text.strip() if isinstance(edited_text, str) else None
    if edited_text is not None and (not cleaned_edit or len(cleaned_edit) > 2000):
        raise ResolutionInputError(
            "Edited requirement wording must be between 1 and 2,000 characters."
        )

    cleaned_answer = answer.strip() if isinstance(answer, str) else ""

    for item in verified["confirmedRequirements"]:
        if item["id"] != target_id:
            continue
        next_text = cleaned_edit or item["requirement"]
        next_category = category or item["category"]
        user_modified = (
            next_text != item["requirement"] or next_category != item["category"]
        )
        return {
            "id": item["id"],
            "targetType": "confirmed_requirement",
            "originalText": item["requirement"],
            "currentText": next_text,
            "originalClassification": "confirmed",
            "currentClassification": "confirmed",
            "verificationStatus": "source_verified",
            "promoted": False,
            "resolved": True,
            "userModified": user_modified,
            "originalCategory": item["category"],
            "currentCategory": next_category,
            "sourceQuote": item["verification"]["matchedEvidence"] or item["evidence"],
            "clarificationAnswer": None,
            "reason": (
                "Requirement updated while preserving the original source quotation."
                if user_modified
                else item["verification"]["reason"]
            ),
        }

    for item in verified["unclearRequirements"]:
        if item["id"] != target_id:
            continue
        next_text = cleaned_edit or item["requirement"]
        next_category = category or "other"
        source_quote = item["verification"]["matchedEvidence"] or item["evidence"]
        if not cleaned_answer:
            return {
                "id": item["id"],
                "targetType": "unclear_requirement",
                "originalText": item["requirement"],
                "currentText": next_text,
                "originalClassification": "unclear",
                "currentClassification": "unclear",
                "verificationStatus": "unresolved",
                "promoted": False,
                "resolved": False,
                "userModified": next_text != item["requirement"],
                "originalCategory": None,
                "currentCategory": next_category,
                "sourceQuote": source_quote,
                "clarificationAnswer": None,
                "reason": "Provide a client clarification answer to promote this requirement.",
            }

        supported, support_reason = assess_clarification_support(
            next_text,
            cleaned_answer,
        )
        return {
            "id": item["id"],
            "targetType": "unclear_requirement",
            "originalText": item["requirement"],
            "currentText": next_text,
            "originalClassification": "unclear",
            "currentClassification": "confirmed" if supported else "unclear",
            "verificationStatus": "clarified_by_user" if supported else "unresolved",
            "promoted": supported,
            "resolved": supported,
            "userModified": True,
            "originalCategory": None,
            "currentCategory": next_category,
            "sourceQuote": source_quote,
            "clarificationAnswer": cleaned_answer,
            "reason": (
                "Clarification answer provides sufficient support to promote this requirement; original source quotation preserved."
                if supported
                else support_reason
            ),
        }

    for item in verified["missingInformation"]:
        if item["id"] != target_id:
            continue
        supported, support_reason = assess_clarification_support(
            item["field"],
            cleaned_answer,
        )
        return {
            "id": item["id"],
            "targetType": "missing_information",
            "originalText": item["field"],
            "currentText": item["field"],
            "originalClassification": "missing",
            "currentClassification": "resolved" if supported else "missing",
            "verificationStatus": "clarified_by_user" if supported else "unresolved",
            "promoted": False,
            "resolved": supported,
            "userModified": bool(cleaned_answer),
            "originalCategory": None,
            "currentCategory": None,
            "sourceQuote": None,
            "clarificationAnswer": cleaned_answer or None,
            "reason": (
                "Missing decision recorded by user; dependent uncertain relationships remain flagged for review."
                if supported
                else support_reason
            ),
        }

    raise ResolutionInputError(
        "The specified requirement or missing-information ID was not found in the analysis.",
        "INVALID_TARGET_ID",
    )
