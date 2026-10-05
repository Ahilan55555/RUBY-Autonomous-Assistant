1. FILE: main.py
PATH: main.py

IMPORTS:

asyncio
→ Python standard library

event_bus_worker, subscribe
→ core/event_bus.py

handle_command
→ core/router.py

system_monitor
→ core/monitor.py

event_worker
→ core/event_queue.py

MonitorAgent
→ modules/agents/monitor_agent.py

GoalRetryAgent
→ modules/agents/goal_retry_agent.py

initialize_runtime, shutdown_runtime
→ core/bootstrap.py

core.register_capabilities
→ core/register_capabilities.py

warmup_models
→ modules/llm/warmup.py

1
***

2. FILE: bootstrap.py
PATH: core/bootstrap.py

IMPORTS:

importlib
→ Python standard library

os
→ Python standard library

asyncio
→ Python standard library

load_memory
→ modules/memory/long_term_memory.py

register_plugin
→ core/lifecycle_manager.py

set_plugin_state
→ core/lifecycle_manager.py

register_capability
→ core/capability_registry_v2.py

BrowserSearchCapability
→ modules/capabilities/browser/search.py

BrowserOpenURLCapability
→ modules/capabilities/browser/open_url.py

ScreenCapability
→ modules/capabilities/screen/actions.py

2
***

3. FILE: router.py
PATH: core/router.py

IMPORTS:

log_action
→ core/logger.py

log_error
→ core/logger.py

parse_command
→ core/parser.py

save_command
→ modules/memory/session_memory.py

event_queue
→ core/event_queue.py

store_experience
→ modules/memory/experience_manager.py

handle_create_folder
→ core/handlers.py

handle_delete_folder
→ core/handlers.py

handle_google_search
→ core/handlers.py

handle_terminal_command
→ core/handlers.py

handle_history
→ core/handlers.py

handle_open_last_folder
→ core/handlers.py

handle_reminder
→ core/handlers.py

ConversationManager
→ core/conversation_manager.py

open_firefox
→ modules/automation/apps.py

open_sublime
→ modules/automation/apps.py

open_youtube
→ modules/automation/browser.py

open_github
→ modules/automation/browser.py

create_file
→ modules/actions/file_actions.py

open_file
→ modules/actions/file_actions.py

list_files
→ modules/automation/files.py

AdaptivePlanner
→ modules/agents/adaptive_planner.py

execute_intent
→ core/intent_executor.py

ResponseAgent
→ modules/agents/response_agent.py

ChatAgent
→ modules/agents/chat_agent.py

speak
→ modules/voice/tts.py

open_terminal
→ modules/actions/desktop_actions.py

open_chatgpt
→ modules/actions/desktop_actions.py

handle_create_file
→ core/file_handlers.py

handle_open_file
→ core/file_handlers.py

handle_read_file
→ core/file_handlers.py

handle_run_python
→ core/code_handlers.py

time
→ Python standard library

threading
→ Python standard library


3
***

4. FILE: parser.py
PATH: core/parser.py

IMPORTS:

re
→ Python standard library

get_grammars
→ core/grammar_registry.py
4
***

5. FILE: grammar_registry.py
PATH: core/grammar_registry.py

IMPORTS:

NONE

5
***

6. FILE: handlers.py
PATH: core/handlers.py

IMPORTS:

log_action
→ core/logger.py

get_history
→ modules/memory/session_memory.py

update_context
→ modules/memory/context_manager.py

get_context
→ modules/memory/context_manager.py

reminder_task
→ core/scheduler.py

asyncio
→ Python standard library

register_grammar
→ core/grammar_registry.py

run_terminal_command
→ modules/automation/terminal.py

create_folder
→ modules/automation/files.py

delete_folder
→ modules/automation/files.py

google_search
→ modules/automation/browser.py

6
***

7. FILE: session_memory.py
PATH: modules/memory/session_memory.py

IMPORTS:

json
→ Python standard library
7
***

