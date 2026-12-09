"""Verify LLM evidence and conservatively classify its findings."""

import re
from typing import Any, Dict, List, Mapping, Optional, Set, Tuple, cast

from app.schemas.analysis_response import (
    AnalysisResponse,
    EvidenceVerification,
    LLMAnalysisResponse,
    RequirementCategory,
    RequirementStatus,
    UnverifiedSourceType,
    UnverifiedRequirement,
    validate_analysis_response,
)
from app.validators.contradiction_analyzer import (
    analyze_contradictions,
    extract_date_mentions,
)
from app.validators.evidence_matcher import EvidenceMatch, MatchType, match_evidence

_WORD_PATTERN = re.compile(r"[^\W_]+(?:[+#]+)?", re.UNICODE)
_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by",
    "for", "from", "in", "into", "is", "it", "of", "on", "or", "our", "the",
    "their", "this", "to", "was", "were", "with",
}
_MODAL_WORDS = {
    "can", "could", "may", "might", "must", "need", "needed", "needs",
    "please", "require", "required", "requires", "shall", "should", "want",
    "wanted", "wants", "will", "would",
}
_REQUEST_CUES = {
    "add", "build", "create", "develop", "include", "make", "provide",
    "request", "requests", "support", "supports", "use", "uses", "want",
    "wants", "need", "needs", "require", "requires", "must", "should",
    "will", "please", "deliver", "deliverable", "have", "has", "contain",
    "contains", "offer", "offers",
}
_NEGATION_PATTERN = re.compile(
    r"\b(?:not|no|never|without|cannot|can't|can’t|don't|don’t|doesn't|doesn’t|"
    r"won't|won’t|mustn't|mustn’t|shouldn't|shouldn’t)\b",
    re.IGNORECASE,
)
_VAGUE_PATTERNS = (
    re.compile(r"\bmodern\b", re.IGNORECASE),
    re.compile(r"\bprofessional\b", re.IGNORECASE),
    re.compile(r"\bquick(?:ly)?\b|\bfast\b|\bsoon\b|\basap\b", re.IGNORECASE),
    re.compile(r"\beasy(?:\s+to\s+use)?\b|\beasily\b", re.IGNORECASE),
    re.compile(r"\buser[\s-]+friendly\b", re.IGNORECASE),
    re.compile(r"\bintuitive\b|\bsimple\b|\bbeautiful\b|\bclean\b", re.IGNORECASE),
    re.compile(r"\bseamless\b|\brobust\b|\bscalable\b|\befficient\b", re.IGNORECASE),
    re.compile(r"\bsecure\b|\bresponsive\b|\bhigh[\s-]+quality\b", re.IGNORECASE),
)
_FIELD_ALIASES = {
    "target audience": (
        "customers", "visitors", "clientele",
        "students", "children", "shoppers",
    ),
    "platform": (
        "website", "web app", "mobile app", "ios", "android", "desktop",
    ),
}
_AMBIGUOUS_FIELD_PATTERNS = {
    "target audience": re.compile(
        r"\b(?:audience|users?|people|everyone|general public)\b",
        re.IGNORECASE,
    ),
    "budget": re.compile(
        r"\b(?:budget|cost|price|spend)\b.{0,32}?"
        r"\b(?:flexible|reasonable|modest|affordable|limited|small|large)\b",
        re.IGNORECASE,
    ),
    "page count": re.compile(
        r"\b(?:many|several|few|multiple|some|various)\s+(?:pages?|screens?)\b",
        re.IGNORECASE,
    ),
    "deadline": re.compile(
        r"\b(?:deadline|due date|timeline|delivery)\b.{0,24}?"
        r"\b(?:soon|quickly|asap|shortly|urgent|fast)\b",
        re.IGNORECASE,
    ),
}


def _words(text: str) -> Set[str]:
    return {word.casefold() for word in _WORD_PATTERN.findall(text)}


def _meaningful_words(text: str) -> Set[str]:
    return _words(text) - _STOP_WORDS - _MODAL_WORDS


def _interpretation_is_supported(requirement: str, evidence: str) -> bool:
    requirement_words = _meaningful_words(requirement)
    evidence_words = _words(evidence)
    if not requirement_words or not requirement_words.issubset(evidence_words):
        return False

    if bool(_NEGATION_PATTERN.search(requirement)) != bool(_NEGATION_PATTERN.search(evidence)):
        return False

    if match_evidence(evidence, requirement).quote_found:
        return True

    return bool(_words(evidence) & _REQUEST_CUES)


