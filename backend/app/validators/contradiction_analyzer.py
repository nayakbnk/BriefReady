"""Conservative source-only detection of explicit project contradictions."""

import math
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set, Tuple

from app.validators.evidence_matcher import EvidenceMatch, match_evidence

_MONTH_PATTERN = (
    r"January|February|March|April|May|June|July|August|September|October|November|December|"
    r"Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec"
)
_WEEKDAY_PATTERN = (
    r"Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|"
    r"Mon|Tue|Wed|Thu|Fri|Sat|Sun"
)
_DATE_PATTERNS = (
    re.compile(r"\b\d{4}-\d{1,2}-\d{1,2}\b"),
    re.compile(
        rf"\b(?:{_MONTH_PATTERN})\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,\s*\d{{4}})?\b",
        re.IGNORECASE,
    ),
    re.compile(
        rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:{_MONTH_PATTERN})(?:\s+\d{{4}})?\b",
        re.IGNORECASE,
    ),
    re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"),
    re.compile(
        rf"\b(?:next\s+)?(?:{_WEEKDAY_PATTERN})\b",
        re.IGNORECASE,
    ),
    re.compile(r"\b(?:today|tomorrow|next week|next month|next year)\b", re.IGNORECASE),
)
_MONTH_NUMBERS = {
    name.casefold(): number
    for number, names in enumerate(
        (
            ("January", "Jan"),
            ("February", "Feb"),
            ("March", "Mar"),
            ("April", "Apr"),
            ("May",),
            ("June", "Jun"),
            ("July", "Jul"),
            ("August", "Aug"),
            ("September", "Sep", "Sept"),
            ("October", "Oct"),
            ("November", "Nov"),
            ("December", "Dec"),
        ),
        start=1,
    )
    for name in names
}
_QUANTITY_PATTERN = re.compile(
    r"(?P<number>\d+(?:,\d{3})*(?:\.\d+)?)\s*(?P<multiplier>[km])?\s*"
    r"(?P<unit>pages?|screens?|users?|customers?|products?|items?|sections?|words?|"
    r"requests?|orders?|records?|roles?|languages?|currenc(?:y|ies)|integrations?|"
    r"milestones?|employees?|staff|members?|seats?|days?|weeks?|hours?|minutes?|"
    r"mins?|seconds?|secs?|months?|years?|dollars?|euros?|pounds?|USD|EUR|GBP|"
    r"pixels?|px|gb|mb|ms|percent|%)(?=\b|(?=\s|$|[.,;!?]))",
    re.IGNORECASE,
)
_CURRENCY_PREFIX_PATTERN = re.compile(
    r"(?P<unit>[$€£])\s*(?P<number>\d+(?:,\d{3})*(?:\.\d+)?)(?P<multiplier>[km])?\b",
    re.IGNORECASE,
)
_QUALIFIER_PATTERN = re.compile(
    r"(?:not more than|no more than|no less than|at least|at most|minimum(?: of)?|"
    r"maximum(?: of)?|up to|less than|fewer than|more than|greater than|within|"
    r"under|below|over|above|exceeding|exactly|around|about|roughly|approximately)\s*$",
    re.IGNORECASE,
)
_NEGATION_PATTERN = re.compile(
    r"\b(?:not|no|never|without|cannot|can't|can’t|don't|don’t|doesn't|doesn’t|"
    r"won't|won’t|mustn't|mustn’t|shouldn't|shouldn’t)\b",
    re.IGNORECASE,
)
_WORD_PATTERN = re.compile(r"[^\W_]+(?:[+#]+)?", re.UNICODE)
_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by",
    "for", "from", "in", "into", "is", "it", "of", "on", "or", "our", "the",
    "their", "this", "to", "was", "were", "with",
}
_ACTION_WORDS = {
    "add", "build", "create", "develop", "do", "include", "make", "provide",
    "require", "requires", "should", "must", "use", "want", "wants",
}
_QUANTITY_UNITS = {
    "page", "screen", "user", "customer", "product", "item", "section", "word",
    "request", "order", "record", "role", "language", "currency", "currencies",
    "integration", "milestone", "employee", "staff", "member", "seat",
    "day", "week", "hour", "minute", "min", "second", "sec", "month",
    "year", "dollar", "euro", "pound", "usd", "eur", "gbp", "pixel", "px",
    "gb", "mb", "ms", "percent",
}
_CURRENCY_UNIT_ALIASES = {"usd": "dollar", "eur": "euro", "gbp": "pound"}
_CURRENCY_UNITS = {"dollar", "euro", "pound"}
_BUDGET_CONTEXT_TERMS = {
    "budget", "budgets", "cost", "costs", "price", "pricing",
    "spend", "spending", "fee", "fees", "funding", "allocation", "allocated",
}
_TIME_UNIT_SECONDS = {
    "ms": 0.001,
    "sec": 1.0,
    "second": 1.0,
    "min": 60.0,
    "minute": 60.0,
    "hour": 3600.0,
    "day": 86400.0,
    "week": 604800.0,
}
_ACTOR_TERMS = {
    "admin", "administrator", "customer", "client", "guest",
    "staff", "employee", "moderator", "vendor", "manager", "user",
}
_MANDATORY_MODALITY = {"mandatory", "required"}
_OPTIONAL_MODALITY = {"optional"}
_SCHEDULE_TERMS = {
    "deadline": {"deadline", "due", "duedate"},
    "delivery": {"deliver", "delivery", "deliverable", "ship"},
    "completion": {"finish", "complete", "completion"},
    "launch": {"launch", "release", "rollout", "live", "golive"},
}