8. FILE: context_manager.py
PATH: modules/memory/context_manager.py

IMPORTS:

json
→ Python standard library

8
***

9. FILE: scheduler.py
PATH: core/scheduler.py

IMPORTS:

asyncio
→ Python standard library

emit
→ core/event_bus.py

9
***

10. FILE: terminal.py
PATH: modules/automation/terminal.py

IMPORTS:

subprocess
→ Python standard library

10
***

11. FILE: files.py
PATH: modules/automation/files.py

IMPORTS:

Path
→ Python standard library

11
***

12. FILE: browser.py
PATH: modules/automation/browser.py

IMPORTS:

YOUTUBE_URL
→ configs/settings.py

GITHUB_URL
→ configs/settings.py

open_url
→ modules/skills/open_url.py
12
***

13. FILE: open_url.py
PATH: modules/skills/open_url.py

IMPORTS:

webbrowser
→ Python standard library
13
***

14. FILE: settings.py
PATH: configs/settings.py

IMPORTS:

NONE
14
***

15. FILE: file_actions.py
PATH: modules/actions/file_actions.py

IMPORTS:

os
→ Python standard library

subprocess
→ Python standard library
15
***

16. FILE: file_handlers.py
PATH: core/file_handlers.py

IMPORTS:

create_file
→ modules/actions/file_actions.py

create_folder
→ modules/actions/file_actions.py

open_file
→ modules/actions/file_actions.py

read_file
→ modules/actions/file_actions.py
16
***

17. FILE: code_handlers.py
PATH: core/code_handlers.py

IMPORTS:

run_python_file
→ modules/actions/code_actions.py

17
***

18. FILE: code_actions.py
PATH: modules/actions/code_actions.py

IMPORTS:

subprocess
→ Python standard library
18
***

19. FILE: apps.py
PATH: modules/automation/apps.py

IMPORTS:

subprocess
→ Python standard library

time
→ Python standard library
19
***

20. FILE: conversation_manager.py
PATH: core/conversation_manager.py

IMPORTS:

NONE

20
***

21. FILE: adaptive_planner.py
PATH: modules/agents/adaptive_planner.py

IMPORTS:

Task
→ core/schemas/task_schema.py

Plan
→ core/schemas/plan_schema.py

LLMPlanner
→ modules/agents/llm_planner.py

get_best_strategies
→ modules/memory/strategy_memory.py

ContextAgent
→ modules/agents/context_agent.py

PlannerValidator
→ modules/agents/planner_validator.py

time
→ Python standard library
21
***

22. FILE: intent_executor.py
PATH: core/intent_executor.py

IMPORTS:

open_firefox
→ modules/automation/apps.py

open_sublime
→ modules/automation/apps.py

record_strategy
→ modules/memory/strategy_memory.py

record_execution
→ modules/memory/execution_history.py

open_github
→ modules/automation/browser.py

open_youtube
→ modules/automation/browser.py

create_file
→ modules/actions/file_actions.py

update_state
→ core/world_state.py

time
→ Python standard library

record_execution_time
→ core/telemetry.py

run_terminal_command
→ modules/automation/terminal.py

create_folder
→ modules/automation/files.py

list_files
→ modules/automation/files.py

delete_folder
→ modules/automation/files.py

read_file
→ modules/automation/files.py

write_file
→ modules/automation/files.py

create_file
→ modules/automation/files.py

run_python_file
→ modules/automation/python_runner.py

ProjectUnderstandingAgent
→ modules/agents/project_understanding_agent.py

ResearchAgent
→ modules/agents/research_agent.py

move_mouse
→ modules/automation/mouse_controller.py

left_click
→ modules/automation/mouse_controller.py

type_text
→ modules/automation/keyboard_controller.py

press_key
→ modules/automation/keyboard_controller.py

hotkey
→ modules/automation/keyboard_controller.py

click_text
→ modules/automation/screen_actions.py

