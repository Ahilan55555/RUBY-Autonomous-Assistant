Ruby iterative GUI foreground-observation hotfix

Purpose:
The initial iterative-controller observation currently fails if the terminal
is the foreground window, even when exactly one verifiable Firefox window is
open. This hotfix wraps BrowserObserver with a safe adapter that selects the
unique verified Firefox window, activates it, then observes it.

Install from the extracted folder:
    python apply_hotfix.py ~/ruby

From ~/ruby, run:
    python -m py_compile modules/agents/iterative_gui.py core/router.py
    python -m pytest tests/unit/test_iterative_gui_observer.py tests/unit/test_iterative_gui.py tests/unit/test_goal_execution_controller.py -q

Then run:
    python3 main.py

The workflow must still stop if Firefox is absent, multiple Firefox windows
are ambiguous, activation fails, or browser identity cannot be verified.