@dataclass(frozen=True)
class SourceClause:
    text: str
    start: int
    end: int


@dataclass(frozen=True)
class DateMention:
    value: str
    start: int
    end: int


@dataclass(frozen=True)
class QuantityMention:
    value: float
    unit: str
    qualifier: str
    start: int
    end: int
    context: Set[str]


def _source_clauses(text: str) -> List[SourceClause]:
    clauses = []
    separators = re.finditer(
        r"[.!?;]+|\n+|\s+\bbut\b\s+|,\s*\bhowever\b\s+|\s+\bhowever,\s+",
        text,
        re.IGNORECASE,
    )
    start = 0
    for separator in separators:
        is_punctuation = separator.group(0)[0] in ".!?;"
        end = separator.end() if is_punctuation else separator.start()
        _append_clause(clauses, text, start, end)
        start = separator.end()
    _append_clause(clauses, text, start, len(text))
    return clauses


def _append_clause(clauses: List[SourceClause], text: str, start: int, end: int) -> None:
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    if start < end:
        clauses.append(SourceClause(text[start:end], start, end))


def _canonical_date(value: str) -> str:
    normalized = re.sub(r"\s+", " ", value.casefold()).strip()
    iso_match = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", normalized)
    if iso_match:
        year, month, day = iso_match.groups()
        return f"calendar:{int(month)}:{int(day)}:{int(year)}"

    month_first = re.fullmatch(
        rf"({_MONTH_PATTERN.casefold()})\s+(\d{{1,2}})(?:st|nd|rd|th)?(?:,\s*(\d{{4}}))?",
        normalized,
    )
    day_first = re.fullmatch(
        rf"(\d{{1,2}})(?:st|nd|rd|th)?\s+({_MONTH_PATTERN.casefold()})(?:\s+(\d{{4}}))?",
        normalized,
    )
    if month_first:
        month_name, day, year = month_first.groups()
    elif day_first:
        day, month_name, year = day_first.groups()
    else:
        month_name = ""
        day = ""
        year = None
    if month_name in _MONTH_NUMBERS:
        return f"calendar:{_MONTH_NUMBERS[month_name]}:{int(day)}:{year or '*'}"

    numeric_date = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})", normalized)
    if numeric_date:
        first, second, numeric_year = (int(part) for part in numeric_date.groups())
        return f"numeric:{first}:{second}:{numeric_year}"

    return f"text:{normalized}"


