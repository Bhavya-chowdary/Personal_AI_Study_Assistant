from backend.guardrails.citations import validate_citations


def test_accepts_valid_source_citation():
    sources = [{"source": "Source 1"}, {"source": "Source 2"}]
    valid, message = validate_citations(
        "A nuclear reactor produces heat [Source 1].",
        sources
    )
    assert valid is True
    assert message == ""


def test_rejects_unknown_source_citation():
    sources = [{"source": "Source 1"}]
    valid, message = validate_citations(
        "Claim [Source 3].",
        sources
    )
    assert valid is False
    assert "unknown citation" in message.lower()


def test_rejects_answer_without_citation():
    valid, message = validate_citations(
        "An uncited answer.",
        [{"source": "Source 1"}]
    )
    assert valid is False
    assert "did not contain" in message.lower()
