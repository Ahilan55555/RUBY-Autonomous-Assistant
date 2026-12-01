import unittest
from unittest.mock import Mock

from modules.agents.iterative_gui import IterativeGUIObserver


class DummyObservation:
    def __init__(self, success=True, identity_verified=True):
        self.success = success
        self.identity_verified = identity_verified
        self.window_id = None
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
            {"success": True},
            obs,
        )

        result = adapter.observe()

        browser._get_verified_firefox_title.assert_called_once_with()
        activate.assert_called_once_with(
            42,
            expected_title_fragment="Mozilla Firefox",
        )
        browser_observer.observe.assert_called_once_with()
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

    def test_refuses_unverified_browser_identity(self):
        obs = DummyObservation(success=True, identity_verified=False)
        adapter, _, _, _ = self.make_observer(
            {"window_id": 42, "window_title": "YouTube — Mozilla Firefox"},
            {"success": True},
            obs,
        )
        result = adapter.observe()
        self.assertFalse(result.success)
        self.assertTrue(result.uncertainties)


if __name__ == "__main__":
    unittest.main()
