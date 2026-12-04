import pytest

from modules.agents.reasoning_agent import ReasoningAgent


def make_element(name, role="push button", states=None):
    return {
        "name": name,
        "role": role,
        "bounds": {"x": 100, "y": 100, "width": 90, "height": 32},
        "states": states or ["showing", "visible", "enabled"],
    }


def test_pause_matches_youtube_accessible_shortcut_label():
    element = make_element("Pause (k)")

    result = ReasoningAgent().find_semantic_target([element], "Pause")

    assert result["success"] is True
    assert result["element"] is element
    assert result["semantic"] == "literal_text_shortcut_suffix"


def test_exact_accessible_label_still_takes_precedence():
    exact = make_element("Pause")
    shortcut = make_element("Pause (k)")

    result = ReasoningAgent().find_semantic_target([exact, shortcut], "Pause")

    assert result["success"] is True
    assert result["element"] is exact
    assert result["semantic"] == "literal_text"


def test_shortcut_suffix_matching_is_case_insensitive():
    element = make_element("PAUSE (K)")

    result = ReasoningAgent().find_semantic_target([element], "pause")

    assert result["success"] is True
    assert result["element"] is element


def test_shortcut_suffix_match_requires_interactive_role():
    element = make_element("Pause (k)", role="static")

    result = ReasoningAgent().find_semantic_target([element], "Pause")

    assert result["success"] is False


def test_shortcut_suffix_match_requires_visible_enabled_control():
    element = make_element("Pause (k)", states=["visible", "enabled"])

    result = ReasoningAgent().find_semantic_target([element], "Pause")

    assert result["success"] is False


def test_parenthetical_count_is_not_treated_as_keyboard_shortcut():
    element = make_element("Chapter (3)")

    result = ReasoningAgent().find_semantic_target([element], "Chapter")

    assert result["success"] is False


def test_multiple_shortcut_suffix_matches_are_rejected_as_ambiguous():
    elements = [make_element("Pause (k)"), make_element("Pause (p)")]

    result = ReasoningAgent().find_semantic_target(elements, "Pause")

    assert result["success"] is False
    assert result["ambiguous"] is True
    assert len(result["candidates"]) == 2
