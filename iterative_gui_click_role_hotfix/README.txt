RUBY ITERATIVE GUI CLICK-ROLE HOTFIX

This addresses the next failure after the foreground observer fix.
The one-step planner accepts a restricted role vocabulary, but browser/LLM
outputs can use equivalent accessibility terms such as searchbox or textbox.
This patch normalizes common aliases to Ruby's internal role tokens and logs
only the received/normalized role plus whether a label exists. It does NOT log
page contents or labels, and it still refuses empty labels or unknown roles.

From ~/ruby:

    unzip -o iterative_gui_click_role_hotfix.zip -d .
    python iterative_gui_click_role_hotfix/apply_hotfix.py ~/ruby

Then run:

    python -m py_compile modules/agents/iterative_gui.py
    python -m pytest \
        tests/unit/test_iterative_gui_click_roles.py \
        tests/unit/test_iterative_gui.py \
        tests/unit/test_goal_execution_controller.py \
        tests/unit/test_iterative_gui_observer.py -q

Expected result: 21 tests pass (5 new click-role tests plus the 16 already
passing tests).

Then run:

    python3 main.py

Test the same request:
    Open YouTube, search for math, and play the first video.

Check for the new log line:
    [Iterative GUI] Click schema: received_role=..., normalized_role=..., label_present=...

If it still stops, send the exact click-schema line and the assistant's error.
Do not weaken the verification gates or guess an empty target label.
