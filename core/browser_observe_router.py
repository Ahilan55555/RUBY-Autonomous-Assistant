"""Detect requests that need fresh evidence from the open browser page."""

import re


_ACTION_RE = re.compile(
    r"\b(?:report|list|show|tell me|what(?:\s+is|\s+are|'s|\s+does)?|"
    r"which|describe|summari[sz]e|read|extract|identify)\b",
    re.IGNORECASE,
)
_PAGE_RE = re.compile(
    r"\b(?:page|webpage|website|browser|tab|youtube|search results?|"
    r"video player|video page)\b",
    re.IGNORECASE,
)
_CONTENT_RE = re.compile(
    r"\b(?:visible|shown|displayed|title|titles|content|text|links?|"
    r"results?|videos?|say|says|showing)\b",
    re.IGNORECASE,
)
_SUMMARY_ACTION_RE = re.compile(
    r"\b(?:summari[sz]e|describe|read|inspect|report)\b",
    re.IGNORECASE,
)
_OPERATIONAL_ACTION_RE = re.compile(
    r"\b(?:open|launch|navigate|go\s+to|click|play|watch|scroll|"
    r"type|enter|download|upload|close|switch\s+to|press)\b",
    re.IGNORECASE,
)


def is_browser_observation_request(text: str) -> bool:
    """Return True for a question about existing browser-page content.

    Requests that also ask Ruby to navigate or interact are left to the
    classifier/decomposer; their answer clause is handled after execution.
    """
    if not isinstance(text, str) or not text.strip():
        return False

    value = text.strip()
    if re.match(r"^\s*(?:how|why)\b", value, re.IGNORECASE):
        return False

    # Do not steal a request that still contains a browser action.
    if _OPERATIONAL_ACTION_RE.search(value):
        return False

    return bool(
        _ACTION_RE.search(value)
        and _PAGE_RE.search(value)
        and (
            _CONTENT_RE.search(value)
            or _SUMMARY_ACTION_RE.search(value)
        )
    )
