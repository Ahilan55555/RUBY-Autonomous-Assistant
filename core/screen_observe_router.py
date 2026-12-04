"""Deterministic routing for explicit read-only screen observation requests."""

import re


_SCREEN_OBSERVATION_PATTERNS = (
    re.compile(
        r"\b(?:observe|inspect|describe|read|look at)\s+"
        r"(?:my\s+)?(?:current\s+)?screen\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bwhat(?:\s+is|'s)\s+(?:currently\s+)?"
        r"(?:open|shown|displayed|visible)\s+(?:on|in)\s+"
        r"(?:my\s+)?screen\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bwhat\s+(?:is|can you see)\s+(?:on|in)\s+"
        r"(?:my\s+)?screen\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\btell me what(?:\s+is|'s)\s+(?:on|in)\s+"
        r"(?:my\s+)?screen\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bread\s+(?:the\s+)?visible\s+screen\s+content\b",
        re.IGNORECASE,
    ),
)


def is_screen_observation_request(text: str) -> bool:
    """Return True only for explicit requests to inspect the current screen."""
    if not isinstance(text, str) or not text.strip():
        return False
    # Distinguish a direct observation request from a how-to question.
    if re.match(
        r"^\s*(?:how|why)\s+(?:do|can|should|would)\s+i\b",
        text,
        re.IGNORECASE,
    ):
        return False
    return any(pattern.search(text) for pattern in _SCREEN_OBSERVATION_PATTERNS)