def extract_date_mentions(text: str) -> List[DateMention]:
    """Return date-like source spans; this does not infer a calendar date."""
    mentions = []
    for pattern in _DATE_PATTERNS:
        for match in pattern.finditer(text):
            mentions.append(
                DateMention(
                    _canonical_date(match.group(0)),
                    match.start(),
                    match.end(),
                )
            )
    mentions.sort(key=lambda mention: (mention.start, mention.end))

    unique = []
    for mention in mentions:
        if any(
            existing.start < mention.end and mention.start < existing.end
            for existing in unique
        ):
            continue
        unique.append(mention)
    return unique


def _date_values(clause: SourceClause) -> List[str]:
    return [mention.value for mention in extract_date_mentions(clause.text)]


def _dates_differ(first: str, second: str) -> bool:
    first_parts = first.split(":")
    second_parts = second.split(":")
    if first_parts[0] == second_parts[0] == "calendar":
        if first_parts[1:3] != second_parts[1:3]:
            return True
        return (
            first_parts[3] != second_parts[3]
            and "*" not in {first_parts[3], second_parts[3]}
        )
    if first_parts[0] == second_parts[0] == "text":
        first_text = first[5:] if first.startswith("text:") else first
        second_text = second[5:] if second.startswith("text:") else second
        if first_text.startswith("next "):
            first_text = first_text[5:]
        if second_text.startswith("next "):
            second_text = second_text[5:]
        return first_text != second_text
    return first != second