def _vague_word(requirement: str, evidence: str) -> Optional[str]:
    for pattern in _VAGUE_PATTERNS:
        match = pattern.search(requirement) or pattern.search(evidence)
        if match:
            return match.group(0)
    return None


def _verification(
    match: EvidenceMatch,
    status: RequirementStatus,
    interpretation_supported: bool,
    reason: str,
) -> EvidenceVerification:
    return {
        "quoteFound": match.quote_found,
        "matchType": match.match_type,
        "interpretationSupported": interpretation_supported,
        "matchedEvidence": match.matched_evidence,
        "status": status,
        "reason": reason,
    }


def _unverified_item(
    *,
    item_id: str,
    source_type: UnverifiedSourceType,
    requirement: str,
    evidence: Optional[str],
    reason: str,
    match: EvidenceMatch,
    interpretation_supported: bool = False,
    category: Optional[RequirementCategory] = None,
    evidence_quotes: Optional[List[str]] = None,
) -> UnverifiedRequirement:
    return {
        "id": item_id,
        "sourceType": source_type,
        "requirement": requirement,
        "evidence": evidence,
        "evidenceQuotes": evidence_quotes,
        "category": category,
        "reason": reason,
        "status": "unverified",
        "verification": _verification(
            match,
            "unverified",
            interpretation_supported,
            reason,
        ),
    }


def _verify_requirement(
    original_text: str,
    item: Mapping[str, Any],
    *,
    source_section: str,
    unverified: List[UnverifiedRequirement],
) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    evidence_value = item.get("evidence")
    evidence = evidence_value if isinstance(evidence_value, str) else None
    requirement = item["requirement"]
    match = match_evidence(original_text, evidence)

    if not match.quote_found or match.matched_evidence is None:
        reason = "The AI-provided quotation is empty or was not found in the original request."
        unverified.append(
            _unverified_item(
                item_id=item["id"],
                source_type="requirement",
                requirement=requirement,
                evidence=evidence,
                category=item.get("category"),
                reason=reason,
                match=match,
            )
        )
        return None, None

    interpretation_supported = _interpretation_is_supported(
        requirement,
        match.matched_evidence,
    )
    if not interpretation_supported:
        reason = (
            "The quotation exists in the source, but its wording does not sufficiently "
            "support the claimed interpretation."
        )
        unverified.append(
            _unverified_item(
                item_id=item["id"],
                source_type="requirement",
                requirement=requirement,
                evidence=evidence,
                category=item.get("category"),
                reason=reason,
                match=match,
            )
        )
        return None, None

    vague_word = _vague_word(requirement, match.matched_evidence)
    if source_section == "unclear" or vague_word:
        reason = (
            item.get("reason")
            if source_section == "unclear"
            else f"The wording '{vague_word}' is subjective or lacks measurable criteria."
        )
        status: RequirementStatus = "unclear"
        verified_item = {
            "id": item["id"],
            "requirement": requirement,
            "evidence": evidence,
            "reason": reason,
            "status": status,
            "verification": _verification(
                match,
                status,
                True,
                reason,
            ),
        }
        return None, verified_item

    reason = "The source quotation is present and the requirement's key terms are supported."
    verified_item = {
        "id": item["id"],
        "requirement": requirement,
        "evidence": evidence,
        "category": item["category"],
        "status": "confirmed",
        "verification": _verification(match, "confirmed", True, reason),
    }
    return verified_item, None


