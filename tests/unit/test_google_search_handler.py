from unittest.mock import patch

from core.handlers import handle_google_search
from modules.automation.browser import google_search


def test_legacy_google_handler_removes_for_and_recovers_quoted_phrase():
    args = ["for", '"Boston', "Dynamics", "Atlas", 'robot".']
    expected_result = {"success": True, "url": "https://www.google.com/search?q=..."}

    with patch("core.handlers.log_action"), patch(
        "core.handlers.google_search", return_value=expected_result
    ) as search:
        result = handle_google_search(
            'search google for "Boston Dynamics Atlas robot".', args
        )

    assert search.call_args.args == ("Boston Dynamics Atlas robot",)
    assert result is expected_result


def test_legacy_google_handler_accepts_args_without_for_prefix():
    with patch("core.handlers.log_action"), patch(
        "core.handlers.google_search", return_value={"success": True}
    ) as search:
        result = handle_google_search("search google robotics", ["robotics"])

    search.assert_called_once_with("robotics")
    assert result == {"success": True}


def test_google_search_url_encodes_spaces_and_reserved_characters():
    with patch("modules.automation.browser.open_url", return_value={"success": True}) as opener:
        result = google_search("Boston Dynamics Atlas & robotics")

    opener.assert_called_once_with(
        "https://www.google.com/search?q=Boston+Dynamics+Atlas+%26+robotics"
    )
    assert result == {"success": True}