type_at_text
→ modules/automation/screen_actions.py

double_click_text
→ modules/automation/screen_actions.py

right_click_text
→ modules/automation/screen_actions.py

focus_window
→ modules/automation/window_controller.py

close_window
→ modules/automation/window_controller.py

minimize_window
→ modules/automation/window_controller.py

maximize_window
→ modules/automation/window_controller.py

list_windows
→ modules/automation/window_controller.py

get_active_window
→ modules/automation/window_controller.py

BrowserAgent
→ modules/agents/browser_agent.py

has_capability
→ core/capability_registry_v2.py

get_capability
→ core/capability_registry_v2.py

planner_capabilities
→ core/capability_registry_v2.py

PipelineExecutor
→ core/pipeline_executor.py

Mission
→ core/mission.py

traceback
→ Python standard library

is_dataclass
→ Python standard library

asdict
→ Python standard library

22
***

23. FILE: response_agent.py
PATH: modules/agents/response_agent.py

IMPORTS:

No imports.
23
***

24. FILE: chat_agent.py
PATH: modules/agents/chat_agent.py

IMPORTS:

ask_chat
→ modules/llm/chat_client.py

MemoryManager
→ modules/memory/memory_manager.py

time
→ Python standard library
24
***

25. FILE: tts.py
PATH: modules/voice/tts.py

IMPORTS:

PiperVoice
→ piper

wave
→ Python standard library

subprocess
→ Python standard library

time
→ Python standard library

state
→ modules/voice/state.py
25
***

26. FILE: desktop_actions.py
PATH: modules/actions/desktop_actions.py

IMPORTS:

subprocess
→ Python standard library
26
***

27. FILE: action_executor.py
PATH: core/action_executor.py

IMPORTS:

create_python_project
→ modules/actions/project_actions.py

open_github
→ modules/actions/desktop_actions.py
27
***

28. FILE: project_actions.py
PATH: modules/actions/project_actions.py

IMPORTS:

os
→ Python standard library
28
***

29. FILE: ollama_client.py
PATH: modules/llm/ollama_client.py

IMPORTS:

requests
→ Python external package

time
→ Python standard library
29
***

30. FILE: chat_client.py
PATH: modules/llm/chat_client.py

IMPORTS:

requests
→ Python external package

ASSISTANT_NAME
→ modules/configs/personality.py

PERSONALITY
→ modules/configs/personality.py

time
→ Python standard library

30
***

31. FILE: memory_manager.py
PATH: modules/memory/memory_manager.py

IMPORTS:

ChatMemory
→ modules/memory/chat_memory.py

ChatSummary
→ modules/memory/chat_summary.py

UserMemory
→ modules/memory/user_memory.py

ProjectMemory
→ modules/memory/project_memory.py

31
***

32. FILE: chat_memory.py
PATH: modules/memory/chat_memory.py

IMPORTS:

JsonMemory
→ modules/memory/json_memory.py

32
***

33. FILE: json_memory.py
PATH: modules/memory/json_memory.py

IMPORTS:

json
→ Python standard library

os
→ Python standard library

33
***

34. FILE: chat_summary.py
PATH: modules/memory/chat_summary.py

IMPORTS:

JsonMemory
→ modules/memory/json_memory.py

34
***

35. FILE: user_memory.py
PATH: modules/memory/user_memory.py

IMPORTS:

JsonMemory
→ modules/memory/json_memory.py

35
***

36. FILE: project_memory.py
PATH: modules/memory/project_memory.py

IMPORTS:

JsonMemory
→ modules/memory/json_memory.py

36
***

37. FILE: llm_planner.py
PATH: modules/agents/llm_planner.py

IMPORTS:

json
→ Python standard library

time
→ Python standard library

ask_llm
→ modules/llm/ollama_client.py

Task
→ core/schemas/task_schema.py

Plan
→ core/schemas/plan_schema.py

planner_capabilities
→ core/capability_registry_v2.py

