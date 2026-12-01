Ruby AT-SPI focus-enum correction
=================================

This corrects one remaining mismatch in BrowserStepVerifier._focused_input.
Firefox/PyAtspi may expose focus as:
  <enum ATSPI_STATE_FOCUSED of type Atspi.StateType>

The earlier focus patch only accepted the exact string "focused". This patch
recognizes both representations while still requiring an input role and an
explicit positive focus state. It does not weaken controller verification or
change the click/typing executors.

From the Ruby project root:

  cd ~/ruby
  unzip -o ~/Downloads/iterative_gui_focus_enum_fix.zip -d .
  python iterative_gui_focus_enum_fix/apply_hotfix.py ~/ruby

Then run:

  python -m py_compile modules/agents/iterative_gui.py

  python -m pytest \
      tests/unit/test_iterative_gui_focus_enum.py \
      tests/unit/test_iterative_gui_focus_evidence.py \
      tests/unit/test_iterative_gui_click_roles.py \
      tests/unit/test_iterative_gui.py \
      tests/unit/test_goal_execution_controller.py \
      tests/unit/test_iterative_gui_observer.py -q

Expected result: 34 passed, assuming the previously reported 27-test suite is unchanged.

After tests pass, run:

  python3 main.py

Try the original goal:
  Open YouTube, search for math, and play the first video.

The installer creates a timestamped backup of modules/agents/iterative_gui.py.
