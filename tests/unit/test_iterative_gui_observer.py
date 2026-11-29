import unittest
from unittest.mock import Mock, patch

from core.observation import Observation
from modules.agents.iterative_gui import IterativeGUIExecutor, IterativeGUIObserver
from modules.perception.browser_observer import BrowserObserver


class DummyObservation:
    def __init__(
        self,
        success=True,
        identity_verified=True,
        window_id=42,
        navigation_context_verified=False,
    ):
        self.success = success
        self.identity_verified = identity_verified
        self.navigation_context_verified = navigation_context_verified
        self.window_id = window_id
        self.uncertainties = []

    def add_uncertainty(self, message):
        self.uncertainties.append(message)


class TestIterativeGUIObserver(unittest.TestCase):
    def make_observer(self, selected, activation, observation):
        browser = Mock()
        browser._get_verified_firefox_title.return_value = selected
        browser_observer = Mock()
        browser_observer.observe.return_value = observation
        activate = Mock(return_value=activation)
        adapter = IterativeGUIObserver(
            browser=browser,
            observer=browser_observer,
            activate_window_fn=activate,
            settle_seconds=0,
        )
        return adapter, browser, browser_observer, activate

    def test_activates_unique_verified_firefox_before_observing(self):
        obs = DummyObservation()
        adapter, browser, browser_observer, activate = self.make_observer(
            {"window_id": 42, "window_title": "YouTube — Mozilla Firefox"},
            {"success": True, "window_id": 42},
            obs,
        )

        result = adapter.observe()

        browser._get_verified_firefox_title.assert_called_once_with()
        activate.assert_called_once_with(
            "0x2a",
            expected_title_fragment="Mozilla Firefox",
        )
        browser_observer.observe.assert_called_once_with(expected_window_id=42)
        self.assertIs(result, obs)
        self.assertEqual(result.window_id, 42)

    def test_refuses_when_firefox_is_missing_or_ambiguous(self):
        adapter, _, browser_observer, activate = self.make_observer(
            None, {"success": True}, DummyObservation()
        )
        result = adapter.observe()
        self.assertFalse(result.success)
        activate.assert_not_called()
        browser_observer.observe.assert_not_called()

    def test_refuses_to_observe_after_activation_failure(self):
        adapter, _, browser_observer, activate = self.make_observer(
            {"window_id": 42, "window_title": "YouTube — Mozilla Firefox"},
            {"success": False},
            DummyObservation(),
        )
        result = adapter.observe()
        self.assertFalse(result.success)
        browser_observer.observe.assert_not_called()

    def test_accepts_verified_internal_start_page_as_navigation_context_only(self):
        obs = DummyObservation(
            success=True,
            identity_verified=False,
            navigation_context_verified=True,
            window_id=42,
        )
        adapter, _, _, _ = self.make_observer(
            {"window_id": 42, "window_title": "New Tab — Mozilla Firefox"},
            {"success": True, "window_id": 42},
            obs,
        )

        result = adapter.observe()

        self.assertIs(result, obs)
        self.assertTrue(result.success)
        self.assertFalse(result.identity_verified)
        self.assertTrue(result.navigation_context_verified)

    def test_refuses_unverified_browser_identity(self):
        obs = DummyObservation(success=True, identity_verified=False)
        adapter, _, _, _ = self.make_observer(
            {"window_id": 42, "window_title": "YouTube — Mozilla Firefox"},
            {"success": True, "window_id": 42},
            obs,
        )
        result = adapter.observe()
        self.assertFalse(result.success)
        self.assertTrue(result.uncertainties)


    def test_retries_transient_identity_failure_for_same_window(self):
        first = DummyObservation(success=True, identity_verified=False, window_id=42)
        second = DummyObservation(success=True, identity_verified=True, window_id=42)
        browser = Mock()
        browser._get_verified_firefox_title.return_value = {
            "window_id": 42,
            "window_title": "Search — Mozilla Firefox",
        }
        browser_observer = Mock()
        browser_observer.observe.side_effect = [first, second]
        activate = Mock(return_value={"success": True, "window_id": 42})
        adapter = IterativeGUIObserver(
            browser=browser,
            observer=browser_observer,
            activate_window_fn=activate,
            settle_seconds=0,
            max_observation_attempts=2,
        )

        result = adapter.observe()

        self.assertIs(result, second)
        self.assertTrue(result.success)
        self.assertEqual(result.window_id, 42)
        self.assertEqual(browser_observer.observe.call_count, 2)
        self.assertEqual(activate.call_count, 2)
        browser_observer.observe.assert_any_call(expected_window_id=42)

    def test_rejects_observation_from_a_different_firefox_window(self):
        wrong_window = DummyObservation(
            success=True,
            identity_verified=True,
            window_id=99,
        )
        adapter, _, browser_observer, activate = self.make_observer(
            {"window_id": 42, "window_title": "Search — Mozilla Firefox"},
            {"success": True, "window_id": 42},
            wrong_window,
        )
        adapter.max_observation_attempts = 1

        result = adapter.observe()

        self.assertFalse(result.success)
        self.assertIn("window ID", " ".join(result.uncertainties))
        browser_observer.observe.assert_called_once_with(expected_window_id=42)
        activate.assert_called_once()

    def test_browser_observer_forwards_and_preserves_expected_window_id(self):
        observer = BrowserObserver.__new__(BrowserObserver)
        observer.perception = Mock()
        observer.builder = Mock()

        detailed_element = {
            "role": "text",
            "name": "Page content",
            "states": ["showing", "visible"],
        }
        observation = Observation(source="browser", success=True)
        observation.visible_text = ["Page content"]
        observation.accessibility_tree = [detailed_element]
        observer.builder.build.return_value = observation
        observer.perception.observe_page_detailed.return_value = {
            "success": True,
            "elements": [detailed_element],
            "accessibility_elements": [detailed_element],
            "ocr_elements": [],
            "uncertainties": [],
            "selected_tab": "Search",
            "document_name": "Search results",
            "identity_verified": False,
            "identity_verification_reason": "Internal Firefox page is not a verified website.",
            "navigation_context_verified": True,
            "navigation_context_reason": "Internal start page matches the address bar.",
            "ocr_attempted": False,
            "ocr_succeeded": False,
            "browser_url": "https://www.google.com/",
            "window_title": "Google — Mozilla Firefox",
            "window_id": "0x2a",
        }

        result = observer.observe(expected_window_id=42)

        observer.perception.observe_page_detailed.assert_called_once_with(
            "firefox",
            expected_window_id=42,
        )
        self.assertEqual(result.window_id, "0x2a")
        self.assertFalse(result.identity_verified)
        self.assertTrue(result.navigation_context_verified)
        self.assertEqual(
            result.navigation_context_reason,
            "Internal start page matches the address bar.",
        )

    def test_goal_keeps_the_first_successful_window_bound(self):
        browser = Mock()
        browser._get_verified_firefox_title.side_effect = [
            {"window_id": 42, "window_title": "First — Mozilla Firefox"},
            {"window_id": 42, "window_title": "New Page — Mozilla Firefox"},
        ]
        first = DummyObservation(success=True, identity_verified=True, window_id=42)
        second = DummyObservation(success=True, identity_verified=True, window_id=42)
        browser_observer = Mock()
        browser_observer.observe.side_effect = [first, second]
        activate = Mock(return_value={"success": True, "window_id": 42})
        adapter = IterativeGUIObserver(
            browser=browser,
            observer=browser_observer,
            activate_window_fn=activate,
            settle_seconds=0,
        )

        self.assertIs(adapter.observe(), first)
        self.assertIs(adapter.observe(), second)
        browser._get_verified_firefox_title.assert_has_calls([
            unittest.mock.call(),
            unittest.mock.call(expected_window_id=42),
        ])
        self.assertEqual(browser_observer.observe.call_count, 2)

    def test_executor_reobserves_only_the_expected_window(self):
        executor = IterativeGUIExecutor.__new__(IterativeGUIExecutor)
        executor.perception = Mock()
        executor.perception.observe_page_detailed.return_value = {
            "success": True,
            "identity_verified": True,
            "window_id": "0x2a",
        }

        with patch(
            "modules.automation.window_controller.activate_window",
            return_value={"success": True, "window_id": "42"},
        ) as activate:
            result = executor._verified_page(42)

        self.assertTrue(result["identity_verified"])
        activate.assert_called_once_with(
            "0x2a",
            expected_title_fragment="Mozilla Firefox",
        )
        executor.perception.observe_page_detailed.assert_called_once_with(
            "Firefox",
            expected_window_id=42,
        )

    def test_executor_rejects_internal_navigation_context_for_page_interaction(self):
        executor = IterativeGUIExecutor.__new__(IterativeGUIExecutor)
        executor.perception = Mock()
        executor.perception.observe_page_detailed.return_value = {
            "success": True,
            "identity_verified": False,
            "navigation_context_verified": True,
            "window_id": "0x2a",
        }

        with patch(
            "modules.automation.window_controller.activate_window",
            return_value={"success": True, "window_id": "42"},
        ):
            result = executor._verified_page(42)

        self.assertIsNone(result)

    def test_executor_rejects_a_different_window_after_observation(self):
        executor = IterativeGUIExecutor.__new__(IterativeGUIExecutor)
        executor.perception = Mock()
        executor.perception.observe_page_detailed.return_value = {
            "success": True,
            "identity_verified": True,
            "window_id": "0x2b",
        }

        with patch(
            "modules.automation.window_controller.activate_window",
            return_value={"success": True, "window_id": "42"},
        ):
            result = executor._verified_page(42)

        self.assertIsNone(result)

if __name__ == "__main__":
    unittest.main()