has_capability
→ core/capability_registry_v2.py

ContextAgent
→ modules/agents/context_agent.py
37
***

38. FILE: context_agent.py
PATH: modules/agents/context_agent.py

IMPORTS:

SituationAgent
→ modules/agents/situation_agent.py

ScreenAwarenessAgent
→ modules/agents/screen_awareness_agent.py
38
***

39. FILE: situation_agent.py
PATH: modules/agents/situation_agent.py

IMPORTS:

get_state
→ core/world_state.py

get_focus
→ core/focus_state.py

39
***

40. FILE: screen_awareness_agent.py
PATH: modules/agents/screen_awareness_agent.py

IMPORTS:

capture_screen
→ modules/vision/screen_capture.py

analyze_screen
→ modules/vision/screen_analyzer.py

40
***

41. FILE: screen_capture.py
PATH: modules/vision/screen_capture.py

IMPORTS:

mss
→ Python package / external library
41
***

42. FILE: screen_analyzer.py
PATH: modules/vision/screen_analyzer.py

IMPORTS:

read_text
→ modules/vision/ocr_reader.py

42
***

43. FILE: ocr_reader.py
PATH: modules/vision/ocr_reader.py

IMPORTS:

Image
→ PIL

pytesseract
→ Python package / external library

43
***

44. FILE: plan_schema.py
PATH: core/schemas/plan_schema.py

IMPORTS:

dataclass
→ Python standard library

List
→ Python standard library

Task
→ core/schemas/task_schema.py
44
***

45. FILE: task_schema.py
PATH: core/schemas/task_schema.py

IMPORTS:

dataclass
→ Python standard library
45
***

46. FILE: capability_registry_v2.py
PATH: core/capability_registry_v2.py

IMPORTS:

No imports.

46
***

47. FILE: search.py
PATH: modules/capabilities/browser/search.py

IMPORTS:

Plan
→ core/plan.py

TaskBuilder
→ core/task_builder.py

time
→ Python standard library

UIAgent
→ modules/agents/ui_agent.py

Capability
→ modules/capabilities/base.py

BrowserObserver
→ modules/perception/browser_observer.py

BrowserInterpreter
→ modules/interpreters/browser.py

DecisionEngine
→ modules/agents/decision_engine.py

BrowserNavigationAgent
→ modules/agents/browser_navigation_agent.py

47
***

48. FILE: plan.py
PATH: core/plan.py

IMPORTS:

Task
→ core/task.py

48
***

49. FILE: task.py
PATH: core/task.py

IMPORTS:

None

49
***

50. FILE: task_builder.py
PATH: core/task_builder.py

IMPORTS:

Task
→ core/task.py

ActionBuilder
→ core/action_builder.py

50
***

51. FILE: action_builder.py
PATH: core/action_builder.py

IMPORTS:

Action
→ core/action.py

ActionQueue
→ core/action_queue.py

51
***

52. FILE: action.py
PATH: core/action.py

IMPORTS:

None
52
***

53. FILE: action_queue.py
PATH: core/action_queue.py

IMPORTS:

None

53
***

54. FILE: base.py
PATH: modules/capabilities/base.py

IMPORTS:

None

54
***

55. FILE: browser_navigation_agent.py
PATH: modules/agents/browser_navigation_agent.py

IMPORTS:

open_firefox
→ modules/automation/apps.py

update_state
→ core/world_state.py

subprocess
→ Python standard library

pyautogui
→ Python external package

time
→ Python standard library

55
***

56. FILE: world_state.py
PATH: core/world_state.py

IMPORTS:

json
→ Python standard library

os
→ Python standard library

is_dataclass
→ Python standard library

asdict
→ Python standard library

56
***

57. FILE: focus_state.py
PATH: core/focus_state.py

IMPORTS:

None

57
***

58. FILE: ui_agent.py
PATH: modules/agents/ui_agent.py

IMPORTS:

move_mouse
→ modules/automation/mouse_controller.py

