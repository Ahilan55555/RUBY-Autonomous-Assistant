import sys
import types
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

# The method under test does not call desktop APIs. Use import shims only
# for reduced source fixtures; real Ruby checkouts use their installed modules.
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
try:
    import pyatspi as _pyatspi  # noqa: F401
except Exception:
    sys.modules.setdefault("pyatspi", SimpleNamespace())

def ensure_fixture_module(module_name, relative_path, **attributes):
    if (PROJECT_ROOT / relative_path).is_file() or module_name in sys.modules:
        return
    module = types.ModuleType(module_name)
    for key, value in attributes.items():
        setattr(module, key, value)
    sys.modules[module_name] = module

ensure_fixture_module(
    "modules.automation.window_controller",
    "modules/automation/window_controller.py",
    activate_window=lambda *_args, **_kwargs: {"success": False},
    find_window_by_exact_title=lambda title: {"success": True, "window_id": "0x00000123", "title": title},
    get_active_window_info=lambda: {"success": False},
    list_windows=lambda: [],
    normalize_window_id=lambda value: int(str(value), 0),
)
ensure_fixture_module(
    "modules.perception.ui_element", "modules/perception/ui_element.py",
    create_ui_element=lambda **kwargs: kwargs,
)
ensure_fixture_module(
    "modules.perception.ocr_perception", "modules/perception/ocr_perception.py",
    observe=lambda **_kwargs: [],
)
ensure_fixture_module(
    "modules.perception.fusion", "modules/perception/fusion.py",
    merge=lambda items: list(items),
)

try:
    import gi as _gi
    _gi.require_version("Atspi", "2.0")
    from gi.repository import Atspi as _Atspi  # noqa: F401
except Exception:
    if "gi" not in sys.modules:
        gi_module = types.ModuleType("gi")
        gi_module.__path__ = []
        gi_module.require_version = lambda *_args, **_kwargs: None
        gi_repository = types.ModuleType("gi.repository")
        gi_repository.Atspi = SimpleNamespace()
        gi_module.repository = gi_repository
        sys.modules["gi"] = gi_module
        sys.modules["gi.repository"] = gi_repository

from modules.automation.browser_tabs import BrowserTabController


class TestBrowserTabLocationIntegration(unittest.TestCase):
    def setUp(self):
        self.controller = BrowserTabController()
        self.controller._get_application = Mock(return_value=object())

    def inspect_with_values(self, address_value, document_url):
        frame = object()
        document = object()
        selection = {
            "success": True,
            "tab_name": "math - Google Search",
            "document_name": "math - Google Search",
            "document": document,
        }
        with patch(
            "modules.automation.browser_tabs.find_browser_frame",
            return_value={"success": True, "frame": frame},
        ), patch(
            "modules.automation.browser_tabs.find_selected_browser_document_in_frame",
            return_value=selection,
        ), patch(
            "modules.automation.browser_tabs.get_browser_url_in_frame",
            return_value=None,
        ), patch(
            "modules.automation.browser_tabs.get_browser_address_bar_value_in_frame",
            return_value=address_value,
        ), patch(
            "modules.automation.browser_tabs.get_document_url",
            return_value=document_url,
        ):
            return self.controller.inspect_window("Google - Mozilla Firefox")

    def test_google_search_term_verifies_selected_search_document(self):
        result = self.inspect_with_values(
            "math", "https://www.google.com/search?q=math&sca_esv=123"
        )
        self.assertTrue(result["identity_verified"], result)
        self.assertEqual(result["location_representation"], "search_term")
        self.assertEqual(result["address_url_source"], "verified_search_term")

    def test_mismatched_google_search_term_does_not_verify_document(self):
        result = self.inspect_with_values(
            "physics", "https://www.google.com/search?q=math"
        )
        self.assertFalse(result["identity_verified"])
        self.assertEqual(result["location_representation"], "search_term")


if __name__ == "__main__":
    unittest.main()
