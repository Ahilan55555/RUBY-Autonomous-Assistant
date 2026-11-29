Ruby iterative GUI focus-evidence hotfix

Root cause:
- ObservationBuilder stores input display names in Observation.inputs.
- It preserves the full accessibility records, including role and states, in
  Observation.accessibility_tree.
- BrowserStepVerifier._focused_input previously searched only Observation.inputs
  for dictionaries with a "focused" state. Those values are strings, so focus
  could never be established from a normal BrowserObserver observation.

Install from ~/ruby:
  unzip -o ~/Downloads/iterative_gui_focus_evidence_hotfix.zip -d .
  python iterative_gui_focus_evidence_hotfix/apply_hotfix.py ~/ruby

Validate:
  python -m py_compile modules/agents/iterative_gui.py
  python -m pytest tests/unit/test_iterative_gui_focus_evidence.py tests/unit/test_iterative_gui_click_roles.py tests/unit/test_iterative_gui.py tests/unit/test_goal_execution_controller.py tests/unit/test_iterative_gui_observer.py -q

Then run:
  python3 main.py

Ask Ruby:
  Open YouTube, search for math, and play the first video.

Expected behavior:
- It may proceed to typing only when the post-click accessibility record contains
  an input role and a focused state.
- If focus is not present in accessibility evidence, Ruby still stops as uncertain.
- This patch does not relax identity checks or assume a click succeeded.