left_click
→ modules/automation/mouse_controller.py

right_click
→ modules/automation/mouse_controller.py

double_click
→ modules/automation/mouse_controller.py

scroll
→ modules/automation/mouse_controller.py

type_text
→ modules/automation/keyboard_controller.py

press_key
→ modules/automation/keyboard_controller.py

keyboard_hotkey
→ modules/automation/keyboard_controller.py

time
→ Python standard library

PerceptionManager
→ modules/perception/manager.py

ReasoningAgent
→ modules/agents/reasoning_agent.py

58
***

59. FILE: manager.py
PATH: modules/perception/manager.py

IMPORTS:

get_ui_elements
→ modules/automation/accessibility.py

find_application
→ modules/automation/accessibility.py

find_active_document
→ modules/automation/accessibility.py

create_ui_element
→ modules/perception/ui_element.py

observe_ocr
→ modules/perception/ocr_perception.py

merge
→ modules/perception/fusion.py

59
***

60. FILE: accessibility.py
PATH: modules/automation/accessibility.py

IMPORTS:

pyatspi
→ External Python package

60
***

61. FILE: ui_element.py
PATH: modules/perception/ui_element.py

IMPORTS:

None
61
***

62. FILE: ocr_perception.py
PATH: modules/perception/ocr_perception.py

IMPORTS:

capture_window_by_id
→ modules/vision/window_capture.py

get_application_window_id
→ modules/automation/window_controller.py

read_screen_boxes
→ modules/vision/ocr.py

create_ui_element
→ modules/perception/ui_element.py

62
***

63. FILE: fusion.py
PATH: modules/perception/fusion.py

IMPORTS:

None
63
***

64. FILE: window_capture.py
PATH: modules/vision/window_capture.py

IMPORTS:

Image
→ PIL (Python Imaging Library)

capture_screen
→ modules/vision/screen_capture.py

get_window_rect
→ modules/automation/window_controller.py

get_active_window_id
→ modules/automation/window_controller.py

get_window_rect_by_id
→ modules/automation/window_controller.py

64
***

65. FILE: window_controller.py
PATH: modules/automation/window_controller.py

IMPORTS:

subprocess
→ Python standard library
65
***

66. FILE: ocr.py
PATH: modules/vision/ocr.py

IMPORTS:

cv2
→ External Python package (OpenCV)

pytesseract
→ External Python package
66
***

67. FILE: image_info.py
PATH: modules/vision/image_info.py

IMPORTS:

Image
→ PIL / Pillow (`PIL`)

67
***

68. FILE: click_text.py
PATH: modules/vision/click_text.py

IMPORTS:

find_text
→ modules/vision/text_locator.py

move_mouse
→ modules/automation/mouse_controller.py

left_click
→ modules/automation/mouse_controller.py

68
***

69. FILE: fast_click_text.py
PATH: modules/vision/fast_click_text.py

IMPORTS:

crop_region
→ modules/vision/region_locator.py

click_text
→ modules/vision/click_text.py

69
***

70. FILE: region_locator.py
PATH: modules/vision/region_locator.py

IMPORTS:

Image
→ PIL / Pillow (`PIL`)

70
***

71. FILE: text_locator.py
PATH: modules/vision/text_locator.py

IMPORTS:

Image
→ PIL / Pillow (`PIL`)

pytesseract
→ External Python package

time
→ Python standard library

71
***

72. FILE: vision_agent.py
PATH: modules/vision/vision_agent.py

IMPORTS:

capture_screen
→ modules/vision/screen_capture.py

analyze_screen
→ modules/vision/screen_analyzer.py
72
***

73. FILE: window_analyzer.py
PATH: modules/vision/window_analyzer.py

IMPORTS:

None
→ No imports; uses only Python built-in string operations and lists.

73
***

74. FILE: window_context.py
PATH: modules/vision/window_context.py

IMPORTS:

subprocess
→ Python standard library

74
***

