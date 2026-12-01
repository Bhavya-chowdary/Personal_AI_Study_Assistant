import re
from typing import Any


CITATION_PATTERN = re.compile(r"\[Source\s+(\d+)\]", re.IGNORECASE)


def validate_citations(answer: str, sources: list[dict[str, Any]]) -> tuple[bool, str]:
    """
    Ensure every citation label in the answer maps to a retrieved source.
    Require at least one citation for a generated, source-grounded answer.
    """
    cited_numbers = {
        int(number) for number in CITATION_PATTERN.findall(answer or "")
    }
    valid_numbers = {
        int(str(source.get("source", "")).replace("Source", "").strip())
        for source in sources
        if str(source.get("source", "")).replace("Source", "").strip().isdigit()
    }

    if not cited_numbers:
        return False, "The generated answer did not contain a source citation."

    invalid = cited_numbers - valid_numbers
    if invalid:
        return False, f"The answer contains unknown citation labels: {sorted(invalid)}"

    return True, ""
