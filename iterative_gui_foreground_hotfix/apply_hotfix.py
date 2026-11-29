from pathlib import Path
from datetime import datetime
import shutil
import sys

OBSERVER_CLASS = r'''

class IterativeGUIObserver:
    """Focus one uniquely verified Firefox window before observing it.

    BrowserObserver currently observes only when Firefox is the foreground
    application. This adapter resolves the unique Firefox window using the
    existing browser identity checks, activates that exact window, and then
    delegates evidence collection to BrowserObserver.
    """

    def __init__(
        self,
        browser=None,
        observer=None,
        activate_window_fn=None,
        settle_seconds=0.25,
    ):
        if browser is None:
            from modules.capabilities.browser.search import BrowserSearchCapability
            browser = BrowserSearchCapability()

        if observer is None:
            from modules.perception.browser_observer import BrowserObserver
            observer = BrowserObserver()

        if activate_window_fn is None:
            from modules.automation.window_controller import activate_window
            activate_window_fn = activate_window

        self.browser = browser
        self.observer = observer
        self.activate_window_fn = activate_window_fn
        self.settle_seconds = max(0.0, float(settle_seconds))

    @staticmethod
    def _failed_observation(reason):
        from core.observation import Observation
        return Observation(
            source="browser",
            success=False,
            uncertainties=[reason],
        )

    def observe(self):
        import time

        # This selector refuses zero or multiple Firefox windows and checks
        # the selected browser document's identity before returning its ID.
        selected = self.browser._get_verified_firefox_title()
        if (
            not isinstance(selected, dict)
            or selected.get("window_id") is None
            or not selected.get("window_title")
        ):
            return self._failed_observation(
                "Could not uniquely identify and verify a Firefox window."
            )

        try:
            activation = self.activate_window_fn(
                selected["window_id"],
                expected_title_fragment="Mozilla Firefox",
            )
        except Exception as exc:
            return self._failed_observation(
                f"Firefox activation failed: {type(exc).__name__}."
            )

        if not isinstance(activation, dict) or activation.get("success") is not True:
            return self._failed_observation(
                "Could not activate the uniquely verified Firefox window."
            )

        time.sleep(self.settle_seconds)

        try:
            observation = self.observer.observe()
        except Exception as exc:
            return self._failed_observation(
                f"Browser observation failed: {type(exc).__name__}."
            )

        if not hasattr(observation, "success"):
            return self._failed_observation(
                "Browser observer returned an invalid observation object."
            )

        # Collection success is not the same as browser identity. Both are
        # required before the controller may plan or execute an interaction.
        if observation.success is not True:
            if hasattr(observation, "add_uncertainty"):
                observation.add_uncertainty(
                    "Browser observation did not collect sufficient evidence."
                )
            return observation

        if getattr(observation, "identity_verified", False) is not True:
            observation.success = False
            if hasattr(observation, "add_uncertainty"):
                observation.add_uncertainty(
                    "Firefox page identity is not verified; GUI action is blocked."
                )
            return observation

        observation.window_id = selected["window_id"]
        return observation
'''


def backup(path: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = path.with_name(path.name + f".before_foreground_observer_fix_{stamp}.bak")
    shutil.copy2(path, backup_path)
    print(f"Backup: {backup_path}")
    return backup_path


def main() -> int:
    root = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else Path.cwd().resolve()
    module_path = root / "modules/agents/iterative_gui.py"
    router_path = root / "core/router.py"
    test_source = Path(__file__).parent / "tests/unit/test_iterative_gui_observer.py"
    test_path = root / "tests/unit/test_iterative_gui_observer.py"

    for path in (module_path, router_path, test_source):
        if not path.exists():
            print(f"Required file missing: {path}")
            return 2

    module = module_path.read_text()
    router = router_path.read_text()

    if "class IterativeGUIObserver:" in module:
        print("IterativeGUIObserver is already installed; no changes made.")
        return 0

    import_anchor = "    should_use_iterative_gui_goal,\n)"
    if import_anchor not in router:
        print("Could not find the iterative_gui import block in core/router.py")
        return 3

    observer_import = "from modules.perception.browser_observer import BrowserObserver\n"
    if observer_import not in router:
        print("Could not find the BrowserObserver router import.")
        return 3

    observer_call = "observer=BrowserObserver(),"
    if observer_call not in router:
        print("Could not find observer=BrowserObserver() in the controller wiring.")
        return 3

    backup(module_path)
    backup(router_path)

    module_path.write_text(module.rstrip() + OBSERVER_CLASS + "\n")

    router = router.replace(
        import_anchor,
        "    should_use_iterative_gui_goal,\n    IterativeGUIObserver,\n)",
        1,
    )
    router = router.replace(observer_import, "", 1)
    router = router.replace(observer_call, "observer=IterativeGUIObserver(),", 1)
    router_path.write_text(router)

    test_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(test_source, test_path)

    print("\nForeground observation hotfix installed.")
    print("The observer now activates only one uniquely verified Firefox window before observing.")
    print("Run the compile and test commands in README.txt.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