75. FILE: window_observer.py
PATH: modules/vision/window_observer.py

IMPORTS:

capture_window
→ modules/vision/window_capture.py

capture_active_window
→ modules/vision/window_capture.py

capture_window_by_id
→ modules/vision/window_capture.py

get_visible_texts
→ modules/vision/ocr.py

read_screen_text
→ modules/vision/ocr.py

read_screen_boxes
→ modules/vision/ocr.py

75
***

76. FILE: logger.py
PATH: core/logger.py

IMPORTS:
datetime
→ Python standard library

LOG_FILE
→ configs/settings.py

76
***

77. FILE: event_bus.py
PATH: core/event_bus.py

IMPORTS:
asyncio
→ Python standard library
77
***

78. FILE: event_queue.py
PATH: core/event_queue.py

IMPORTS:
asyncio
→ Python standard library

78
***

79. FILE: lifecycle_manager.py
PATH: core/lifecycle_manager.py

IMPORTS:
None
79
***

80. FILE: register_capabilities.py
PATH: core/register_capabilities.py

IMPORTS:
register_capability
→ core/capability_registry.py

capabilities
→ core/capability_registry.py

80
***

81. FILE: monitor.py
PATH: core/monitor.py

IMPORTS:
asyncio
→ Python standard library

81
***

82. FILE: monitor_agent.py
PATH: modules/agents/monitor_agent.py

IMPORTS:
BaseAgent
→ modules/agents/base_agent.py

82
***

83. FILE: goal_retry_agent.py
PATH: modules/agents/goal_retry_agent.py

IMPORTS:
asyncio
→ Python standard library

get_active_goals
→ core/goal_manager.py

BaseAgent
→ modules/agents/base_agent.py

83
***

84. FILE: reasoning_agent.py
PATH: modules/agents/reasoning_agent.py

IMPORTS:

No imports.
→ This file does not import any Python standard-library modules or project modules.

84
***

85. FILE: decision_engine.py
PATH: modules/agents/decision_engine.py

IMPORTS:

BrowserState
→ core/browser_states.py

Decision
→ core/decision.py
85
***

86. FILE: planner_validator.py
PATH: modules/agents/planner_validator.py

IMPORTS:

has_capability
→ core/capability_registry_v2.py

86
***

87. FILE: keyboard_controller.py
PATH: modules/automation/keyboard_controller.py

IMPORTS:

pyautogui
→ External Python package

87
***

88. FILE: mouse_controller.py
PATH: modules/automation/mouse_controller.py

IMPORTS:

pyautogui
→ External Python package

88
***

89. FILE: python_runner.py
PATH: modules/automation/python_runner.py

IMPORTS:

subprocess
→ Python standard library

89
***

90. FILE: window_session.py
PATH: modules/automation/window_session.py

IMPORTS:

focus_window
→ modules/automation/window_controller.py

get_active_window_id
→ modules/automation/window_controller.py

time
→ Python standard library

90
***

91. FILE: warmup.py
PATH: modules/llm/warmup.py

IMPORTS:

requests
→ External Python package

91
***

92. FILE: accessibility_reader.py
PATH: modules/perception/accessibility_reader.py

IMPORTS:

find_application
→ modules/automation/accessibility.py

find_active_document
→ modules/automation/accessibility.py

get_ui_elements
→ modules/automation/accessibility.py

TextCleaner
→ modules/perception/text_cleaner.py

92
***

93. FILE: browser_observer.py
PATH: modules/perception/browser_observer.py

IMPORTS:

PerceptionManager
→ modules/perception/manager.py

ObservationBuilder
→ modules/perception/observation_builder.py
93
***

94. FILE: observation_builder.py
PATH: modules/perception/observation_builder.py

IMPORTS:

Observation
→ core/observation.py
94
***

95. FILE: perception_manager.py
PATH: modules/perception/perception_manager.py

IMPORTS:

time
→ Python standard library

check_internet
→ modules/perception/internet_sensor.py

