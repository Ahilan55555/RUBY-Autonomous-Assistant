# RUBY — MASTER CAPABILITY CHECKLIST
# Baseline commit: 878eb47
# Created: 2026-10-26
#
# Status:
# [ ] NOT TESTED
# [x] PASS
# [!] FAIL
# [~] PARTIAL
# [B] BLOCKED
# [N] NOT REGISTERED
#
# Groups:
# A = Registered in normal runtime source
# B = Temporary or runtime availability unconfirmed
# C = Internal component / supporting capability

============================================================
A. FILE MANAGEMENT
Implementation: modules/capabilities/file/
Registration: core/register_capabilities.py
============================================================

[ ] F01 - Read file
     Intent: file
     Target: read

[ ] F02 - Create folder
     Intent: file
     Target: create_folder

[ ] F03 - Create file
     Intent: file
     Target: create_file

[ ] F04 - List files
     Intent: file
     Target: list

[ ] F05 - Write to file
     Intent: file
     Target: write

[ ] F06 - Delete folder
     Intent: file
     Target: delete_folder
     Note: Temporary registration / direct-dispatch path;
           normal-runtime availability unconfirmed.


============================================================
B. TERMINAL AND PYTHON
============================================================

[ ] T01 - Print working directory
     Intent: terminal
     Target: pwd

[ ] T02 - List directory contents
     Intent: terminal
     Target: ls

[ ] T03 - Get current username
     Intent: terminal
     Target: whoami

[ ] P01 - Execute Python code
     Intent: python
     Target: run


============================================================
C. BROWSER AUTOMATION
Implementation: modules/capabilities/browser/
Registration: core/bootstrap.py
============================================================

[ ] B01 - Google search (legacy/global registration)
     Intent: google_search
     Target: None

[ ] B02 - Google search through browser
     Intent: browser
     Target: search_google

[ ] B03 - Open URL
     Intent: browser
     Target: open_url

[ ] B04 - Open URL in a new tab
     Intent: browser
     Target: open_url_new_tab

[ ] B05 - Search YouTube
     Intent: browser
     Target: search_youtube

[ ] B06 - Search YouTube in a new tab
     Intent: browser
     Target: search_youtube_new_tab

[ ] B07 - Open a new browser window
     Intent: browser
     Target: open_new_window

[ ] B08 - Ask ChatGPT through the browser
     Intent: browser
     Target: ask_chatgpt

[ ] B09 - Generic new-tab capability
     Implementation: modules/capabilities/browser/new_tab.py
     Target: Unconfirmed
     Note: Base implementation exists; independent registration
           and planner accessibility need verification.

[ ] B10 - Read webpage contents
     Implementation: modules/capabilities/browser/read_page.py
     Target: Unconfirmed
     Note: Registration and dispatch need verification.

[ ] B11 - Browser chat implementation
     Implementation: modules/capabilities/browser/chat.py
     Target: Unconfirmed
     Note: Registration and dispatch need verification.


============================================================
D. SCREEN INTERACTION
Implementation: modules/capabilities/screen/actions.py
Registration: core/bootstrap.py
============================================================

[ ] S01 - Scroll up
     Intent: screen
     Target: scroll
     Query: up

[ ] S02 - Scroll down
     Intent: screen
     Target: scroll
     Query: down

[ ] S03 - Scroll by a numeric amount
     Intent: screen
     Target: scroll
     Query: Numeric value

[ ] S04 - Click text on screen
     Intent: screen
     Target: click_text

[ ] S05 - Double-click text
     Intent: screen
     Target: double_click_text

[ ] S06 - Right-click text
     Intent: screen
     Target: right_click_text

[ ] S07 - Type into a field identified by text
     Intent: screen
     Target: type_at_text
     Query format expected by current implementation:
     "textbox | text to type"


============================================================
E. APPLICATION AND WEBSITE LAUNCHING
Registration source: core/temp_register_capabilities.py
Normal-runtime availability: Unconfirmed
============================================================

[ ] A01 - Open Firefox
     Intent: open_app
     Target: firefox

[ ] A02 - Open Sublime Text
     Intent: open_app
     Target: sublime

[ ] A03 - Open GitHub
     Intent: open_website
     Target: github

[ ] A04 - Open YouTube
     Intent: open_website
     Target: youtube


============================================================
F. MOUSE CONTROLS
Registration source: core/temp_register_capabilities.py
Normal-runtime availability: Unconfirmed
============================================================

[ ] M01 - Move mouse
     Intent: mouse
     Target: move

[ ] M02 - Click coordinates
     Intent: mouse
     Target: click

[ ] M03 - Double-click coordinates
     Intent: mouse
     Target: double_click

[ ] M04 - Right-click coordinates
     Intent: mouse
     Target: right_click


