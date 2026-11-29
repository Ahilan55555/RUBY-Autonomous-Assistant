RUBY ITERATIVE GUI PATCH

This patch installs an observe-act-observe browser workflow for GUI goals.
The existing one-shot plan is used only as a routing hint. The goal controller
asks the LLM for one atomic action, executes it, observes the browser again,
and verifies the state transition before continuing.

Install from the Ruby project root (or pass the project root explicitly):

    python /path/to/iterative_gui_patch_bundle/install_patch.py ~/ruby

The installer backs up core/router.py and core/capability_contracts.py before
editing them. It refuses to overwrite an existing modules/agents/iterative_gui.py.

After installation, run:

    python -m py_compile modules/agents/iterative_gui.py core/router.py core/capability_contracts.py
    python -m pytest tests/unit/test_goal_execution_controller.py tests/unit/test_iterative_gui.py -q

Then test with Firefox already open and exactly one identifiable Firefox window:

    Open YouTube, search for math, and play the first video.

The initial version deliberately requires an identifiable, verifiable Firefox
window. It stops with an uncertain result rather than continuing when browser
identity or an action's resulting state cannot be established.