95
***

96. FILE: capability_registry.py
PATH: core/capability_registry.py

IMPORTS:

No imports.

96
***

97. FILE: base_agent.py
PATH: modules/agents/base_agent.py

IMPORTS:

No imports.
97
***

98. FILE: goal_manager.py
PATH: core/goal_manager.py

IMPORTS:

No imports.

98
***

99. FILE: text_cleaner.py
PATH: modules/perception/text_cleaner.py

IMPORTS:

No imports.

99
***

100. FILE: observation.py
PATH: core/observation.py

IMPORTS:

datetime
→ Python standard library

100
***

101. FILE: internet_sensor.py
PATH: modules/perception/internet_sensor.py

IMPORTS:
socket
→ Python standard library

set_state
→ core/blackboard.py

101
***

102. FILE: blackboard.py
PATH: core/blackboard.py

IMPORTS:
No imports.
102
***

103. FILE: long_term_memory.py
PATH: modules/memory/long_term_memory.py

IMPORTS:
json
→ Python standard library

os
→ Python standard library

103
***

104. FILE: open_url.py
PATH: modules/capabilities/browser/open_url.py

IMPORTS:
Plan
→ core/plan.py

Task
→ core/task.py

Capability
→ modules/capabilities/base.py

open_url
→ modules/skills/open_url.py

104
***

105. FILE: actions.py
PATH: modules/capabilities/screen/actions.py

IMPORTS:
Plan
→ core/plan.py

Task
→ core/task.py

Action
→ core/action.py

ActionQueue
→ core/action_queue.py

get_state
→ core/world_state.py

Capability
→ modules/capabilities/base.py

scroll
→ modules/automation/mouse_controller.py

PerceptionManager
→ modules/perception/manager.py

ReasoningAgent
→ modules/agents/reasoning_agent.py

UIAgent
→ modules/agents/ui_agent.py

click_text
→ modules/automation/screen_actions.py

double_click_text
→ modules/automation/screen_actions.py

right_click_text
→ modules/automation/screen_actions.py

type_at_text
→ modules/automation/screen_actions.py

105
***

106. FILE: screen_actions.py
PATH: modules/automation/screen_actions.py

IMPORTS:
move_mouse
→ modules/automation/mouse_controller.py

left_click
→ modules/automation/mouse_controller.py

right_click
→ modules/automation/mouse_controller.py

double_click
→ modules/automation/mouse_controller.py

type_text
→ modules/automation/keyboard_controller.py

capture_screen
→ modules/vision/screen_capture.py

read_screen_boxes
→ modules/vision/ocr.py

time
→ Python standard library

capture_window_by_id
→ modules/vision/window_capture.py

get_active_window_id
→ modules/automation/window_controller.py

get_application_window_id
→ modules/automation/window_controller.py

PerceptionManager
→ modules/perception/manager.py

106
***

107. FILE: experience_manager.py
PATH: modules/memory/experience_manager.py

IMPORTS:
remember
→ modules/memory/long_term_memory.py

recall
→ modules/memory/long_term_memory.py

107
***

108. FILE: strategy_memory.py
PATH: modules/memory/strategy_memory.py

IMPORTS:
json
→ Python standard library

108
***

109. FILE: execution_history.py
PATH: modules/memory/execution_history.py

IMPORTS:
json
→ Python standard library

datetime
→ Python standard library

asdict
→ Python standard library

is_dataclass
→ Python standard library

109
***

110. FILE: telemetry.py
PATH: core/telemetry.py

IMPORTS:
time
→ Python standard library
110
***

111. FILE: project_understanding_agent.py
PATH: modules/agents/project_understanding_agent.py

IMPORTS:
ArchitectureAgent
→ modules/agents/architecture_agent.py

111
***

112. FILE: architecture_agent.py
PATH: modules/agents/architecture_agent.py

IMPORTS:

ProjectInspector
→ modules/agents/project_inspector.py