============================================================
G. KEYBOARD CONTROLS
Registration source: core/temp_register_capabilities.py
Normal-runtime availability: Unconfirmed
============================================================

[ ] K01 - Type text directly
     Intent: keyboard
     Target: type

[ ] K02 - Press Enter
     Intent: keyboard
     Target: enter

[ ] K03 - Execute keyboard shortcut
     Intent: keyboard
     Target: hotkey


============================================================
H. WINDOW MANAGEMENT
Registration source: core/temp_register_capabilities.py
Executor: core/intent_executor.py
Normal-runtime availability: Unconfirmed
============================================================

[ ] W01 - Focus a window
     Intent: window
     Target: focus

[ ] W02 - Close a window
     Intent: window
     Target: close

[ ] W03 - Minimize a window
     Intent: window
     Target: minimize

[ ] W04 - Maximize a window
     Intent: window
     Target: maximize

[ ] W05 - List open windows
     Intent: window
     Target: list

[ ] W06 - Get active window
     Intent: window
     Target: active


============================================================
I. PROJECT ANALYSIS
Registration source: core/temp_register_capabilities.py
Normal-runtime availability: Unconfirmed
============================================================

[ ] PR01 - Analyze a project
      Intent: project
      Target: analyze


============================================================
J. SUPPORTING COMPONENTS
These are not all independent user-facing capabilities.
Test them as part of end-to-end actions.
============================================================

[ ] C01 - Runtime initialization
      File: core/bootstrap.py

[ ] C02 - Capability registration
      File: core/register_capabilities.py

[ ] C03 - Capability lookup
      File: core/capability_registry_v2.py

[ ] C04 - Planner selects correct intent and target
      File: modules/agents/llm_planner.py

[ ] C05 - Planner creates correct query and arguments
      File: modules/agents/llm_planner.py

[ ] C06 - Plan validation
      File: core/plan_validator.py

[ ] C07 - Execution dispatch
      File: core/intent_executor.py

[ ] C08 - Pipeline execution
      File: core/pipeline_executor.py

[ ] C09 - Screen perception
      File: modules/perception/manager.py

[ ] C10 - OCR perception
      File: modules/perception/ocr_perception.py

[ ] C11 - Browser observation
      File: modules/perception/browser_observer.py

[ ] C12 - Observation construction
      File: modules/perception/observation_builder.py

[ ] C13 - Semantic target selection
      File: modules/agents/reasoning_agent.py

[ ] C14 - UI interaction
      File: modules/agents/ui_agent.py

[ ] C15 - Keyboard controller
      File: modules/automation/keyboard_controller.py

[ ] C16 - Screen actions
      File: modules/automation/screen_actions.py

[ ] C17 - Browser navigation
      File: modules/agents/browser_navigation_agent.py

[ ] C18 - World-state updates
      File: core/observation.py
      Related: core/world_state.py

[ ] C19 - Execution result reporting
      Files: core/intent_executor.py
             core/pipeline_executor.py

[ ] C20 - Outcome verification
      Verify actual effects rather than trusting a success flag.

[ ] C21 - Error handling
      Ensure failures are propagated and not reported as success.

[ ] C22 - Recovery and retry
      Ensure failed operations are retried only when appropriate.

[ ] C23 - Memory and execution history
      Check that outcomes are recorded correctly.


============================================================
K. CROSS-CAPABILITY REGRESSION TESTS
============================================================

[ ] R01 - Correct capability selected for each request
[ ] R02 - Google search does not become YouTube search
[ ] R03 - File creation does not become file writing
[ ] R04 - Folder creation does not become file creation
[ ] R05 - Typing targets the correct input field
[ ] R06 - Browser actions use the intended browser/window
[ ] R07 - Missing targets produce clear failures
[ ] R08 - Invalid plans are rejected
[ ] R09 - Failed execution is never reported as verified success
[ ] R10 - Empty plans are rejected safely
[ ] R11 - Existing working capabilities remain functional
[ ] R12 - No unrelated user data or files are modified
[ ] R13 - No existing uncommitted changes are lost


============================================================
L. VERSION / COMMIT CHECKLIST
============================================================

Version:
Date:
Starting commit:
Changes made:

Baseline tests:
Relevant tests:
Regression tests:

Capabilities tested:
Capabilities passed:
Capabilities failed:
Capabilities partially working:
Capabilities blocked:

[ ] Existing working tree recorded before edits
[ ] Baseline tests run
[ ] Changes limited to intended fixes
[ ] Relevant tests pass
[ ] Regression tests pass
[ ] Git diff reviewed
[ ] No unrelated changes lost
[ ] Known limitations documented
[ ] Ready to commit

Commit hash:
Commit message:
============================================================