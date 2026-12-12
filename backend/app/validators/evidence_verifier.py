"""Verify LLM evidence and conservatively classify its findings."""

import re
from typing import Any, Dict, List, Mapping, Optional, Set, Tuple, cast

from app.schemas.analysis_response import (
    AnalysisResponse,
    EvidenceVerification,
    LLMAnalysisResponse,
    RequirementCategory,
    RequirementRelationship,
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

_WORD_PATTERN = re.compile(
    r"\d+(?:,\d{3})*(?:\.\d+)?|[^\W_]+(?:[+#]+)?",
    re.UNICODE,
)
_NUMBER_PATTERN = re.compile(r"\b(\d+(?:,\d{3})*(?:\.\d+)?)\s*([km])?\b", re.IGNORECASE)
_DEPENDENCY_CUE_PATTERN = re.compile(
    r"\b(?:if|when|once|after|before|until|unless|depends?\s+on|requires?|"
    r"prerequisite|based\s+on|first|then|blocked\s+by)\b",
    re.IGNORECASE,
)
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
_FRAMING_WORDS = {
    "allow", "allows", "allowed",
    "capability", "capabilities",
    "enable", "enables", "enabled",
    "feature", "features",
    "functionality",
    "include", "includes", "included", "including",
    "provide", "provides", "provided", "providing",
    "request", "requests", "requested", "requesting",
    "support", "supports", "supported", "supporting",
}
_MORPHOLOGY_MAP = {
    "authentication": "authenticate",
    "auth": "authenticate",
    "booking": "book",
    "bookings": "book",
    "built": "build",
    "configuration": "configure",
    "creation": "create",
    "deletion": "delete",
    "deployment": "deploy",
    "development": "develop",
    "documentation": "document",
    "integration": "integrate",
    "integrations": "integrate",
    "management": "manage",
    "notification": "notify",
    "notifications": "notify",
    "paid": "pay",
    "payment": "pay",
    "payments": "pay",
    "registration": "register",
    "registrations": "register",
    "sent": "send",
    "submission": "submit",
    "submissions": "submit",
    "validation": "validate",
    "verification": "verify",
    "written": "write",
    "wrote": "write",
}
_NEGATION_PATTERN = re.compile(
    r"\b(?:not|no|never|without|cannot|can't|can’t|don't|don’t|doesn't|doesn’t|"
    r"won't|won’t|mustn't|mustn’t|shouldn't|shouldn’t)\b",
    re.IGNORECASE,
)
_VAGUE_PATTERNS = (
    re.compile(r"\bmodern\b", re.IGNORECASE),
    re.compile(r"\bprofessional\b", re.IGNORECASE),
    re.compile(r"\bquick(?:ly)?\b|\bfast\b|\bsoon\b|\basap\b|\burgent\b", re.IGNORECASE),
    re.compile(r"\beasy(?:\s+to\s+use)?\b|\beasily\b", re.IGNORECASE),
    re.compile(r"\buser[\s-]+friendly\b", re.IGNORECASE),
    re.compile(r"\bintuitive\b|\bsimple\b|\bbeautiful\b|\bclean\b", re.IGNORECASE),
    re.compile(r"\bseamless\b|\brobust\b|\bscalable\b|\befficient\b|\bflexible\b", re.IGNORECASE),
    re.compile(r"\bsecure\b|\bresponsive\b|\bhigh[\s-]+quality\b", re.IGNORECASE),
)
_GENERIC_RELATIONSHIP_WORDS = {
    "website", "site", "web", "app", "application", "system", "software",
    "platform", "project", "business", "feature", "features", "service",
    "services", "page", "pages", "data", "user", "users", "client",
    "clarification", "missing", "detail", "details", "information",
    "criteria", "value", "specific", "measurable", "wording",
}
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


def _token_variants(word: str) -> Set[str]:
    """Return conservative morphological variants for lexical grounding."""
    if re.fullmatch(r"\d+(?:,\d{3})*(?:\.\d+)?", word):
        return {word.replace(",", "")}

    variants = {word}
    mapped = _MORPHOLOGY_MAP.get(word)
    if mapped:
        variants.add(mapped)
        return variants

    base = word
    if len(base) > 4 and base.endswith("ies"):
        base = f"{base[:-3]}y"
        variants.add(base)
    elif len(base) > 4 and re.search(r"(?:ch|sh|x|s|z)es$", base):
        base = base[:-2]
        variants.add(base)
    elif len(base) >= 4 and base.endswith("s") and not base.endswith(("ss", "us", "is")):
        base = base[:-1]
        variants.add(base)

    for suffix in ("ing", "ed"):
        if len(base) >= len(suffix) + 3 and base.endswith(suffix):
            stem = base[: -len(suffix)]
            variants.add(stem)
            variants.add(f"{stem}e")
            if len(stem) >= 3 and stem[-1] == stem[-2]:
                variants.add(stem[:-1])

    return variants


def _normalized_numbers(text: str) -> Set[str]:
    numbers: Set[str] = set()
    for match in _NUMBER_PATTERN.finditer(text):
        raw_num = match.group(1).replace(",", "")
        multiplier = (match.group(2) or "").casefold()
        if multiplier in {"k", "m"}:
            try:
                factor = 1_000 if multiplier == "k" else 1_000_000
                scaled = float(raw_num) * factor
                numbers.add(str(int(scaled)) if scaled.is_integer() else str(scaled))
            except ValueError:
                numbers.add(raw_num)
        else:
            numbers.add(raw_num)
    return numbers


def _expanded_word_variants(text: str) -> Set[str]:
    variants: Set[str] = set()
    for word in _words(text):
        variants.update(_token_variants(word))
    for part in re.findall(r"[a-z0-9]+", text.casefold()):
        variants.update(_token_variants(part))
    variants.update(_normalized_numbers(text))
    return variants


def _interpretation_is_supported(requirement: str, evidence: str) -> bool:
    if bool(_NEGATION_PATTERN.search(requirement)) != bool(_NEGATION_PATTERN.search(evidence)):
        return False

    req_numbers = _normalized_numbers(requirement)
    ev_numbers = _normalized_numbers(evidence)
    if not req_numbers.issubset(ev_numbers):
        return False

    if match_evidence(evidence, requirement).quote_found:
        return True

    raw_requirement_words = _meaningful_words(requirement)
    if not raw_requirement_words:
        return False

    core_requirement_words = raw_requirement_words - _FRAMING_WORDS
    target_words = core_requirement_words or raw_requirement_words
    evidence_variants = _expanded_word_variants(evidence)

    return all(
        bool(_token_variants(word) & evidence_variants)
        for word in target_words
    )


def _vague_word(requirement: str, evidence: str) -> Optional[str]:
    for pattern in _VAGUE_PATTERNS:
        match = pattern.search(requirement) or pattern.search(evidence)
        if match:
            return match.group(0)
    return None


def _vague_guidance(vague_word: str) -> str:
    term = vague_word.casefold()
    if any(word in term for word in ("modern", "professional", "beautiful", "clean")):
        return (
            f"Clarify visual style guidelines, layout references, or brand standards "
            f"rather than relying on '{vague_word}'."
        )
    if any(word in term for word in ("quick", "fast", "soon", "asap", "urgent")):
        return (
            f"Clarify whether '{vague_word}' refers to a target delivery date or "
            f"measurable response and load-time targets."
        )
    if any(word in term for word in ("user", "easy", "intuitive", "simple")):
        return (
            f"Clarify which user workflows, onboarding steps, or accessibility criteria "
            f"define '{vague_word}'."
        )
    if "secure" in term:
        return (
            f"Clarify required authentication methods, access controls, encryption, or "
            f"compliance standards instead of leaving '{vague_word}' unspecified."
        )
    if any(
        word in term
        for word in ("scalable", "robust", "seamless", "efficient", "responsive", "quality", "flexible")
    ):
        return (
            f"Clarify expected traffic/data volume, supported devices, or measurable "
            f"service-level targets for '{vague_word}'."
        )
    return (
        f"Clarify specific, measurable acceptance criteria rather than relying on '{vague_word}'."
    )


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
    if not interpretation_supported and source_section == "unclear":
        interpretation_supported = _unclear_field_reference(
            match.matched_evidence,
            requirement,
        ).quote_found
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
            else _vague_guidance(vague_word)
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
        _vague_guidance(vague_word)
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


def _relationship_domain_tokens(text: str) -> Set[str]:
    words = _meaningful_words(text) - _FRAMING_WORDS - _GENERIC_RELATIONSHIP_WORDS
    tokens: Set[str] = set()
    for word in words:
        tokens.update(_token_variants(word))
    return tokens - _GENERIC_RELATIONSHIP_WORDS


def _verify_relationships(
    original_text: str,
    llm_relationships: Any,
    confirmed_requirements: List[Dict[str, Any]],
    unclear_requirements: List[Dict[str, Any]],
    missing_information: List[Dict[str, Any]],
    verified_supplementary: Dict[str, List[Dict[str, Any]]],
) -> List[RequirementRelationship]:
    valid_ids: Set[str] = set()
    unresolved_ids: Set[str] = set()

    for item in confirmed_requirements:
        valid_ids.add(item["id"])
    for item in unclear_requirements:
        valid_ids.add(item["id"])
        unresolved_ids.add(item["id"])
    for item in missing_information:
        valid_ids.add(item["id"])
        unresolved_ids.add(item["id"])
    for section_items in verified_supplementary.values():
        for item in section_items:
            valid_ids.add(item["id"])
            if item.get("status") == "unclear":
                unresolved_ids.add(item["id"])

    verified: List[RequirementRelationship] = []
    seen_edges: Set[Tuple[str, str, str]] = set()

    if isinstance(llm_relationships, list):
        for raw_rel in llm_relationships:
            source_id = raw_rel["sourceId"]
            target_id = raw_rel["targetId"]
            rel_type = raw_rel["type"]
            if source_id not in valid_ids or target_id not in valid_ids or source_id == target_id:
                continue
            if rel_type == "blocked_by_unresolved" and target_id not in unresolved_ids:
                continue

            edge_key = (source_id, target_id, rel_type)
            if edge_key in seen_edges:
                continue

            evidence = raw_rel.get("evidence")
            if isinstance(evidence, str) and evidence.strip():
                match = match_evidence(original_text, evidence)
                if not match.quote_found or match.matched_evidence is None:
                    continue
            else:
                match = EvidenceMatch(False, "none", None)

            has_cue = bool(
                match.matched_evidence and _DEPENDENCY_CUE_PATTERN.search(match.matched_evidence)
            )
            if raw_rel["certainty"] == "explicit" and match.quote_found and match.matched_evidence:
                if rel_type in {"depends_on", "prerequisite_for", "blocked_by_unresolved"} and not has_cue:
                    certainty = "uncertain"
                    status = "uncertain"
                    verification_status: RequirementStatus = "unverified"
                    interpretation_supported = False
                    reason = (
                        "The source quotation exists, but it does not contain explicit dependency "
                        "or conditional wording; relationship certainty is marked uncertain."
                    )
                else:
                    certainty = "explicit"
                    status = "confirmed"
                    verification_status = "confirmed"
                    interpretation_supported = True
                    reason = "The relationship is supported by an explicit source quotation."
            else:
                certainty = "uncertain"
                status = "uncertain"
                verification_status = "unverified"
                interpretation_supported = False
                reason = "This relationship is uncertain and requires confirmation with the client."

            seen_edges.add(edge_key)
            verified.append(
                {
                    "id": f"REL-{len(verified) + 1:03d}",
                    "sourceId": source_id,
                    "targetId": target_id,
                    "type": rel_type,
                    "description": raw_rel["description"],
                    "certainty": certainty,
                    "evidence": match.matched_evidence,
                    "status": status,
                    "verification": _verification(
                        match,
                        verification_status,
                        interpretation_supported,
                        reason,
                    ),
                }
            )

    unresolved_candidates = [
        *(
            (item["id"], item["requirement"], _relationship_domain_tokens(item["requirement"]))
            for item in unclear_requirements
        ),
        *(
            (item["id"], item["field"], _relationship_domain_tokens(item["field"]))
            for item in missing_information
        ),
    ]
    for req in confirmed_requirements:
        req_tokens = _relationship_domain_tokens(req["requirement"])
        if not req_tokens:
            continue
        for target_id, target_label, target_tokens in unresolved_candidates:
            shared = req_tokens & target_tokens
            if not shared:
                continue
            edge_key = (req["id"], target_id, "blocked_by_unresolved")
            if edge_key in seen_edges:
                continue
            seen_edges.add(edge_key)
            verified.append(
                {
                    "id": f"REL-{len(verified) + 1:03d}",
                    "sourceId": req["id"],
                    "targetId": target_id,
                    "type": "blocked_by_unresolved",
                    "description": (
                        f"'{req['requirement']}' may depend on resolving '{target_label}'."
                    ),
                    "certainty": "uncertain",
                    "evidence": None,
                    "status": "uncertain",
                    "verification": _verification(
                        EvidenceMatch(False, "none", None),
                        "unverified",
                        False,
                        "Both items reference the same topic, so this requirement may depend on an unresolved decision.",
                    ),
                }
            )

    return verified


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
    explicit_unclear_ids = {item["id"] for item in analysis["unclearRequirements"]}
    next_unclear_number = 1

    def next_unclear_id() -> str:
        nonlocal next_unclear_number
        while f"UNC-{next_unclear_number:03d}" in explicit_unclear_ids:
            next_unclear_number += 1
        assigned = f"UNC-{next_unclear_number:03d}"
        explicit_unclear_ids.add(assigned)
        next_unclear_number += 1
        return assigned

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
                if section == "confirmed" and not unclear["id"].startswith("UNC-"):
                    unclear["id"] = next_unclear_id()
                unclear_requirements.append(unclear)

    missing_information = []
    for item in analysis["missingInformation"]:
        verified_missing, unclear_field = _verify_missing_information(
            original_text,
            item,
            unverified,
        )
        if verified_missing:
            missing_information.append(verified_missing)
        if unclear_field:
            unclear_field["id"] = next_unclear_id()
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

    relationships = _verify_relationships(
        original_text,
        analysis.get("requirementRelationships", []),
        confirmed_requirements,
        unclear_requirements,
        missing_information,
        verified_supplementary,
    )

    response = {
        "projectOverview": analysis["projectOverview"],
        "confirmedRequirements": confirmed_requirements,
        "unclearRequirements": unclear_requirements,
        "missingInformation": missing_information,
        "unverifiedRequirements": unverified,
        "contradictions": contradictions,
        **verified_supplementary,
        "clarificationQuestions": analysis["clarificationQuestions"],
        "requirementRelationships": relationships,
    }
    return cast(AnalysisResponse, response)
