"""Validate box selections without silently falling back to the whole collection."""

import re

FILTER_ERROR = (
    "Der Boxnummernfilter ist ungültig. Bitte positive Boxnummern, Listen "
    "oder aufsteigende Bereiche wie 390-401 eingeben "
    "(höchstens 10.000 Boxnummern)."
)
MAX_FILTER_IDS = 10_000
_DASHES = str.maketrans(dict.fromkeys("‐‑‒–—―−", "-"))


def parse_box_filter(expression: str) -> list[str]:
    """Return exact, normalized box IDs; only an empty input means all boxes."""
    expression = expression.strip().translate(_DASHES)
    if not expression:
        return []
    if len(expression) > 2048:
        raise ValueError(FILTER_ERROR)
    result: set[int] = set()
    for item in re.split(r"[;,]", expression):
        match = re.fullmatch(r"\s*([0-9]+)\s*(?:-\s*([0-9]+)\s*)?", item)
        if not match:
            raise ValueError(FILTER_ERROR)
        start = int(match[1])
        end = int(match[2]) if match[2] else start
        if (
            start < 1
            or end > 2**63 - 1
            or end < start
            or end - start + 1 > MAX_FILTER_IDS
        ):
            raise ValueError(FILTER_ERROR)
        result.update(range(start, end + 1))
        if len(result) > MAX_FILTER_IDS:
            raise ValueError(FILTER_ERROR)
    return [str(identifier) for identifier in sorted(result)]
