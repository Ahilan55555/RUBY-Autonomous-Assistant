import unittest
from unittest.mock import patch

from modules.perception.manager import PerceptionManager


class TestExpectedBrowserWindowBinding(unittest.TestCase):
    def test_refuses_to_observe_a_different_active_window(self):
        manager = PerceptionManager()

        with (
            patch(
                "modules.perception.manager.find_application",
                return_value=object(),
            ),
            patch(
                "modules.perception.manager.get_active_window_info",
                return_value={
                    "success": True,
                    "window_id": "0x002",
                    "title": "Different Page — Mozilla Firefox",
                },
            ),
            patch("modules.perception.manager.find_browser_frame") as find_frame,
        ):
            result = manager.observe_page_detailed(
                "Firefox",
                expected_window_id="0x001",
            )

        self.assertFalse(result["success"])
        self.assertFalse(result["identity_verified"])
        self.assertIn("expected Firefox window ID", " ".join(result["uncertainties"]))
        find_frame.assert_not_called()


if __name__ == "__main__":
    unittest.main()
