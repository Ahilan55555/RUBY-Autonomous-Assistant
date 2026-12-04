<div align="center">

# RUBY — Autonomous Desktop AI Assistant

### From natural-language goals to observable, verified desktop actions

**RUBY explores how an AI assistant can do more than answer questions: it can interpret a goal, interact with a desktop environment, inspect what changed, and check whether the intended result was achieved.**

</div>

---


## Contents

Use this index to jump directly to any part of the documentation. Select a section title to navigate there.

1. [What is RUBY?](#1-what-is-ruby)
2. [Watch the demonstrated task](#2-watch-the-demonstrated-task)
3. [The example: from one sentence to a sequence of decisions](#3-the-example-from-one-sentence-to-a-sequence-of-decisions)
   - [User's goal](#users-goal)
   - [Execution trace, explained](#execution-trace-explained)
   - [Action representation](#a-compact-example-of-the-action-representation)
4. [How RUBY decides which action to take](#4-how-ruby-decides-which-action-to-take)
   - [What determines the next action?](#what-determines-the-next-action)
5. [How RUBY sees the computer](#5-how-ruby-sees-the-computer)
   - [Why identity verification matters](#why-identity-verification-matters)
   - [Screenshots from the same task](#screenshots-from-the-same-task)
6. [How RUBY acts](#6-how-ruby-acts)
7. [How RUBY verifies whether an action worked](#7-how-ruby-verifies-whether-an-action-worked)
8. ⭐ **[Architecture diagram](#8-architecture-diagram)**
   - [Selected source files](#selected-source-files)
   - [Two planning paths](#two-planning-paths-an-important-distinction)
9. [Local language models](#9-local-language-models)
10. [Repository layout](#10-repository-layout)
11. [Running RUBY](#11-running-ruby)
12. [Current scope and limitations](#12-current-scope-and-limitations)
13. [Development and research direction](#13-development-and-research-direction)
14. [Project goal](#14-project-goal)

---

## 1. What is RUBY?

RUBY is an ongoing engineering project for an AI assistant that operates through a desktop computer interface. A user gives it an objective in natural language. RUBY then uses its planning, perception, action, and verification components to make progress toward that objective.

A conventional chat interaction ends when an answer is produced. A desktop agent has a different responsibility: it must interact with an external environment whose state can change after every click, keystroke, navigation, or wait. It therefore needs to observe the environment, decide what action is appropriate now, execute that action, and inspect the result before continuing.

The central idea is:

```text
Understand the goal
        ↓
Observe the current environment
        ↓
Choose an allowed next action
        ↓
Validate and execute the action
        ↓
Observe the environment again
        ↓
Verify the outcome
        ↓
Continue, ask for clarification, stop, or report uncertainty
```

RUBY is not presented as a finished general-purpose autonomous computer. It is an evolving system for engineering and studying goal-directed interaction with desktop software. The demonstration below documents one completed browser workflow; it does not establish reliability across every website, application, or task.

## 2. Watch the demonstrated task

The recording shows one end-to-end task completed by RUBY:

> **“Open YouTube, search for math, and play the third video.”**

Click the thumbnail to open the full recording stored on Google Drive.

[![Watch RUBY execute the YouTube task](docs/images/03-third-video-opened-blurred.jpg)](https://drive.google.com/file/d/1b9-LnGOWrAxJMMBW2R2vet8_oiKpN8jG/view?usp=drive_link)

*The thumbnail is a blurred screenshot from the same run. The complete sequence is in the linked video.*

### What this run demonstrates

In the recorded Linux desktop session, RUBY initialized its runtime, selected a Firefox window, opened YouTube, interacted with the search field, searched for `math`, identified the third visible video candidate, opened that candidate, and checked the resulting browser state.

The execution log records the deterministic selection as `ordinal=3, visible_candidates=3`. The final browser observation included the YouTube player controls, including a `Pause (k)` control, and the goal controller reported that the goal was verified. This is evidence from one recorded run, not a benchmark claim or a guarantee of universal reliability.

---

## 3. The example: from one sentence to a sequence of decisions

A useful way to understand RUBY is to follow the actual task one decision at a time.

### User's goal

```text
Open YouTube, search for math, and play the third video.
```

The instruction contains several requirements:

- The destination must be YouTube.
- The search phrase must be `math`.
- The selected item must be the third identifiable video result, not simply any result.
- Because the user asked to play it, opening a results page alone is not enough to declare the goal complete.

### Execution trace, explained

| Stage | What RUBY knows from the latest observation | Decision / action | What must be checked next |
|---|---|---|---|
| 1. Initial state | Firefox is open on an internal new-tab page. The external website identity is not yet verified. | Navigate to the explicitly requested destination: `https://www.youtube.com`. | Does the selected Firefox document now correspond to YouTube, and does the observed URL agree? |
| 2. YouTube loaded | The browser observation reports YouTube and a verified URL/document match. The page exposes a search control. | Focus the search field using its observed accessible role and label. | Is the intended search input actually focused? |
| 3. Search field focused | The latest observation identifies the Search input as focused. | Type the exact user-provided query: `math`. | Did the input receive the requested text? |
| 4. Query entered | The search phrase is present in the interaction context. | Press Enter to submit the search. | Does the resulting page URL contain the expected `search_query=math` parameter, and is the browser identity still verified? |
| 5. Results observed | The results page exposes identifiable video links. The original goal specifies result number three. | Apply the ordinal-selection rule and select candidate 3 from the currently observed video candidates. | Is the candidate's label unique, does it have a destination URL, and does navigation reach that exact destination? |
| 6. Video opened | The browser is on the selected video's page. | Inspect the new player state. | Is there visible evidence that playback has started, such as the player exposing a Pause control? |
| 7. Goal evaluation | The post-action observation contains the expected player evidence. | Mark the goal as completed for this run. | Report completion only after the verifier accepts the observed result. |

This table is a readable reconstruction of the recorded workflow. It is not a claim that RUBY generated and blindly executed this entire fixed list before opening the browser. In the iterative browser path, the planner chooses **one next action**, then RUBY observes and verifies the result before deciding what to do next.

### A compact example of the action representation

RUBY represents a browser action using an intent, a target, and any required query or parameters. The following examples illustrate the shape of actions used in this workflow:

```json
{
  "intent": "browser",
  "target": "open_url",
  "query": "https://www.youtube.com"
}
```

After observing the page and identifying its search field, a click decision uses the observed role and exact accessible label:

```json
{
  "intent": "browser",
  "target": "click_element",
  "query": "text_input|Search"
}
```

Once the latest observation confirms the search input is focused, the next action can be:

```json
{
  "intent": "keyboard",
  "target": "type",
  "query": "math"
}
```

Then RUBY submits the query:

```json
{
  "intent": "keyboard",
  "target": "enter",
  "query": "math"
}
```

The final video click is not based on a guessed title. The iterative GUI logic derives the requested ordinal from the original goal, obtains the currently visible video candidates, and attaches the selected candidate's exact label and destination URL to the click task. The actual recorded run logged `ordinal=3` and `visible_candidates=3`.

---

## 4. How RUBY decides which action to take

Action selection is constrained. The planner is given a description of the available actions and the latest observation; it is not supposed to invent arbitrary intent names, targets, or interface labels.

For the iterative browser workflow, the decision process is:

1. **Read the original goal and remaining goal.** RUBY keeps the user's requested outcome in view while the task progresses.
2. **Read the latest observation.** The observation describes the currently selected browser context, URL, visible text, links, inputs, and other available interface evidence.
3. **Read recent action and verification history.** This helps avoid repeating an action that has already succeeded and gives the planner context about what remains.
4. **Choose exactly one next action from the allowed action set.** The iterative planner's prompt explicitly asks for one action rather than a list of future actions.
5. **Apply deterministic checks where the requirement is precise.** For a numbered video request, the code parses the ordinal and selects that position from the current list of identifiable video candidates. It does not ask the model to guess which title is third.
6. **Validate the action.** The controller checks that the action is permitted and its arguments satisfy the expected contract before execution.
7. **Execute, observe again, and verify.** The controller does not treat an executor success flag as sufficient proof that the requested state change occurred.

### What determines the next action?

| Current evidence | Appropriate next decision | Why |
|---|---|---|
| The browser is on an internal page and the user explicitly requested a website. | Navigate to that requested website. | Page controls should not be interacted with as though the external website were already loaded and verified. |
| The verified page exposes a Search input, but it is not focused. | Click the Search input using its observed role and exact label. | Typing should target the intended field, not an assumed screen coordinate. |
| The latest observation says the Search input is already focused. | Type the exact requested search phrase. | Clicking the same field again is unnecessary and can disturb the current interaction state. |
| The query is entered and the goal requires submitting it. | Press Enter. | This submits the query; the next observation checks the resulting search page and URL. |
| The goal specifies the third video and at least three identifiable candidates are visible. | Select candidate index `3 - 1` from the ordered candidate list. | The requested ordinal is enforced deterministically rather than replaced by a model's guess. |
| The requested candidate is not yet visible. | Use a bounded scroll action, then observe whether the candidate list or viewport changed. | Scrolling is only useful when a new observation confirms that it changed what is visible. |
| The target label is ambiguous, duplicated, missing, or has no destination URL. | Stop with an unsupported/uncertain outcome rather than guessing. | A wrong click could satisfy the mechanics of a click while violating the user's actual request. |
| The destination opens but the goal requires playback. | Inspect the player state for playback evidence. | Opening a video page and starting playback are different outcomes. |

For the numbered-video path, the implementation also refuses to guess when a candidate cannot be uniquely identified. If the requested result remains unavailable after the configured bounded scrolling attempts, the planner can return an unsupported outcome instead of silently selecting a different video.

---

## 5. How RUBY sees the computer

RUBY has both screen/window-oriented and browser-oriented perception components. In the demonstrated Firefox workflow, the browser observer requests a detailed observation through the perception layer and builds a structured representation from available interface elements, accessibility information, and OCR information when available.

The observation can include:

- The selected Firefox window and its window identifier.
- The selected tab/document association.
- The observed URL and browser window title.
- A page/document name used as a provisional title when a separately verified page title is unavailable.
- Visible text and identifiable links or input controls.
- Whether observation succeeded.
- Whether browser identity is considered verified.
- Uncertainties or limitations discovered during observation.

### Why identity verification matters

Before RUBY interacts with browser controls, it checks whether the selected browser document and address-bar URL agree. In the recorded run, the initial internal page (`about:newtab`) was not treated as an already verified external website. After navigating to YouTube, the observed URL and selected document agreed, and the log reported `Identity verified: True`.

This is an identity-consistency check within the browser observation pipeline. It is **not** a certificate that a website is trustworthy, safe, or authentic. The observation code also records uncertainty when the page title is inferred from an accessible document name rather than independently confirmed.

### Screenshots from the same task

#### 1. YouTube before the search

![RUBY observing the YouTube page](docs/images/01-youtube-home-blurred.jpg)

#### 2. Search results for `math`

![RUBY observing YouTube search results](docs/images/02-math-search-results-blurred.jpg)

#### 3. The selected third result opened

![The selected video page](docs/images/03-third-video-opened-blurred.jpg)

The screenshots are supporting evidence from the demonstrated run. The single linked video is the complete walkthrough.

---

## 6. How RUBY acts

RUBY separates the decision to perform an action from the component that performs it.

A planned action identifies an intent and target, for example `browser/open_url` or `keyboard/type`. The runtime registers capability implementations with metadata such as purpose, limitations, examples, and parameter contracts. The executor then dispatches a validated action to the relevant implementation.

This separation is useful because:

- The planner chooses among known operations instead of inventing new capabilities.
- Each capability can define what inputs it accepts.
- Validation can reject missing, malformed, or disallowed parameters before execution.
- The executor is responsible for carrying out the operation, not for deciding whether the user's overall goal has been achieved.

For browser clicks, the iterative workflow uses a constrained target format such as `role|exact accessible label`. The role must be one of the supported role tokens, and the label must come from the latest observation. For example, `text_input|Search` identifies a text input named Search; a video target uses a link and its exact observed label.

---

## 7. How RUBY verifies whether an action worked

A desktop action has at least two distinct outcomes:

1. **Execution outcome:** Did the executor carry out the requested click, keypress, navigation, or other operation?
2. **Environment outcome:** Did the computer actually reach the state required by the task?

RUBY's goal-execution controller is designed to keep these separate.

For each iterative browser step, the controller:

1. Starts with a successful observation of the current environment.
2. Asks the planner for one next decision.
3. Validates the proposed action.
4. Executes that action in the desktop window associated with the observation.
5. Obtains a fresh post-action observation.
6. Passes the before-and-after observations and executor result to verification logic.
7. Continues only when the action is verified as successful; otherwise it can stop or report uncertainty.

### Examples of outcome checks in the browser workflow

| Action | Verification evidence |
|---|---|
| Open YouTube | The observed browser URL matches the requested destination. |
| Focus Search | The latest observation identifies the intended Search input as focused. |
| Submit `math` | The observed results URL contains the requested search query. |
| Select result 3 | The resulting URL matches the destination URL stored for the third selected candidate. |
| Play the video | The final player observation contains evidence of playback, such as a visible Pause control. |

This design matters because a click can be delivered to the wrong element, a page can fail to load, or an action can appear to succeed without producing the requested state. RUBY aims to verify the resulting environment rather than equating an attempted action with task completion.

---

## 8. Architecture diagram

> ⭐ **Architecture overview:** Follow this diagram from user input through routing, planning, perception, action execution, verification, recovery, and the final response.

The following diagram summarizes the iterative browser path used for the demonstrated workflow:

```mermaid
flowchart TB
    %% RUBY high-level runtime flow: input -> route -> respond or execute.
    %% Complex goals use a plan plus an iterative observe/act/verify loop.

    subgraph INPUT["1. User input"]
        I1["Voice command"]
        I2["Text command"]
        I3["Question / chat"]
        I4["Task / goal"]
    end

    subgraph PROCESS["2. Input processing"]
        P1["STT (Vosk)<br/>voice input only"]
        P2["Text normalization<br/>clean and format input"]
        P3["Pass to router"]
        P1 --> P2
        P2 --> P3
    end

    I1 --> P1
    I2 --> P2
    I3 --> P2
    I4 --> P2

    subgraph PARSE["3. Parsing and understanding"]
        N1["Grammar / command parsing"]
        N2["Extract intent, target and arguments"]
        N3["Structured command"]
        N1 --> N2 --> N3
    end
    P3 --> N1

    subgraph ROUTE["4. Routing and decision"]
        R1["Analyze command + context"]
        R2{"Command type?"}
        R1 --> R2
    end
    N3 --> R1

    subgraph MEMORY["5. Memory and context"]
        M1["Session memory<br/>conversation and recent commands"]
        M2["Context manager<br/>preferences and ongoing task"]
        M3["Long-term memory<br/>past experience and key facts"]
        M1 <--> M2
        M2 <--> M3
    end
    R1 -. "read / update" .-> M1
    M2 -. "context for planning" .-> A1

    subgraph CHAT["6. Chat path"]
        C1["ChatAgent receives query"]
        C2["Use conversation context"]
        C3["Generate response"]
        C4["Update session memory"]
        C1 --> C2 --> C3 --> C4
    end

    subgraph SIMPLE["7. Simple task path"]
        S1["Call handler / capability"]
        S2["Use automation module<br/>apps, browser, files, terminal"]
        S3["Execute one action"]
        S4["Collect result"]
        S5["Update memory and context"]
        S1 --> S2 --> S3 --> S4 --> S5
    end

    subgraph COMPLEX["8. Complex task / goal path"]
        subgraph PLANNING["8.1 Planning"]
            A1["Understand goal<br/>LLM + context"]
            A2["Break goal into steps"]
            A3["Choose tools and strategy"]
            A4["Create / update plan<br/>Step 1, Step 2, ..."]
            A1 --> A2 --> A3 --> A4
        end

        subgraph LOOP["8.2 Iterative execution loop"]
            E1["Observe current state"]
            E2["Select ONE next step<br/>from goal, plan, observation and history"]
            E3["Validate action and arguments"]
            E4["Call required capability"]
            E5["Execute action"]
            E6["Capture fresh observation"]
            E1 --> E2 --> E3 --> E4 --> E5 --> E6
        end

        subgraph VERIFY["8.3 Verify and decide"]
            V1["Compare expected outcome<br/>with new observation"]
            V2{"Step verified?"}
            V3["Mark step complete<br/>update task context"]
            V4{"More steps?"}
            V1 --> V2
            V2 -- "Yes" --> V3 --> V4
        end

        subgraph RECOVERY["8.4 Failure handling / retry / replan"]
            F1["Analyze failure<br/>observation + error + history"]
            F2["Modify action or replan"]
            F3["Retry within bounded limit"]
            F4{"Retry limit reached?"}
            F5["Mark goal failed / uncertain<br/>store reason and report"]
            F1 --> F2 --> F3 --> F4
            F4 -- "Yes" --> F5
        end

        A4 --> E1
        E6 --> V1
        V2 -- "No" --> F1
        V4 -- "Yes" --> E1
        V4 -- "No: goal complete" --> DONE["Goal verified"]
        F4 -- "No" --> E1
        F2 -. "updated plan if needed" .-> A4
    end

    R2 -- "chat" --> C1
    R2 -- "simple command" --> S1
    R2 -- "complex goal" --> A1

    C4 --> FINAL
    S5 --> FINAL
    DONE --> FINAL
    F5 --> FINAL

    subgraph RESPONSE["9. Final response to user"]
        FINAL["Prepare result and explain outcome"]
        O1["Text output (CLI / GUI)"]
        O2["Voice output (Piper TTS)"]
        FINAL --> O1
        FINAL --> O2
    end

    subgraph SERVICES["10. Background services"]
        B1["Event bus / event queue"]
        B2["Scheduler"]
        B3["System and window monitor"]
        B4["MonitorAgent"]
        B5["GoalRetryAgent"]
        B1 <--> B2
        B3 --> B4
        B4 -. "observed events" .-> B1
        B5 -. "bounded retry / recovery support" .-> F1
    end

    classDef input fill:#f3efff,stroke:#8570c4,color:#222;
    classDef process fill:#edf5ff,stroke:#5b8fca,color:#222;
    classDef decision fill:#fff5e6,stroke:#c68b32,color:#222;
    classDef verify fill:#eaf8ee,stroke:#4c9c68,color:#222;
    classDef failure fill:#fff0ef,stroke:#c46a60,color:#222;
    classDef memory fill:#fceefa,stroke:#b16aa7,color:#222;

    class I1,I2,I3,I4 input;
    class P1,P2,P3,N1,N2,N3 process;
    class R2,V2,V4,F4 decision;
    class V1,V3,DONE verify;
    class F1,F2,F3,F5 failure;
    class M1,M2,M3 memory;
```

### Selected source files

| File | Responsibility |
|---|---|
| `main.py` | Application entry point. |
| `core/bootstrap.py` | Initializes runtime services, loads memory, and registers capabilities. |
| `core/capability_registry_v2.py` | Stores capability implementations and their descriptions, examples, limitations, and parameter contracts. |
| `core/capability_contracts.py` | Defines parameter contracts for registered and supported actions. |
| `core/intent_executor.py` | Dispatches supported intents and targets to their implementations. |
| `modules/agents/adaptive_planner.py` | Builds plans using the goal and runtime context for the general planner path. |
| `modules/agents/llm_planner.py` | LLM-based planning component used by the planner system. |
| `modules/agents/iterative_gui.py` | Implements one-step browser planning, GUI execution adapters, and browser-step verification used by the demonstrated iterative workflow. |
| `modules/agents/goal_execution_controller.py` | Coordinates observation, planning, validation, execution, verification, action history, and completion. |
| `modules/perception/manager.py` | Coordinates detailed perception requests. |
| `modules/perception/browser_observer.py` | Builds browser observations from the perception pipeline. |
| `modules/perception/observation_builder.py` | Constructs structured observations from interface information. |
| `modules/automation/accessibility.py` | Reads accessibility information from desktop applications. |
| `modules/vision/` | Contains screen capture, window capture, OCR, and related visual-processing components. |
| `modules/memory/` | Contains memory, task-history, strategy, and context-related components. |
| `modules/llm/ollama_client.py` | Provides the local Ollama model client. |

These are selected entry points to help a reader navigate the codebase. They are not an exhaustive dependency graph, and not every listed component is exercised in the single video demonstration.

### Two planning paths: an important distinction

RUBY contains a general `AdaptivePlanner` and a more constrained iterative GUI planner. The adaptive planner uses runtime context and the LLM planner to construct task plans for the broader assistant. The **recorded YouTube workflow uses the iterative browser path**: the planner is prompted to choose exactly one next action from an allowed set, then the controller observes and verifies before asking for another action.

This distinction is intentional in the documentation: it avoids suggesting that the YouTube recording demonstrates every planner or every subsystem in the repository.

---

## 9. Local language models

The current `configs/settings.py` configuration specifies these Ollama models:

| Role | Configured model |
|---|---|
| Primary model | `qwen3.5:9b-q4_K_M` |
| Classifier model | `llama3.2:3b` |

The configuration also sets the Ollama context size and separate thinking options for planner and chat use. Model names and settings may change as development continues. The local models must be installed and available through Ollama for the corresponding features to run.

---

## 10. Repository layout

```text
ruby/
├── main.py
├── configs/                 # Model and runtime settings
├── core/                    # Runtime, schemas, actions, registry and execution
├── modules/
│   ├── agents/               # Planning, GUI control, verification and agents
│   ├── automation/           # Browser, keyboard, mouse, window and system I/O
│   ├── capabilities/         # Executable capability implementations
│   ├── llm/                  # Local LLM clients
│   ├── memory/               # Memory and task-history components
│   ├── perception/           # Structured interface observation
│   ├── vision/               # Screen/window capture and OCR
│   └── voice/                # Speech-related components
├── data/                     # Runtime state and memory data
├── docs/
│   └── images/               # Blurred screenshots used in this README
├── experiments/              # Evaluation and experimental code
├── tests/                    # Unit, integration and diagnostic tests
└── requirements.txt
```

The repository contains more modules than are required to understand the demonstrated task. Begin with the files in the architecture table, then follow their imports into the relevant implementations.

---

## 11. Running RUBY

RUBY is under active development, and exact setup requirements can change. In the development environment used for the demonstration, it was launched with:

```bash
cd ~/ruby
source venv/bin/activate
python3 main.py
```

The configured Ollama models and the Python dependencies for your checkout must be available. A fresh installation may require additional operating-system packages and model downloads; consult the current requirements and configuration before running it on another machine.

---

## 12. Current scope and limitations

- The attached recording documents **one completed YouTube browser task**.
- The demonstration was run with Firefox on a Linux desktop environment.
- Browser interaction depends on the current page exposing enough reliable accessibility or perception information to identify the intended controls and links.
- URL/document agreement is an identity-consistency check within the observation pipeline; it is not website-authenticity verification.
- A page layout, accessibility tree, browser version, or website behavior can change and affect the interaction.
- The codebase contains multiple agents and subsystems, but the video does not demonstrate every one of them.
- A successful run does not establish a task success rate or reliability across all applications and websites.

RUBY should distinguish success, failure, unsupported actions, and uncertainty. It should not report success simply because an input event was sent.

---

## 13. Development and research direction

The broader engineering direction is to make desktop interaction more dependable and easier to evaluate. Current areas of interest include:

- More reliable perception of changing desktop and browser state.
- Better target selection when interface elements are ambiguous.
- Verification based on observed outcomes rather than executor return values alone.
- Safe handling of uncertain actions and recovery decisions.
- Prevention of duplicate or unintended side effects when an action's outcome is unclear.
- Reproducible evaluation across more tasks, interfaces, and failure conditions.

These are development and research directions, not claims that all of these capabilities are complete.

---

## 14. Project goal

RUBY is built around a practical question:

> **How can an AI system move beyond describing what should be done and carry out a user's goal on a computer—while observing its environment and checking whether its actions actually worked?**

The YouTube task is one small, inspectable step toward that goal. The source code, execution trace, screenshots, and recording are provided so that readers can examine both what happened and how the system is structured.

---

<div align="center">

**RUBY — an ongoing exploration of goal-directed, observable, and verifiable computer interaction.**

</div>
