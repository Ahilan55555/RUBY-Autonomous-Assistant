# RUBY — Autonomous Desktop AI Assistant

**RUBY is an AI assistant designed to turn natural-language goals into actions on a desktop computer.** Instead of only responding with text, it can interact with applications, inspect the current interface, carry out browser actions, and check whether those actions produced the expected result.

The central idea behind RUBY is:

```text
Understand → Plan the next action → Observe → Act → Verify → Continue
```

RUBY is an ongoing engineering project exploring how AI agents can operate software interfaces in a more goal-directed, observable, and verifiable way.

---

## Watch RUBY in action

The video below is one end-to-end recording of a task executed by RUBY. It demonstrates a single real workflow: opening YouTube, searching for `math`, selecting the third visible video result, and opening the video.

<!-- Replace VIDEO_ID_HERE below with the ID from your YouTube video URL. -->
[![Watch the RUBY desktop automation demo](docs/images/03-third-video-opened-blurred.jpg)](https://drive.google.com/file/d/1b9-LnGOWrAxJMMBW2R2vet8_oiKpN8jG/view?usp=drive_link)

*Select the image to watch the full task execution on YouTube.*

---

## Demonstrated task

The instruction given to RUBY was:

> Open YouTube, search for math, and play the third video.

During this run, RUBY:

1. Initialized its runtime and registered its available capabilities.
2. Located and selected the Firefox window.
3. Opened YouTube and observed the page.
4. Located the YouTube search control, entered `math`, and submitted the search.
5. Inspected the search-results page and identified the visible video candidates.
6. Selected the third identifiable video result rather than substituting another result.
7. Opened the selected video and checked the resulting browser state.

The execution log records the numbered selection as `ordinal=3` with `visible_candidates=3`. It also records successful execution and verification for the actions, followed by the message `Goal verified after successful action.`

This is evidence of one successful end-to-end task in the recorded environment. It should not be interpreted as proof that every website, task, or desktop environment is already supported.

---

## How RUBY approaches a task

### 1. Understand the goal

RUBY receives a natural-language instruction. Its planning components interpret what the user is asking for and work within the actions and capabilities registered by the runtime. The planner is not supposed to invent an action that the runtime cannot execute.

### 2. Choose the next action

For the demonstrated browser workflow, RUBY uses an iterative approach: it chooses one permitted action based on the latest observation, rather than blindly executing a long sequence without checking the interface in between.

For example, the task can progress through actions such as opening a URL, focusing the search field, typing a query, submitting it, and selecting a result. The next decision is made using the current browser state.

### 3. Observe the computer

RUBY has screen- and window-observation components. In this browser demonstration, its observation record includes information such as the selected Firefox window, page URL, page title, visible text, and identifiable controls or links. The execution log also records window-capture information.

The browser observation is used as the current description of the interface. RUBY checks that the selected tab and observed URL agree before relying on that browser state for interaction. This is an identity consistency check; it is not a guarantee that a website itself is authentic.

### 4. Act through registered capabilities

The runtime registers capabilities and their permitted parameters. The executor dispatches the chosen action to the corresponding browser, keyboard, screen, or other capability implementation.

In the YouTube example, this includes opening the website, interacting with the search field, typing the query, submitting it, and clicking the selected video link.

### 5. Verify the result

RUBY does not rely only on an executor saying that a click or keypress succeeded. The goal-execution workflow obtains a new observation after an action and passes the before-and-after state to verification logic.

For the numbered-video selection, the implementation checks the selected result and its destination. For a playback request, the goal verifier also looks for visible player evidence such as a Pause control before treating playback as complete.

### 6. Continue or finish

When an action is verified, RUBY can continue with the remaining goal. When the observation or result is uncertain, the system can avoid claiming success. The controller also has explicit outcomes for completion, clarification, unsupported actions, and failed or uncertain verification.

---

## Evidence from the recorded run

The execution log contains these important events:

```text
[Browser Navigation] Navigation verified: https://www.youtube.com/

[Browser Observation]
URL: https://www.youtube.com/results?search_query=math
Observation success: True
Identity verified: True

[Iterative GUI] Deterministic video selection:
ordinal=3, visible_candidates=3

[GoalExecutionController] Step outcome:
executor_success=True verification=success

Goal verified after successful action.
```

The screenshots below are blurred supporting images from the same demonstrated workflow. The complete sequence is shown in the single demo video above.

### YouTube page before the search

![RUBY observing the YouTube page](docs/images/01-youtube-home-blurred.jpg)

### Search results for “math”

![RUBY observing the YouTube math search results](docs/images/02-math-search-results-blurred.jpg)

### The selected third result

![The selected YouTube video opened by RUBY](docs/images/03-third-video-opened-blurred.jpg)

---

## Architecture at a glance

RUBY is organized into cooperating components rather than one monolithic script. Some of the central modules include:

| Component | Responsibility |
|---|---|
| `core/bootstrap.py` | Initializes the runtime, loads memory, and registers capabilities. |
| `core/capability_registry_v2.py` | Stores registered capability objects and their descriptions, examples, limitations, and parameter contracts. |
| `modules/agents/adaptive_planner.py` | Builds a plan from a goal and runtime context. |
| `modules/agents/llm_planner.py` | Provides LLM-based planning. |
| `modules/agents/iterative_gui.py` | Supports observe–act–observe browser workflows and one-step GUI decisions. |
| `modules/agents/goal_execution_controller.py` | Coordinates observations, action validation, execution, verification, and task completion. |
| `modules/agents/verification_agent.py` | Checks whether observed outcomes match the requested action or goal. |
| `modules/perception/manager.py` | Coordinates perception and interface observations. |
| `modules/automation/accessibility.py` | Provides accessibility-based interface information. |
| `core/intent_executor.py` | Dispatches supported intents to their implementations. |
| `modules/vision/` | Contains screen, window, OCR, and related visual-observation components. |
| `modules/memory/` | Contains memory-related components used by the assistant. |

These are selected architectural entry points, not an exhaustive list of every file in the repository.

---

## Local language models

The current configuration in `configs/settings.py` specifies Ollama models:

- Primary model: `qwen3.5:9b-q4_K_M`
- Classifier model: `llama3.2:3b`

The configured models and runtime requirements may change as the project develops.

---

## Repository structure

```text
ruby/
├── core/              # Runtime, actions, capability registry, execution control
├── modules/
│   ├── agents/        # Planning, GUI control, verification, and assistant agents
│   ├── automation/    # Keyboard, mouse, browser, window, and system interaction
│   ├── capabilities/  # Registered executable capabilities
│   ├── memory/        # Memory-related components
│   ├── perception/   # Interface observation and perception
│   ├── vision/        # Screen/window capture and visual processing
│   └── voice/         # Speech input/output components
├── configs/           # Runtime and model settings
├── docs/              # Documentation images and project material
├── logs/              # Runtime logs
└── main.py            # Application entry point
```

The exact contents of the repository may evolve; this diagram is a high-level guide to the main areas of the codebase.

---

## Running RUBY

RUBY is under active development. To run it, first configure the Python environment and the required local services and dependencies for your checkout. In the development environment used for the demonstration, the application was started with:

```bash
cd ~/ruby
source venv/bin/activate
python3 main.py
```

The configured Ollama models must also be available locally. Setup details may change as dependencies and runtime components evolve.

---

## Current scope and limitations

- The video demonstrates one completed browser task, not a guarantee of general-purpose autonomy.
- Browser interaction depends on the current page exposing enough reliable observation information to identify the intended controls and links.
- The demonstration was run with Firefox in a Linux desktop environment.
- Websites can change their layouts, accessibility information, and navigation behavior, which may affect automation.
- A successful result in this example does not establish reliability across all applications or websites.

Being explicit about these limits is important: RUBY should report what it can verify, not claim success based only on an attempted action.

---

## Development direction

The broader direction of RUBY is to improve dependable computer interaction, including:

- More reliable observation of changing desktop and browser state.
- Better handling of ambiguous or failed actions.
- Verification and recovery that avoid unsafe duplicate actions.
- Stronger long-running, multi-step task execution.
- More systematic evaluation across tasks and applications.

These are development goals; they should not be read as claims that every item is already complete.

---

## Project goal

RUBY explores a practical question:

**How can an AI system move beyond describing what should be done and become capable of carrying out a user's goal on a computer—while observing its environment and checking whether its actions actually worked?**

The project is an ongoing attempt to investigate that question through implementation, experiments, and reproducible demonstrations.
