import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

# The test replaces all AT-SPI calls with controlled mocks. On the full Ruby
# checkout, the project's real support modules are imported normally.
import types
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

from modules.perception.manager import PerceptionManager


class TestPerceptionBrowserLocationIntegration(unittest.TestCase):
    def run_observation(self, address_value):
        app = object()
        frame = object()
        document = object()
        active_window = {
            "success": True,
            "window_id": "0x00000123",
            "title": "math - Google Search - Mozilla Firefox",
        }
        selection = {
            "success": True,
            "tab_name": "math - Google Search",
            "document_name": "math - Google Search",
            "document": document,
        }
        with patch("modules.perception.manager.find_application", return_value=app),              patch("modules.perception.manager.get_active_window_info", return_value=active_window),              patch("modules.perception.manager.find_browser_frame", return_value={"success": True, "frame": frame}),              patch("modules.perception.manager.get_browser_url_in_frame", return_value=None),              patch("modules.perception.manager.find_selected_browser_document_in_frame", return_value=selection),              patch("modules.perception.manager.get_document_url", return_value="https://www.google.com/search?q=math&sca_esv=123"),              patch("modules.perception.manager.get_browser_address_bar_value_in_frame", return_value=address_value),              patch("modules.perception.manager.get_ui_elements", return_value=[]),              patch("modules.perception.manager.observe_ocr", return_value=[]),              patch("modules.perception.manager.merge", side_effect=lambda items: list(items)):
            return PerceptionManager().observe_page_detailed("firefox")

    def test_google_search_term_verifies_selected_search_document(self):
        result = self.run_observation("math")
        self.assertTrue(result["success"], result)
        self.assertTrue(result["active_document_found"])
        self.assertTrue(result["identity_verified"], result)
        self.assertEqual(result["location_representation"], "search_term")
        self.assertEqual(result["address_url_source"], "verified_search_term")
        self.assertEqual(
            result["browser_url"],
            "https://www.google.com/search?q=math&sca_esv=123",
        )

    def test_mismatched_google_search_term_remains_unverified(self):
        result = self.run_observation("physics")
        self.assertTrue(result["success"], result)
        self.assertFalse(result["identity_verified"])
        self.assertEqual(result["location_representation"], "search_term")


if __name__ == "__main__":
    unittest.main()
