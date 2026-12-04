import pytest

from modules.agents.reasoning_agent import ReasoningAgent
from modules.agents.llm_planner import LLMPlanner
from modules.agents import adaptive_planner as adaptive_planner_module


def make_element(name, role="push button", states=None):
    return {
        "name": name,
        "role": role,
        "bounds": {"x": 100, "y": 100, "width": 90, "height": 32},
        "states": states or ["showing", "visible", "enabled"],
    }


def test_pause_matches_accessible_youtube_shortcut_label():
    element = make_element("Pause (k)")
    result = ReasoningAgent().find_semantic_target([element], "Pause")
    assert result["success"] is True
    assert result["element"] is element
    assert result["semantic"] == "literal_text_shortcut_suffix"


def test_exact_accessible_label_has_priority_over_shortcut_variant():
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


def test_shortcut_suffix_requires_interactive_role():
    element = make_element("Pause (k)", role="static")
    result = ReasoningAgent().find_semantic_target([element], "Pause")
    assert result["success"] is False


def test_shortcut_suffix_requires_visible_enabled_control():
    element = make_element("Pause (k)", states=["visible", "enabled"])
    result = ReasoningAgent().find_semantic_target([element], "Pause")
    assert result["success"] is False


def test_parenthetical_number_is_not_stripped_as_shortcut():
    element = make_element("Chapter (3)")
    result = ReasoningAgent().find_semantic_target([element], "Chapter")
    assert result["success"] is False


def test_multiple_shortcut_matches_are_rejected_as_ambiguous():
    elements = [make_element("Pause (k)"), make_element("Pause (p)")]
    result = ReasoningAgent().find_semantic_target(elements, "Pause")
    assert result["success"] is False
    assert result["ambiguous"] is True
    assert len(result["candidates"]) == 2


def test_planner_prompt_explains_accessible_media_controls_are_clickable():
    prompt = LLMPlanner()._build_prompt(
        "Pause the currently playing video.",
        {"active_app": "firefox", "current_website": "youtube.com"},
        [],
    )
    normalized_prompt = " ".join(prompt.split())
    assert "can click a visible, enabled interactive element" in normalized_prompt
    assert "Do NOT mark a request unsupported" in prompt
    assert '"Pause (k)"' in prompt


def test_adaptive_planner_returns_unsupported_status_without_plan_tasks(monkeypatch):
    monkeypatch.setattr(adaptive_planner_module, "get_best_strategies", lambda: [])

    class FakeContextAgent:
        def build_context(self):
            return {
                "situation": {
                    "state": {
                        "active_app": "firefox",
                        "current_website": "youtube.com",
                    }
                }
            }

    class FakeLLM:
        def plan(self, goal, context):
            return {
                "status": "unsupported",
                "message": "Test unsupported status",
            }

    monkeypatch.setattr(adaptive_planner_module, "ContextAgent", FakeContextAgent)
    planner = adaptive_planner_module.AdaptivePlanner()
    planner.llm = FakeLLM()

    result = planner.recover("Pause the currently playing video.")
    assert result == {
        "status": "unsupported",
        "message": "Test unsupported status",
    }