DependencyGraph
→ modules/agents/dependency_graph.py

112
***

113. FILE: project_inspector.py
PATH: modules/agents/project_inspector.py

IMPORTS:

list_files
→ modules/automation/files.py

read_file
→ modules/automation/files.py

113
***

114. FILE: dependency_graph.py
PATH: modules/agents/dependency_graph.py

IMPORTS:
Path
→ Python standard library

re
→ Python standard library

114
***

115. FILE: research_agent.py
PATH: modules/agents/research_agent.py

IMPORTS:
BrowserAgent
→ modules/agents/browser_agent.py

115
***

116. FILE: browser_agent.py
PATH: modules/agents/browser_agent.py

IMPORTS:
open_google
→ modules/automation/browser.py

open_youtube
→ modules/automation/browser.py

open_chatgpt
→ modules/automation/browser.py

focus_and_lock
→ modules/automation/window_session.py

UIAgent
→ modules/agents/ui_agent.py

TaskBuilder
→ core/task_builder.py

Plan
→ core/plan.py

GoalExecutor
→ modules/agents/goal_executor.py

116
***

117. FILE: goal_executor.py
PATH: modules/agents/goal_executor.py

IMPORTS:
Executor
→ core/executor.py

update_state
→ core/world_state.py

117
***

118. FILE: executor.py
PATH: core/executor.py

IMPORTS:
UIAgent
→ modules/agents/ui_agent.py

VerificationAgent
→ modules/agents/verification_agent.py

scroll
→ modules/automation/mouse_controller.py

118
***

119. FILE: verification_agent.py
PATH: modules/agents/verification_agent.py

IMPORTS:
None
→ No imports; the file uses only Python built-in language features.

119
***

120. FILE: pipeline_executor.py
PATH: core/pipeline_executor.py

IMPORTS:
Executor
→ core/executor.py

120
***

121. FILE: mission.py
PATH: core/mission.py

IMPORTS:
MissionContext
→ core/mission_context.py

121
***

122. FILE: mission_context.py
PATH: core/mission_context.py

IMPORTS:
None
→ No imports; the file uses only Python built-in language features.

122
***

123. FILE: browser_states.py
PATH: core/browser_states.py

IMPORTS:
Enum
→ Python standard library

123
***

124. FILE: decision.py
PATH: core/decision.py

IMPORTS:
None
→ No imports; the file uses only Python built-in language features.
124
***

125. FILE: personality.py
PATH: modules/configs/personality.py

IMPORTS:
None
→ No imports; the file contains configuration constants only.

125
***

126. FILE: state.py
PATH: modules/voice/state.py

IMPORTS:
None
→ No imports; the file contains shared state variables only.

126
***

127. FILE: browser.py
PATH: modules/interpreters/browser.py

IMPORTS:
BrowserState
→ core/browser_states.py

Interpretation
→ core/interpretation.py

Interpreter
→ modules/interpreters/base.py

127
***

128. FILE: interpretation.py
PATH: core/interpretation.py

IMPORTS:
None
→ No imports; the file contains only the Interpretation data structure.

128
***

129. FILE: base.py
PATH: modules/interpreters/base.py

IMPORTS:
None
129
***

FILE: agent_controller.py
PATH: core/agent_controller.py

IMPORTS:
time
→ Python standard library

threading
→ Python standard library

AdaptivePlanner
→ modules/agents/adaptive_planner.py

ChatAgent
→ modules/agents/chat_agent.py

ResponseAgent
→ modules/agents/response_agent.py

execute_intent
→ core/intent_executor.py

speak
→ modules/voice/tts.py

initialize_runtime
→ core/bootstrap.py

130
***

FILE: diagnostics.py
PATH: core/diagnostics.py

IMPORTS:

telemetry
→ core/telemetry.py

131
***

FILE: experience_memory.py
PATH: core/experience_memory.py

IMPORTS:
json
→ Python standard library

os
→ Python standard library

132
***