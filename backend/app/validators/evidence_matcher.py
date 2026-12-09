"""Literal evidence matching with source-span mapping for normalized matches."""

from dataclasses import dataclass
from typing import List, Literal, Optional, Tuple

MatchType = Literal["exact", "normalized", "none"]


@dataclass(frozen=True)
class EvidenceMatch:
    quote_found: bool
    match_type: MatchType
    matched_evidence: Optional[str]
    start: Optional[int] = None
    end: Optional[int] = None


def _normalize_with_spans(text: str) -> Tuple[str, List[Tuple[int, int]]]:
    normalized = []
    spans = []

    for index, character in enumerate(text):
        if character.isspace():
            if normalized and normalized[-1] == " ":
                spans[-1] = (spans[-1][0], index + 1)
            else:
                normalized.append(" ")
                spans.append((index, index + 1))
            continue

        folded = character.casefold()
        for folded_character in folded:
            normalized.append(folded_character)
            spans.append((index, index + 1))

    return "".join(normalized), spans


def match_evidence(original_text: str, quotation: object) -> EvidenceMatch:
    """Find a quotation literally, then by case/whitespace normalization only."""
    no_match = EvidenceMatch(False, "none", None)
    if not isinstance(original_text, str) or not isinstance(quotation, str):
        return no_match
    if not quotation.strip():
        return no_match

    exact_start = original_text.find(quotation)
    if exact_start >= 0:
        exact_end = exact_start + len(quotation)
        return EvidenceMatch(
            True,
            "exact",
            original_text[exact_start:exact_end],
            exact_start,
            exact_end,
        )

    normalized_source, source_spans = _normalize_with_spans(original_text)
    normalized_quotation, _ = _normalize_with_spans(quotation)
    if not normalized_quotation:
        return no_match

    normalized_start = normalized_source.find(normalized_quotation)
    if normalized_start < 0:
        return no_match

    normalized_end = normalized_start + len(normalized_quotation)
    start = source_spans[normalized_start][0]
    end = source_spans[normalized_end - 1][1]
    return EvidenceMatch(
        True,
        "normalized",
        original_text[start:end],
        start,
        end,
    )