def _field_reference(
    original_text: str,
    field: str,
) -> EvidenceMatch:
    normalized_field = re.sub(r"\s+", " ", field.casefold()).strip()

    if normalized_field == "budget":
        amount_pattern = re.compile(
            r"\b(?:budget|cost|price|spend)\b[^.!?]{0,32}?"
            r"(?:[$€£]\s*)?\d[\d,]*(?:\.\d+)?(?:\s*(?:USD|EUR|GBP))?\b",
            re.IGNORECASE,
        )
        amount = amount_pattern.search(original_text)
        if amount:
            return match_evidence(original_text, amount.group(0))

    if normalized_field == "page count":
        page_count_pattern = re.compile(
            r"\b(?:\d[\d,]*|one|two|three|four|five|six|seven|eight|nine|ten)"
            r"\s+(?:pages?|screens?)\b|"
            r"\b(?:pages?|screens?)\s+(?:count\s+)?(?::|=|is|of)?\s*\d[\d,]*\b",
            re.IGNORECASE,
        )
        page_count = page_count_pattern.search(original_text)
        if page_count:
            return match_evidence(original_text, page_count.group(0))

    if normalized_field in {"deadline", "delivery date", "due date", "timeline"}:
        schedule_terms = re.compile(
            r"\b(?:deadline|due|deliver|delivery|finish|complete|launch|release)\b",
            re.IGNORECASE,
        )
        for clause in re.split(r"[.!?;\n]+", original_text):
            if not schedule_terms.search(clause):
                continue
            date_mentions = extract_date_mentions(clause)
            if date_mentions:
                date = date_mentions[0]
                return match_evidence(
                    original_text,
                    clause[date.start:date.end],
                )
            relative_deadline = re.search(
                r"\b(?:in|within|by|after|before)\s+"
                r"(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+"
                r"(?:days?|weeks?|months?|years?)\b",
                clause,
                re.IGNORECASE,
            )
            if relative_deadline:
                return match_evidence(original_text, relative_deadline.group(0))

    if normalized_field not in {
        "budget",
        "page count",
        "target audience",
        "platform",
        "deadline",
        "delivery date",
        "due date",
        "timeline",
    }:
        direct_match = match_evidence(original_text, field)
        if direct_match.quote_found:
            return direct_match

    aliases = _FIELD_ALIASES.get(normalized_field, ())
    for alias in aliases:
        alias_match = match_evidence(original_text, alias)
        if alias_match.quote_found:
            return alias_match

    return EvidenceMatch(False, "none", None)


def _unclear_field_reference(original_text: str, field: str) -> EvidenceMatch:
    normalized_field = re.sub(r"\s+", " ", field.casefold()).strip()
    pattern = _AMBIGUOUS_FIELD_PATTERNS.get(normalized_field)
    if pattern is None:
        return EvidenceMatch(False, "none", None)

    match = pattern.search(original_text)
    if match is None:
        return EvidenceMatch(False, "none", None)
    return match_evidence(original_text, match.group(0))


def _verify_missing_information(
    original_text: str,
    item: Mapping[str, Any],
    unverified: List[UnverifiedRequirement],
) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    unclear_reference = _unclear_field_reference(original_text, item["field"])
    if unclear_reference.quote_found and unclear_reference.matched_evidence is not None:
        reason = "The field is mentioned, but the request does not provide a sufficiently specific value."
        return None, {
            "id": item["id"],
            "requirement": item["field"],
            "evidence": unclear_reference.matched_evidence,
            "reason": reason,
            "status": "unclear",
            "verification": _verification(
                unclear_reference,
                "unclear",
                True,
                reason,
            ),
        }

    reference = _field_reference(original_text, item["field"])
    if reference.quote_found and reference.matched_evidence is not None:
        reason = (
            "Related source wording was found, so the claim that this information is absent "
            "cannot be confirmed."
        )
        unverified.append(
            _unverified_item(
                item_id=item["id"],
                source_type="missingInformation",
                requirement=item["field"],
                evidence=None,
                reason=reason,
                match=reference,
            )
        )
        return None, None

    reason = "No specific value for this field or associated date was found in the request."
    return (
        {
            "id": item["id"],
            "field": item["field"],
            "reason": item["reason"],
            "status": "missing",
            "verification": _verification(
                EvidenceMatch(False, "none", None),
                "missing",
                False,
                reason,
            ),
        },
        None,
    )


def _verify_evidence_item(
    original_text: str,
    item: Mapping[str, Any],
    *,
    source_type: UnverifiedSourceType,
    claim_field: str,
    unverified: List[UnverifiedRequirement],
) -> Optional[Dict[str, Any]]:
    claim = item[claim_field]
    evidence = item["evidence"]
    match = match_evidence(original_text, evidence)
    interpretation_supported = bool(
        match.quote_found
        and match.matched_evidence
        and _interpretation_is_supported(claim, match.matched_evidence)
    )

    if not match.quote_found or match.matched_evidence is None or not interpretation_supported:
        reason = (
            "The AI-provided quotation is empty, unsupported, or does not support this claim."
        )
        unverified.append(
            _unverified_item(
                item_id=item["id"],
                source_type=source_type,
                requirement=claim,
                evidence=evidence,
                reason=reason,
                match=match,
                interpretation_supported=interpretation_supported,
            )
        )
        return None

    vague_word = _vague_word(claim, match.matched_evidence)
    status: RequirementStatus = "unclear" if vague_word else "confirmed"
    reason = (
        f"The source contains subjective wording ('{vague_word}') without measurable criteria."
        if vague_word
        else "The quotation is traceable to the original request and supports the claim's key terms."
    )
    verified_item = dict(item)
    verified_item["status"] = status
    verified_item["verification"] = _verification(
        match,
        status,
        True,
        reason,
    )
    return verified_item


