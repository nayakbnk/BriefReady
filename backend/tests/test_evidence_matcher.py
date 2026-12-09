from app.validators.evidence_matcher import match_evidence


def test_exact_match_preserves_punctuation_and_special_characters():
    source = 'Use C++ (v2.0) & "A/B"; keep €5.'
    quotation = 'C++ (v2.0) & "A/B"; keep €5'

    match = match_evidence(source, quotation)

    assert match.quote_found is True
    assert match.match_type == "exact"
    assert match.matched_evidence == quotation
    assert source[match.start:match.end] == quotation


def test_case_and_whitespace_normalization_maps_to_original_source_span():
    source = "Build a  Website\tfor our\nbusiness."
    quotation = "build a website for our business."

    match = match_evidence(source, quotation)

    assert match.quote_found is True
    assert match.match_type == "normalized"
    assert match.matched_evidence == "Build a  Website\tfor our\nbusiness."
    assert source[match.start:match.end] == match.matched_evidence


def test_normalization_does_not_ignore_punctuation_changes():
    match = match_evidence("Use C++ for the site.", "Use C for the site.")

    assert match.quote_found is False
    assert match.match_type == "none"
    assert match.matched_evidence is None


def test_casefold_expansion_still_returns_the_original_text():
    match = match_evidence("The Straße is closed.", "STRASSE")

    assert match.quote_found is True
    assert match.match_type == "normalized"
    assert match.matched_evidence == "Straße"