def _normalize_stem(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return f"{word[:-3]}y"
    if len(word) >= 4 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def _schedule_topics(text: str) -> Set[str]:
    words = {word.casefold() for word in _WORD_PATTERN.findall(text)}
    if "due" in words and "date" in words:
        words.add("duedate")
    if "go" in words and "live" in words:
        words.add("golive")
    return {
        topic
        for topic, terms in _SCHEDULE_TERMS.items()
        if words.intersection(terms)
    }


def _quantity_context(text: str, unit: str) -> Set[str]:
    words = {word.casefold() for word in _WORD_PATTERN.findall(text)}
    normalized = {_normalize_stem(word) for word in words} - _STOP_WORDS - _QUANTITY_UNITS
    if unit in _CURRENCY_UNITS and (words & _BUDGET_CONTEXT_TERMS) and "per" not in words:
        normalized.add("__budget__")
    if unit in _TIME_UNIT_SECONDS:
        for topic in _schedule_topics(text):
            normalized.add(f"__topic_{topic}__")
    return normalized


def _quantity_mentions(clause: SourceClause) -> List[QuantityMention]:
    mentions = []
    matches = [
        (match, match.group("unit"), match.group("multiplier"))
        for match in _QUANTITY_PATTERN.finditer(clause.text)
    ]
    currency_units = {"$": "dollar", "€": "euro", "£": "pound"}
    matches.extend(
        (match, currency_units[match.group("unit")], match.group("multiplier"))
        for match in _CURRENCY_PREFIX_PATTERN.finditer(clause.text)
    )

    for match, unit, multiplier in matches:
        try:
            value = float(match.group("number").replace(",", ""))
        except ValueError:
            continue

        if isinstance(multiplier, str):
            mult_lower = multiplier.casefold()
            if mult_lower == "k":
                value *= 1_000.0
            elif mult_lower == "m":
                value *= 1_000_000.0

        unit = unit.casefold()
        unit = _CURRENCY_UNIT_ALIASES.get(unit, unit)
        if unit == "currencies":
            unit = "currency"
        elif unit.endswith("s") and unit not in {"us", "ms"}:
            unit = unit[:-1]
        prefix = clause.text[max(0, match.start() - 32):match.start()]
        qualifier_match = _QUALIFIER_PATTERN.search(prefix)
        qualifier = qualifier_match.group(0).casefold() if qualifier_match else ""
        mentions.append(
            QuantityMention(
                value=value,
                unit=unit,
                qualifier=qualifier,
                start=clause.start + match.start(),
                end=clause.start + match.end(),
                context=_quantity_context(clause.text, unit),
            )
        )
    return mentions


def _quantity_interval(mention: QuantityMention, scale: float = 1.0) -> Tuple[float, float]:
    qualifier = mention.qualifier
    scaled_value = mention.value * scale
    if any(
        word in qualifier
        for word in ("around", "about", "roughly", "approximately")
    ):
        return 0, math.inf
    if (
        "at least" in qualifier
        or "minimum" in qualifier
        or "no less than" in qualifier
        or "more than" in qualifier
        or "greater than" in qualifier
        or "over" in qualifier
        or "above" in qualifier
        or "exceeding" in qualifier
    ):
        return scaled_value, math.inf
    if (
        "at most" in qualifier
        or "no more than" in qualifier
        or "not more than" in qualifier
        or "maximum" in qualifier
        or "up to" in qualifier
        or "less than" in qualifier
        or "fewer than" in qualifier
        or "within" in qualifier
        or "under" in qualifier
        or "below" in qualifier
    ):
        return 0, scaled_value
    return scaled_value, scaled_value


def _instruction_signature(text: str) -> Set[str]:
    words = {_normalize_stem(word.casefold()) for word in _WORD_PATTERN.findall(text)}
    return words - _STOP_WORDS - _ACTION_WORDS - {
        "not", "no", "never", "without", "cannot", "cant", "dont", "doesnt",
        "wont", "mustnt", "shouldnt",
    }


def _has_actor_mismatch(left_signature: Set[str], right_signature: Set[str]) -> bool:
    left_only_actors = (left_signature - right_signature) & _ACTOR_TERMS
    right_only_actors = (right_signature - left_signature) & _ACTOR_TERMS
    return bool(left_only_actors and right_only_actors and left_only_actors != right_only_actors)


def _has_instruction_negation(text: str) -> bool:
    without_numeric_qualifiers = re.sub(
        r"\b(?:not|no)\s+more\s+than\b",
        "",
        text,
        flags=re.IGNORECASE,
    )
    return bool(_NEGATION_PATTERN.search(without_numeric_qualifiers))


def _pair_conflict(
    first: SourceClause,
    second: SourceClause,
) -> Optional[Tuple[str, str]]:
    first_dates = _date_values(first)
    second_dates = _date_values(second)
    shared_schedule_topics = _schedule_topics(first.text) & _schedule_topics(second.text)
    if shared_schedule_topics and any(
        _dates_differ(first_date, second_date)
        for first_date in first_dates
        for second_date in second_dates
    ):
        topic = sorted(shared_schedule_topics)[0]
        return (
            f"Conflicting {topic} dates",
            "The original request assigns different dates to the same schedule category.",
        )

    first_quantities = _quantity_mentions(first)
    second_quantities = _quantity_mentions(second)
    for left in first_quantities:
        for right in second_quantities:
            if left.unit == right.unit:
                left_scale, right_scale = 1.0, 1.0
            elif left.unit in _TIME_UNIT_SECONDS and right.unit in _TIME_UNIT_SECONDS:
                left_scale = _TIME_UNIT_SECONDS[left.unit]
                right_scale = _TIME_UNIT_SECONDS[right.unit]
            else:
                continue
            shared_context = left.context & right.context
            if not shared_context:
                continue
            left_min, left_max = _quantity_interval(left, left_scale)
            right_min, right_max = _quantity_interval(right, right_scale)
            if max(left_min, right_min) > min(left_max, right_max):
                if "__budget__" in shared_context:
                    return (
                        "Conflicting budget limits",
                        "The original request gives incompatible budget or cost constraints.",
                    )
                if left.unit != right.unit:
                    return (
                        "Conflicting time constraints",
                        "The original request gives incompatible duration constraints for the same activity.",
                    )
                return (
                    f"Conflicting quantities for {left.unit}s",
                    "The original request gives incompatible numeric constraints for the same quantity.",
                )

    first_negated = _has_instruction_negation(first.text)
    second_negated = _has_instruction_negation(second.text)
    if first_negated != second_negated:
        left_signature = _instruction_signature(first.text)
        right_signature = _instruction_signature(second.text)
        if not _has_actor_mismatch(left_signature, right_signature):
            shared_terms = left_signature & right_signature
            smaller_signature = min(
                (left_signature, right_signature),
                key=len,
            )
            if shared_terms and (
                smaller_signature.issubset(shared_terms)
                or len(shared_terms) / max(len(left_signature | right_signature), 1) >= 0.6
                or (
                    len(shared_terms) >= 2
                    and len(shared_terms) / max(len(smaller_signature), 1) >= 0.6
                )
            ):
                return (
                    "Conflicting instructions",
                    "The original request both permits and prohibits the same stated subject.",
                )

    if not first_negated and not second_negated:
        left_words = {word.casefold() for word in _WORD_PATTERN.findall(first.text)}
        right_words = {word.casefold() for word in _WORD_PATTERN.findall(second.text)}
        opposing_modality = (
            bool(left_words & _MANDATORY_MODALITY) and bool(right_words & _OPTIONAL_MODALITY)
        ) or (
            bool(left_words & _OPTIONAL_MODALITY) and bool(right_words & _MANDATORY_MODALITY)
        )
        if opposing_modality:
            left_sig = _instruction_signature(first.text) - _MANDATORY_MODALITY - _OPTIONAL_MODALITY
            right_sig = _instruction_signature(second.text) - _MANDATORY_MODALITY - _OPTIONAL_MODALITY
            if not _has_actor_mismatch(left_sig, right_sig):
                shared_terms = left_sig & right_sig
                smaller_sig = min((left_sig, right_sig), key=len)
                if shared_terms and (
                    smaller_sig.issubset(shared_terms)
                    or len(shared_terms) / max(len(smaller_sig), 1) >= 0.6
                ):
                    return (
                        "Conflicting requirement obligations",
                        "The original request marks the same subject as both mandatory and optional.",
                    )

    return None


def _clause_containing(
    clauses: Sequence[SourceClause],
    start: int,
    end: int,
) -> Optional[SourceClause]:
    for clause in clauses:
        if clause.start <= start and end <= clause.end:
            return clause
    return None


def _candidate_pair(
    candidate: Mapping[str, Any],
    original_text: str,
    clauses: Sequence[SourceClause],
) -> Optional[Tuple[SourceClause, SourceClause]]:
    quotations = candidate.get("evidence")
    if not isinstance(quotations, list):
        return None

    matched_clauses = []
    for quotation in quotations:
        match = match_evidence(original_text, quotation)
        if not match.quote_found or match.start is None or match.end is None:
            continue
        clause = _clause_containing(clauses, match.start, match.end)
        if clause is not None and clause not in matched_clauses:
            matched_clauses.append(clause)
    for index, first in enumerate(matched_clauses):
        for second in matched_clauses[index + 1:]:
            if first != second:
                return first, second
    return None


def analyze_contradictions(
    original_text: str,
    llm_candidates: Sequence[Mapping[str, Any]] = (),
) -> Tuple[List[Dict[str, Any]], Set[str]]:
    """Find source-supported conflicts and validate any LLM-proposed candidates."""
    if not isinstance(original_text, str):
        return [], set()

    clauses = _source_clauses(original_text)
    detected: List[Dict[str, Any]] = []
    detected_spans: Set[Tuple[Tuple[int, int], Tuple[int, int]]] = set()

    def add_conflict(first: SourceClause, second: SourceClause, conflict: Tuple[str, str]) -> None:
        ordered = sorted((first, second), key=lambda clause: clause.start)
        key = tuple(sorted(((ordered[0].start, ordered[0].end), (ordered[1].start, ordered[1].end))))
        if key in detected_spans:
            return
        detected_spans.add(key)
        detected.append(
            {
                "description": conflict[0],
                "evidence": [ordered[0].text, ordered[1].text],
                "reason": conflict[1],
            }
        )

    for index, first in enumerate(clauses):
        for second in clauses[index + 1:]:
            conflict = _pair_conflict(first, second)
            if conflict:
                add_conflict(first, second, conflict)

    accepted_candidate_ids: Set[str] = set()
    for candidate in llm_candidates:
        candidate_id = candidate.get("id")
        pair = _candidate_pair(candidate, original_text, clauses)
        if pair is None:
            continue
        conflict = _pair_conflict(pair[0], pair[1])
        if conflict is None:
            continue
        if isinstance(candidate_id, str):
            accepted_candidate_ids.add(candidate_id)
        add_conflict(pair[0], pair[1], conflict)

    for index, contradiction in enumerate(detected, start=1):
        contradiction["id"] = f"CON-{index:03d}"
    return detected, accepted_candidate_ids