def _unverified_contradiction(
    item: Mapping[str, Any],
    original_text: str,
) -> UnverifiedRequirement:
    quotations = item["evidence"]
    matches = [match_evidence(original_text, quotation) for quotation in quotations]
    all_quotes_found = all(match.quote_found for match in matches)
    match_type: MatchType = (
        "normalized"
        if all_quotes_found and any(match.match_type == "normalized" for match in matches)
        else "exact" if all_quotes_found else "none"
    )
    reason = (
        "The cited wording is present, but independent rule-based checks did not confirm a contradiction."
        if all_quotes_found
        else "At least one AI-provided quotation was not found in the original request."
    )
    evidence_match = EvidenceMatch(
        all_quotes_found,
        match_type,
        matches[0].matched_evidence if all_quotes_found and matches else None,
    )
    return _unverified_item(
        item_id=item["id"],
        source_type="contradiction",
        requirement=item["description"],
        evidence=None,
        evidence_quotes=quotations,
        reason=reason,
        match=evidence_match,
    )


def verify_analysis_response(
    original_text: str,
    llm_response: Any,
) -> AnalysisResponse:
    """Verify every model quote and classify findings before they reach the API."""
    if not isinstance(original_text, str):
        raise ValueError("Original project text must be a string.")
    analysis: LLMAnalysisResponse = validate_analysis_response(llm_response)

    unverified: List[UnverifiedRequirement] = []
    confirmed_requirements = []
    unclear_requirements = []
    for section, items in (
        ("confirmed", analysis["confirmedRequirements"]),
        ("unclear", analysis["unclearRequirements"]),
    ):
        for item in items:
            confirmed, unclear = _verify_requirement(
                original_text,
                item,
                source_section=section,
                unverified=unverified,
            )
            if confirmed:
                confirmed_requirements.append(confirmed)
            if unclear:
                unclear_requirements.append(unclear)

    missing_information = []
    unclear_ids = {item["id"] for item in unclear_requirements}
    next_unclear_number = 1
    for item in analysis["missingInformation"]:
        verified_missing, unclear_field = _verify_missing_information(
            original_text,
            item,
            unverified,
        )
        if verified_missing:
            missing_information.append(verified_missing)
        if unclear_field:
            while f"UNC-{next_unclear_number:03d}" in unclear_ids:
                next_unclear_number += 1
            unclear_field["id"] = f"UNC-{next_unclear_number:03d}"
            unclear_ids.add(unclear_field["id"])
            next_unclear_number += 1
            unclear_requirements.append(unclear_field)

    verified_supplementary = {}
    supplementary_specs: Tuple[Tuple[str, str, UnverifiedSourceType], ...] = (
        ("constraints", "constraint", "constraint"),
        ("deadlines", "deadline", "deadline"),
        ("responsibilities", "responsibility", "responsibility"),
        ("potentialDeliverables", "deliverable", "deliverable"),
    )
    for section, claim_field, source_type in supplementary_specs:
        verified_supplementary[section] = []
        for item in analysis[section]:
            verified_item = _verify_evidence_item(
                original_text,
                item,
                source_type=source_type,
                claim_field=claim_field,
                unverified=unverified,
            )
            if verified_item:
                verified_supplementary[section].append(verified_item)

    contradictions, accepted_candidate_ids = analyze_contradictions(
        original_text,
        analysis["contradictions"],
    )
    for item in analysis["contradictions"]:
        if item["id"] not in accepted_candidate_ids:
            unverified.append(_unverified_contradiction(item, original_text))

    for contradiction in contradictions:
        evidence_matches = []
        for quotation in contradiction["evidence"]:
            match = match_evidence(original_text, quotation)
            if not match.quote_found or not match.matched_evidence:
                raise ValueError("Detected contradiction evidence could not be mapped to source.")
            evidence_matches.append(
                {
                    "quoteFound": True,
                    "matchType": match.match_type,
                    "matchedEvidence": match.matched_evidence,
                }
            )
        contradiction["verification"] = {
            "status": "confirmed",
            "interpretationSupported": True,
            "evidenceMatches": evidence_matches,
            "reason": contradiction["reason"],
        }

    response = {
        "projectOverview": analysis["projectOverview"],
        "confirmedRequirements": confirmed_requirements,
        "unclearRequirements": unclear_requirements,
        "missingInformation": missing_information,
        "unverifiedRequirements": unverified,
        "contradictions": contradictions,
        **verified_supplementary,
        "clarificationQuestions": analysis["clarificationQuestions"],
    }
    return cast(AnalysisResponse, response)
