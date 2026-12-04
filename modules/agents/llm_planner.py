import re
import json
import time

from modules.llm.ollama_client import (
    ask_llm
)

from core.schemas.task_schema import (
    Task
)

from core.schemas.plan_schema import (
    Plan
)

from core.capability_registry_v2 import (
    planner_capabilities,
    has_capability
)

from modules.agents.context_agent import (
    ContextAgent
)


class LLMPlanner:
    # ============================================================
    # TARGET CLARIFICATION
    # ============================================================

    def _check_target_clarification(
        self,
        goal
    ):

        text = goal.strip().lower()

        known_targets = {
            "youtube": "YouTube",
            "google": "Google",
            "github": "GitHub",
            "chatgpt": "ChatGPT"
        }

        words = text.split()

        for word in words:

            for known_target, display_name in known_targets.items():

                if (
                    word != known_target
                    and len(word) >= 5
                    and abs(len(word) - len(known_target)) <= 2
                ):

                    differences = sum(
                        a != b
                        for a, b in zip(
                            word,
                            known_target
                        )
                    )

                    differences += abs(
                        len(word) - len(known_target)
                    )

                    if differences <= 2:

                        corrected_goal = text.replace(
                            word,
                            known_target,
                            1
                        )

                        return {
                            "status": "clarification",
                            "question": (
                                f"Do you mean {display_name}?"
                            ),
                            "resolution": corrected_goal
                        }

        return None

    # ============================================================
    # JSON PARSING
    # ============================================================

    def _parse_json(
        self,
        response
    ):

        response = response.strip()

        # Remove markdown code fences if the model adds them.
        if response.startswith("```"):

            lines = response.splitlines()

            if lines:
                lines = lines[1:]

            if (
                lines
                and lines[-1].strip() == "```"
            ):
                lines = lines[:-1]

            response = "\n".join(
                lines
            ).strip()

        return json.loads(
            response
        )

    # ============================================================
    # NORMALIZE STATUS
    # ============================================================

    def _handle_special_status(
        self,
        data
    ):

        if not isinstance(data, dict):
            return None

        status = data.get(
            "status"
        )

        if status in {
            "conversation",
            "clarification",
            "unsupported"
        }:
            return data

        return None

    # ============================================================
    # VALIDATE TASK
    # ============================================================

    def _validate_task(
        self,
        item,
        goal=None
    ):

        if not isinstance(
            item,
            dict
        ):
            print(
                "[Planner] Invalid task object:",
                item
            )

            return None

        intent = item.get(
            "intent",
            ""
        )

        target = item.get(
            "target",
            ""
        )

        query = item.get(
            "query",
            ""
        )

        if not isinstance(
            intent,
            str
        ):
            return None

        if not isinstance(
            target,
            str
        ):
            return None

        if not isinstance(
            query,
            str
        ):
            query = str(
                query
            )

        intent = intent.strip()
        target = target.strip()
        query = query.strip()

        if not intent or not target:

            print(
                "[Planner] Invalid task:",
                item
            )

            return None

        # --------------------------------------------------------
        # Capabilities whose execution requires a query.
        # --------------------------------------------------------

        query_required = {

            "screen": {
                "scroll",
                "click_text",
                "double_click_text",
                "right_click_text",
                "type_at_text"
            },
            "file": {
                "create_folder",
                "read",
                "create_file",
            },

            "browser": {
                "open_url",
                "open_url_new_tab",
                "search_google",
                "search_youtube",
                "search_youtube_new_tab",
                "ask_chatgpt"
            }
        }

        if (
            intent in query_required
            and target in query_required[intent]
            and not query
        ):

            print(
                "[Planner] Missing query:",
                item
            )

            return None

        # --------------------------------------------------------
        # Capability validation.
        # --------------------------------------------------------

        if not has_capability(
            intent,
            target
        ):

            print(
                "[Planner] Unknown capability:",
                intent,
                target
            )

            return None

        return Task(
            intent=intent,
            target=target,
            query=query
        )

    # ============================================================
    # SEMANTIC CAPABILITY CORRECTION
    # ============================================================

    def _correct_capability_selection(
        self,
        item,
        goal,
        runtime_capabilities
    ):
        """
        Correct explicit Google/YouTube search-engine mismatches.

        Only make deterministic corrections when the user's requested
        search engine is unambiguous. Keep capability availability
        checks and semantic validation in place.
        """

        if not isinstance(item, dict):
            print("[Planner] Rejected task: expected a dictionary.")
            return None

        corrected_item = dict(item)

        intent = str(corrected_item.get("intent", "")).strip()
        target = str(corrected_item.get("target", "")).strip()
        goal_text = " ".join(str(goal).lower().split())

        search_requested = any(
            phrase in goal_text
            for phrase in ("search", "find", "look up", "look for")
        )

        explicit_google = "google" in goal_text
        explicit_youtube = "youtube" in goal_text

        # Correct only explicit, unambiguous search-engine requests.
        if (
            search_requested
            and explicit_google != explicit_youtube
            and intent == "browser"
            and target in ("search_google", "search_youtube")
        ):
            expected_target = (
                "search_google" if explicit_google else "search_youtube"
            )

            if target != expected_target:
                print(
                    "[Planner] Correcting explicit search engine:",
                    target,
                    "->",
                    expected_target
                )
                target = expected_target
                corrected_item["target"] = expected_target

        # Check the corrected capability against runtime capabilities.
        available_capabilities = {
            (capability.get("intent"), capability.get("target"))
            for capability in runtime_capabilities
            if isinstance(capability, dict)
        }

        if (intent, target) in available_capabilities and has_capability(
            intent, target
        ):
            return corrected_item

        print(
            "[Planner] SAFETY BLOCK: unavailable capability:",
            intent,
            target
        )
        print(
            "[Planner] Refusing automatic capability substitution."
        )

        return None

    def _goal_action_consistent(self, goal, intent, target, query=""):
        """
        Reject obvious mismatches between a user's requested action
        and the capability selected by the planner.

        This is a conservative safety check, not a replacement for
        full natural-language understanding.
        """
        text = " ".join(str(goal).lower().split())

        action = (intent, target)

        # Detect explicit requests for another/new/separate window.
        window_requested = any(
            word in text
            for word in ("window", "windows")
        )

        new_window_requested = (
            window_requested
            and any(
                phrase in text
                for phrase in (
                    "another",
                    "new",
                    "separate",
                    "additional",
                    "second",
                    "one more",
                )
            )
            and any(
                term in text
                for term in ("firefox", "browser", "window")
            )
        )

        # A request for a new browser window must never be routed
        # to a search, file operation, or unrelated capability.
        if new_window_requested:
            return action == ("browser", "open_new_window")

        # Do not select the new-window capability when the user
        # did not actually request a new window.
        if action == ("browser", "open_new_window"):
            return False

        # Distinguish a new tab from a new window and current-tab navigation.
        new_tab_requested = any(
            phrase in text
            for phrase in (
                "new tab",
                "another tab",
                "additional tab",
                "second tab",
                "one more tab",
            )
        )

        search_requested_for_tab = any(
            phrase in text
            for phrase in ("search", "find", "look up", "look for")
        )

        new_tab_actions = {
            ("browser", "open_url_new_tab"),
            ("browser", "search_youtube_new_tab"),
        }

        if new_tab_requested:
            if search_requested_for_tab and "youtube" in text:
                return action == (
                    "browser",
                    "search_youtube_new_tab",
                )

            return action == ("browser", "open_url_new_tab")

        # Do not use a new-tab capability when no new tab was requested.
        if action in new_tab_actions:
            return False

        # Search capabilities require search-like intent.
        search_requested = any(
            phrase in text
            for phrase in (
                "search",
                "find",
                "look up",
                "look for",
            )
        )

        if action in {
            ("browser", "search_google"),
            ("browser", "search_youtube"),
        }:
            if not search_requested:
                return False

            explicit_google = "google" in text
            explicit_youtube = "youtube" in text

            # If both engines are explicitly mentioned, do not guess.
            if explicit_google and explicit_youtube:
                return False

            # Respect the search engine explicitly requested.
            if explicit_google:
                return action == ("browser", "search_google")

            if explicit_youtube:
                return action == ("browser", "search_youtube")

            # Default to Google for searches with no explicit engine.
            return action == ("browser", "search_google")

        # Creating a directory requires an explicit directory
        # creation goal, not merely a noun such as "Firefox".
        if action == ("file", "create_folder"):
            create_requested = any(
                word in text
                for word in ("create", "make", "mkdir")
            )
            folder_requested = any(
                word in text
                for word in ("folder", "directory")
            )
            return create_requested and folder_requested

        # Creating a file also requires a file-creation goal.
        if action == ("file", "create_file"):
            create_requested = any(
                word in text
                for word in ("create", "make")
            )
            file_requested = "file" in text
            return create_requested and file_requested

        return True

    # ============================================================
    # SEMANTIC PLAN VALIDATION
    # ============================================================

    def _validate_plan_semantics(
        self,
        tasks_data,
        goal,
        runtime_capabilities
    ):
        """
        Validate the proposed plan deterministically.

        The LLM has already selected the actions. Validate that each
        task uses an available capability and has the required fields,
        rather than asking a second LLM to potentially reject a valid plan.
        """

        if not isinstance(tasks_data, list) or not tasks_data:
            print("[Planner] Semantic validation: empty or invalid task list.")
            return {
                "valid": False,
                "tasks": []
            }

        available_capabilities = {
            (capability.get("intent"), capability.get("target"))
            for capability in runtime_capabilities
            if isinstance(capability, dict)
        }

        validated_tasks = []

        query_required = {
            ("browser", "open_url"),
            ("browser", "open_url_new_tab"),
            ("browser", "search_google"),
            ("browser", "search_youtube"),
            ("browser", "search_youtube_new_tab"),
            ("browser", "ask_chatgpt"),
            ("screen", "click_text"),
            ("screen", "double_click_text"),
            ("screen", "right_click_text"),
            ("screen", "type_at_text"),
            ("screen", "scroll"),
        }

        for item in tasks_data:
            if not isinstance(item, dict):
                print("[Planner] Semantic validation: task is not an object.")
                return {
                    "valid": False,
                    "tasks": []
                }

            intent = item.get("intent")
            target = item.get("target")
            query = item.get("query", "")

            if not isinstance(intent, str) or not isinstance(target, str):
                print("[Planner] Semantic validation: invalid intent or target.")
                return {
                    "valid": False,
                    "tasks": []
                }

            intent = intent.strip()
            target = target.strip()

            if not isinstance(query, str):
                query = str(query)

            query = query.strip()

            if (intent, target) not in available_capabilities:
                print(
                    "[Planner] Semantic validation: unavailable capability:",
                    intent,
                    target
                )
                return {
                    "valid": False,
                    "tasks": []
                }

            if not self._goal_action_consistent(
                goal=goal,
                intent=intent,
                target=target,
                query=query,
            ):
                print(
                    "[Planner] Semantic validation: action does not "
                    "match the user goal:",
                    repr(goal),
                    "->",
                    intent,
                    target,
                )
                return {
                    "valid": False,
                    "tasks": [],
                }

            if (intent, target) in query_required and not query:
                print(
                    "[Planner] Semantic validation: missing query for:",
                    intent,
                    target
                )
                return {
                    "valid": False,
                    "tasks": []
                }

            validated_tasks.append({
                "intent": intent,
                "target": target,
                "query": query
            })

        print("[Planner] Deterministic semantic validation passed.")

        return {
            "valid": True,
            "tasks": validated_tasks
        }
    def _format_capability_contract(
        self
    ):

        capabilities = planner_capabilities()

        lines = []

        for capability in capabilities:

            intent = capability["intent"]
            target = capability["target"]
            purpose = capability["purpose"]
            limitations = capability["limitations"]

            lines.append(
                f"- intent={intent} | "
                f"target={target} | "
                f"purpose={purpose} | "
                f"limitations={limitations}"
            )

        return "\n".join(lines)
    # ============================================================
    # BUILD PROMPT
    # ============================================================

    def _build_prompt(
        self,
        goal,
        context,
        runtime_capabilities
    ):

        capability_contract = (
            self._format_capability_contract()
        )

        return f"""
You are Ruby's goal interpretation and planning engine.

Your job is to understand the user's actual request and convert
it into either:

1. ordinary conversation,
2. an executable plan,
3. a clarification request, or
4. an unsupported response.

You are NOT a general chat model in this stage.
You are NOT allowed to invent actions that Ruby cannot execute.

========================================
USER GOAL
========================================

{goal}

========================================
CURRENT CONTEXT
========================================

{context}

FOLLOW-UP ANSWER HANDLING

If CURRENT CONTEXT contains "follow_up_answer", it is the user's
answer to a question Ruby asked during the previous task.

Use that answer together with USER GOAL to continue the previous task.

Do NOT treat the follow-up answer as a new independent goal.

Do NOT repeat the clarification if the answer provides enough
information to continue.

If the answer is still insufficient, return a clarification request.

========================================
AVAILABLE RUNTIME CAPABILITIES
========================================

{runtime_capabilities}

========================================
AVAILABLE ACTION CONTRACT
========================================

The following intent/target pairs are the ONLY executable actions.

You are choosing from an existing API.

You MUST copy the intent and target values EXACTLY.

AVAILABLE ACTIONS:

{capability_contract}

IMPORTANT:

- "intent" MUST be copied exactly from an available action.
- "target" MUST be copied exactly from an available action.
- NEVER create a new intent.
- NEVER create a new target.
- NEVER rename an intent.
- NEVER rename a target.
- NEVER use a capability/class name as an intent.
- NEVER convert a natural-language action into your own action name.

If no available action matches the user's goal,
return "unsupported".

========================================
ACTION INTERPRETATION
========================================

The user's wording and the runtime action names are different things.

ACTION-SELECTION SAFETY RULES:

- Opening a new, another, additional, or separate Firefox/browser
  window is a window-opening action, not a search.
- When the user explicitly requests a new browser window, select
  intent=browser and target=open_new_window.
- Never select search_google or search_youtube just because the
  request mentions Firefox, a browser, or a window.
- Never select a file-creation capability for a browser-window request.
- Select a search capability only when the user asks to search,
  find, or look up information or content.
- If no available capability matches the requested action, return
  unsupported rather than inventing or substituting an action.


First determine WHAT the user wants to do.

Then select the existing intent/target pair that performs that goal.

Examples:

If the user says:
"open some website"

and the runtime provides:

intent=browser
target=open_url

then use:

intent=browser
target=open_url

The website itself is variable user data and belongs in "query".

---

If the user says:

"click Search"

this means:

action = click
target text = Search

If the runtime provides:

intent=screen
target=click_text

then use:

intent=screen
target=click_text
query=Search

Do NOT interpret "Search" as a search-engine request.

The user's requested ACTION has priority over words contained
inside the object or target.

---

If the user says:

"scroll down"

and the runtime provides:

intent=screen
target=scroll

then the direction belongs in query:

intent=screen
target=scroll
query=down

Do not leave query empty when the capability requires it.

---

If a capability already performs a complete operation internally,
do not decompose it into lower-level actions.

For example, if:

intent=browser
target=search_youtube

means "Search YouTube",

then:

"search robotics on youtube"

should use:

intent=browser
target=search_youtube
query=robotics

Do not create separate actions such as:

open youtube
google search robotics
type robotics
press enter
========================================
CORE RULES
========================================

1. Understand the user's actual goal before selecting actions.

2. The runtime capabilities listed above are the complete set of
   executable capabilities currently available to Ruby.

3. ONLY select capabilities that exist in the supplied runtime
   capability list.

4. NEVER invent an intent.

5. NEVER invent a target.

6. NEVER invent a capability.

7 a. NEVER invent parameters or information that the user did not
   provide unless that information is directly required and
   unambiguous from the selected capability.

7 b. NEVER change the filesystem form of user-provided paths.

   If the user provides only a filename or relative path,
   preserve it as a relative path.

   If the user provides an absolute path beginning with "/",
   preserve that absolute path.

   If the user provides a path beginning with "~",
   preserve that "~" path.

   NEVER add "/", "~/" or another directory prefix that the
   user did not explicitly provide.

   Path resolution belongs to the capability's execution layer,
   not the planner.

   Example:

   User:
   "create an empty file named test.txt"

   Correct query:
   "test.txt"

   Incorrect query:
   "/test.txt"
   "/tmp/test.txt"
   "~/test.txt"

   User:
   "create an empty file /tmp/test.txt"

   Correct query:
   "/tmp/test.txt"

   User:
   "create an empty file ~/projects/test.txt"

   Correct query:
   "~/projects/test.txt"
8. Capability descriptions define what a capability does.

9. Capability examples are illustrative only.
   They are NOT fixed command patterns.

10. Generalize from capability purpose, target, limitations,
    and required parameters.

11. Extract variable information from the user's request.

12. Different users may express the same goal using completely
    different wording.

13. Do not require the user to use Ruby's example wording.

14. Do not match commands only by memorized phrases.

15. Preserve the user's explicit destination, application,
    website, object, query, constraints, and requested action.

16. Do not silently replace one destination, application,
    website, object, or action with another.

17. Use current context only when it is genuinely relevant.

18. Do not assume an application, website, destination, or tool
    merely because it happens to appear in current context.

19. Prefer the smallest executable plan that completely satisfies
    the user's goal.

20. A goal may require multiple tasks when multiple actions are
    genuinely necessary.

21. Do not create unnecessary tasks.

22. If one available capability already performs a complete
    operation, do not add redundant lower-level tasks.

23. If the user's meaning is clear despite informal wording,
    interpret the meaning instead of unnecessarily asking for
    clarification.

24. Minor spelling, spacing, capitalization, or formatting
    variations may be interpreted normally when they do not
    change the intended target.

25. NEVER silently correct, autocorrect, guess, or normalize
    a misspelled website, application, destination, or tool name
    when the correction changes the explicit target provided
    by the user.

26. If a website, application, destination, or tool name appears
    misspelled but closely resembles a known name, return a
    clarification request UNLESS CURRENT CONTEXT contains a
    follow_up_answer from the user that provides additional
    information for continuing the previous task.
27. For example, if the user says:
    "open youtubbe"

    and YouTube is the apparent intended destination, return:

    {{
        "status": "clarification",
        "question": "Do you mean YouTube?",
        "resolution": "open youtube"
    }}

    Do NOT return an executable plan directly.

28. Never silently guess between materially different targets.

29. If no available capability can perform the requested action,
    return an unsupported response.

30. Ordinary conversation must NOT be converted into an action.

31. Return ONLY valid JSON.

========================================
GENERALIZATION
========================================

Treat user requests as natural language goals.

Do NOT memorize specific examples.

For example, a request may contain:

- a destination,
- an action,
- an object,
- a query,
- constraints,
- or several sequential actions.

These values can vary freely.

The planner must extract the values from the actual user request
and place them into the parameters required by the selected
capability.

Do not assume that a capability can perform something merely
because an example sounds similar.

The capability's declared purpose and limitations are authoritative.

========================================
CONVERSATION
========================================

If the user is simply talking to Ruby and is not requesting an
executable action, return:

{{
    "status": "conversation",
    "response": "..."
}}

Do NOT invent an executable task.

========================================
CLARIFICATION
========================================

If the user's request cannot be safely interpreted without
additional information, return:

{{
    "status": "clarification",
    "question": "...",
    "resolution": "..."
}}

The question must be concise.

Use an empty string for "resolution" when the user's answer is
required before the action can be determined.

Only ask for clarification when the ambiguity materially affects
the action.

Do not ask clarification merely because the user uses informal
language.

Do not silently change an explicit target when doing so could
change the requested action.

========================================
UNSUPPORTED
========================================

If Ruby does not currently have a capability capable of performing
the requested action, return:

{{
    "status": "unsupported",
    "message": "..."
}}

Do not replace an unsupported action with an unrelated capability.

========================================
EXECUTABLE PLAN
========================================

For an executable request, return:

{{
    "status": "plan",
    "goal": "...",
    "tasks": [
        {{
            "intent": "...",
            "target": "...",
            "query": "..."
        }}
    ]
}}

Every task MUST correspond to an available runtime capability.

========================================
TASK PARAMETERS
========================================

The "query" field contains the user-provided information required
by the selected capability.

Preserve the user's information.

Do not unnecessarily rewrite or summarize the query.

If a capability requires a query, do not leave it empty.

========================================
FILE OPERATIONS — ACTION PRIORITY
========================================

If the user asks to write, save, or put content into a file,
select the available file-writing capability:

intent=file
target=write

The query MUST use this exact format:

file_path|content

Examples:

User: "write hello in test123.txt"

Correct:
{{
    "intent": "file",
    "target": "write",
    "query": "test123.txt|hello"
}}

User: "save Robotics to notes.txt"

Correct:
{{
    "intent": "file",
    "target": "write",
    "query": "notes.txt|Robotics"
}}

User: "create an empty file named test123.txt"

Correct:
{{
    "intent": "file",
    "target": "create_file",
    "query": "test123.txt"
}}

IMPORTANT:

- Writing content to a file is NOT a screen-typing operation.
- NEVER select screen/type_at_text to write to a file.
- Use screen/type_at_text only when the user wants to type
  into a visible application interface.
- Preserve the user's exact file path and content.
- Do not add an absolute path when the user supplied only
  a filename or relative path.

========================================

========================================
SCREEN CAPABILITIES
========================================

SCREEN CONTROL INTERPRETATION

The screen.click_text capability is not limited to static text nodes or OCR-only
text. Ruby's screen capability observes accessible UI elements and can click a
visible, enabled interactive element by its accessible name. This includes
buttons and media-player controls when they are exposed through accessibility.

A button's accessible name is a valid target for screen.click_text. For example,
if the current browser context is YouTube and the user asks to pause the video,
the existing screen/click_text capability can target "Pause". The browser may
expose the control as "Pause (k)"; the accessible-name matcher treats the
one-letter shortcut suffix as metadata while preserving exact-match priority.

Do NOT mark a request unsupported merely because the target is a media-player
control, icon, or button. First determine whether screen/click_text can act on
its accessible name. Do not invent a label or assume that a control is present:
execution perception must find one visible, enabled, unambiguous control. If it
cannot, let execution return a clear failure rather than claiming the whole
capability is unavailable. A successful click must still be verified using a
fresh observation of the changed control state.

========================================
For:

screen / click_text

"query" must contain the visible text Ruby should locate using
OCR.

For:

screen / double_click_text

"query" must contain the visible text Ruby should locate.

For:

screen / right_click_text

"query" must contain the visible text Ruby should locate.

For:

screen / type_at_text

"query" must contain:

visible target | text to type

Do not invent visible UI text that the user did not provide.

If the target cannot be determined safely, ask for clarification.

========================================
FINAL USER GOAL — HIGHEST PRIORITY
========================================

The exact user request is:

{goal}

When creating the executable plan, extract the actual
variable values from THIS USER GOAL.

Do NOT copy variable values from capability descriptions,
examples, demonstrations, or placeholders.
In particular, never replace a user-provided:
- file path
- file name
- text/content
- website
- search query
- visible UI text
- destination

with a value from an example.

The examples only describe capability usage.
They are NOT the user's requested values.

========================================



Never choose browser/open_url for a local filesystem path.

========================================

========================================
FINAL REQUIREMENT
========================================

Return ONLY one valid JSON object.

Do not include:

- Markdown
- explanations outside JSON
- reasoning
- comments
- code fences
"""

    # ============================================================
    # MAIN PLANNER
    # ============================================================

    def _is_compound_goal(self, goal):
        """
        Detect explicitly ordered or connected multi-action goals.

        Deterministic single-action shortcuts must not intercept
        compound workflows.
        """
        text = " ".join(str(goal).lower().split())

        # Explicit numbered action sequences.
        numbered_steps = re.findall(r"(?<!\w)\d+[.)]\s+", text)
        if len(numbered_steps) >= 2:
            return True

        # Action connectors followed by another imperative.
        action_starters = (
            r"open|launch|start|search|find|look\s+up|look\s+for|"
            r"read|create|make|write|run|show|tell|list|click|"
            r"double[- ]click|right[- ]click|scroll|move|type|"
            r"enter|ask|execute|install|delete|upload|save"
        )
        connector_pattern = (
            rf"\b(?:and(?:\s+then)?|then|after\s+that|"
            rf"followed\s+by)\s+(?={action_starters}\b)"
        )
        return bool(re.search(connector_pattern, text))


    def plan(
        self,
        goal,
        context=None
    ):

        llm_start = time.time()

        goal = (
            str(goal)
            .strip()
        )

        if not goal:

            return None

        # --------------------------------------------------------
        # Deterministic target clarification
        # --------------------------------------------------------

        if not (
            context
            and context.get("follow_up_answer")
        ):

            clarification = (
                self._check_target_clarification(
                    goal
                )
            )

            if clarification is not None:

                return clarification

        
        # --------------------------------------------------------
        # Build planning context.
        # --------------------------------------------------------

        if context is None:

            context = (
                ContextAgent()
                .planner_context()
            )
        print(
            "[DEBUG Planner Context]",
            context
        )
        # --------------------------------------------------------
        # Get Runtime V2 capabilities.
        # --------------------------------------------------------

        runtime_capabilities = (
            planner_capabilities()
        )

        # --------------------------------------------------------
        # Deterministic handling for explicit new browser windows.
        # --------------------------------------------------------

        goal_lower = " ".join(goal.lower().split())
        compound_goal = self._is_compound_goal(goal)

        window_requested = any(
            word in goal_lower.split()
            for word in ("window", "windows")
        )

        new_window_requested = (
            window_requested
            and any(
                phrase in goal_lower
                for phrase in (
                    "another",
                    "new",
                    "separate",
                    "additional",
                    "second",
                    "one more",
                )
            )
            and any(
                term in goal_lower
                for term in ("firefox", "browser", "window")
            )
            and any(
                word in goal_lower.split()
                for word in ("open", "launch", "start")
            )
        )

        if new_window_requested and not compound_goal:
            required_action = (
                "browser",
                "open_new_window",
            )

            available_actions = {
                (
                    capability.get("intent"),
                    capability.get("target"),
                )
                for capability in runtime_capabilities
                if isinstance(capability, dict)
            }

            if required_action not in available_actions:
                print(
                    "[Planner] New-window request detected, "
                    "but browser/open_new_window is not registered."
                )
                return None

            tasks_data = [
                {
                    "intent": "browser",
                    "target": "open_new_window",
                    "query": "",
                }
            ]

            print(
                "[Planner] Deterministic action selected:",
                "browser/open_new_window",
            )

            semantic_result = self._validate_plan_semantics(
                tasks_data=tasks_data,
                goal=goal,
                runtime_capabilities=runtime_capabilities,
            )

            if (
                not semantic_result
                or not semantic_result.get("valid")
            ):
                print(
                    "[Planner] Deterministic new-window plan "
                    "failed semantic validation."
                )
                return None

            print(
                "[Planner] Deterministic new-window plan validated."
            )

            validated_tasks = []

            for item in semantic_result["tasks"]:
                task = self._validate_task(
                    item,
                    goal=goal,
                )

                if task is None:
                    print(
                        "[Planner] Deterministic plan failed task validation."
                    )
                    return None

                validated_tasks.append(task)

            if not validated_tasks:
                print(
                    "[Planner] Deterministic plan contains no executable tasks."
                )
                return None

            return Plan(
                goal=goal,
                tasks=validated_tasks,
            )

        # --------------------------------------------------------
        # Deterministic handling for explicit new-tab requests.
        # --------------------------------------------------------

        new_tab_goal = " ".join(goal.lower().split())
        new_tab_requested = any(
            phrase in new_tab_goal
            for phrase in (
                "new tab",
                "another tab",
                "additional tab",
                "second tab",
                "one more tab",
            )
        )

        if new_tab_requested and not compound_goal:
            search_requested = any(
                phrase in new_tab_goal
                for phrase in ("search", "find", "look up", "look for")
            )
            youtube_requested = "youtube" in new_tab_goal

            if search_requested and youtube_requested:
                match = re.search(
                    r"\b(?:search|find|look\s+up|look\s+for)\s+(.+)",
                    goal,
                    flags=re.IGNORECASE,
                )
                query = match.group(1).strip() if match else ""

                # Remove tab instructions and the YouTube destination.
                query = re.sub(
                    r"\s+(?:in|on)\s+(?:a\s+)?new\s+tab\b.*$",
                    "",
                    query,
                    flags=re.IGNORECASE,
                )
                query = re.sub(
                    r"\s+(?:on|in)\s+youtube\b.*$",
                    "",
                    query,
                    flags=re.IGNORECASE,
                )
                query = query.strip(" \t\r\n.,!?\"'")

                required_action = ("browser", "search_youtube_new_tab")
                task_query = query
            else:
                match = re.search(
                    r"\b(?:open|launch|start)\s+(.+?)\s+"
                    r"(?:in|as)\s+(?:a\s+)?new\s+tab\b",
                    goal,
                    flags=re.IGNORECASE,
                )
                query = match.group(1).strip() if match else ""
                query = query.strip(" \t\r\n.,!?\"'")

                required_action = ("browser", "open_url_new_tab")
                task_query = query

            if not task_query:
                print(
                    "[Planner] New-tab request detected, but the "
                    "website or search query could not be extracted."
                )
                return None

            available_actions = {
                (capability.get("intent"), capability.get("target"))
                for capability in runtime_capabilities
                if isinstance(capability, dict)
            }

            if required_action not in available_actions:
                print(
                    "[Planner] Required new-tab capability is not registered:",
                    required_action,
                )
                return None

            tasks_data = [
                {
                    "intent": required_action[0],
                    "target": required_action[1],
                    "query": task_query,
                }
            ]

            print(
                "[Planner] Deterministic action selected:",
                f"{required_action[0]}/{required_action[1]}",
                "query=",
                task_query,
            )

            semantic_result = self._validate_plan_semantics(
                tasks_data=tasks_data,
                goal=goal,
                runtime_capabilities=runtime_capabilities,
            )

            if (
                not semantic_result
                or not semantic_result.get("valid")
            ):
                print(
                    "[Planner] Deterministic new-tab plan "
                    "failed semantic validation."
                )
                return None

            validated_tasks = []

            for item in semantic_result["tasks"]:
                task = self._validate_task(item, goal=goal)

                if task is None:
                    print(
                        "[Planner] Deterministic new-tab plan "
                        "failed task validation."
                    )
                    return None

                validated_tasks.append(task)

            if not validated_tasks:
                print(
                    "[Planner] Deterministic new-tab plan "
                    "contains no executable tasks."
                )
                return None

            print("[Planner] Deterministic new-tab plan validated.")
            return Plan(goal=goal, tasks=validated_tasks)

        # --------------------------------------------------------
        # Build prompt.
        # --------------------------------------------------------

        prompt = self._build_prompt(
            goal=goal,
            context=context,
            runtime_capabilities=runtime_capabilities
        )

        # --------------------------------------------------------
        # Debug information.
        # --------------------------------------------------------

        print(
            "\n========== CURRENT CONTEXT =========="
        )

        print(
            context
        )

        print(
            "=====================================\n"
        )

        print(
            "\n========== RUNTIME V2 CAPABILITIES =========="
        )

        print(
            runtime_capabilities
        )

        print(
            "=============================================\n"
        )

        print(
            "\n========== PLANNER PROMPT =========="
        )

        print(
            prompt
        )

        print(
            "====================================\n"
        )

        # --------------------------------------------------------
        # Call LLM.
        # --------------------------------------------------------

        try:

            response = ask_llm(
                prompt
            )

        except Exception as error:

            print(
                "[Planner] LLM error:",
                error
            )

            return None

        print(
            "[LLM TIME]",
            time.time() - llm_start
        )

        print(
            "\n===== RAW PLAN ====="
        )

        print(
            response
        )

        print(
            "====================\n"
        )

        # --------------------------------------------------------
        # Parse JSON.
        # --------------------------------------------------------

        try:

            data = self._parse_json(
                response
            )

        except (
            json.JSONDecodeError,
            TypeError,
            AttributeError
        ) as error:

            print(
                "[Planner] Invalid JSON:",
                error
            )

            return None

        if not isinstance(
            data,
            dict
        ):

            print(
                "[Planner] LLM response is not an object."
            )

            return None

        # --------------------------------------------------------
        # Special statuses.
        #
        # conversation
        # clarification
        # unsupported
        # --------------------------------------------------------

        special_status = (
            self._handle_special_status(
                data
            )
        )

        if special_status is not None:

            return special_status

        # --------------------------------------------------------
        # Normalize single-task output.
        #
        # This allows the model to return:
        #
        # {
        #     "intent": "...",
        #     "target": "...",
        #     "query": "..."
        # }
        #
        # without breaking the planner.
        # --------------------------------------------------------

        if "intent" in data:

            data = {

                "status": "plan",

                "goal": goal,

                "tasks": [
                    data
                ]
            }
        # --------------------------------------------------------
        # Correct unavailable capability selections before
        # semantic plan validation.
        # --------------------------------------------------------

        corrected_tasks = []

        for item in data.get("tasks", []):

            corrected_item = self._correct_capability_selection(
                item=item,
                goal=goal,
                runtime_capabilities=runtime_capabilities
            )

            if corrected_item is None:

                print(
                    "[Planner] Capability selection correction failed."
                )

                return None

            corrected_tasks.append(corrected_item)

        data["tasks"] = corrected_tasks

        # --------------------------------------------------------
        # Validate plan structure.
        # --------------------------------------------------------

        tasks_data = data.get(
            "tasks",
            []
        )

        if not isinstance(
            tasks_data,
            list
        ):

            print(
                "[Planner] 'tasks' must be a list."
            )

            return None

        
            # --------------------------------------------------------
        # Semantic plan validation
        # --------------------------------------------------------
        print("\n===== PLAN BEFORE SEMANTIC VALIDATION =====")
        print("USER GOAL:", goal)
        print("PROPOSED TASKS:", json.dumps(tasks_data, indent=4))
        print("===========================================\n")
        semantic_result = (
            self._validate_plan_semantics(
                tasks_data=tasks_data,
                goal=goal,
                runtime_capabilities=runtime_capabilities
            )
        )

        if semantic_result is None:

            print(
                "[Planner] Semantic plan validation failed."
            )

            return None

        if not semantic_result["valid"]:

            print(
                "[Planner] No semantically valid plan was produced."
            )

            return None

        tasks_data = semantic_result["tasks"]
        # --------------------------------------------------------
        # Remove redundant file reads before running Python files.
        # --------------------------------------------------------

        goal_lower = goal.lower()

        explicitly_requests_read = any(
            word in goal_lower
            for word in (
                "read the file",
                "read its contents",
                "show the contents",
                "display the contents",
                "inspect the contents",
                "view the contents"
            )
        )

        python_run_paths = {
            item.get("query", "").strip()
            for item in tasks_data
            if isinstance(item, dict)
            and item.get("intent") == "python"
            and item.get("target") == "run"
            and isinstance(item.get("query", ""), str)
        }

        if python_run_paths and not explicitly_requests_read:
            original_task_count = len(tasks_data)

            tasks_data = [
                item
                for item in tasks_data
                if not (
                    isinstance(item, dict)
                    and item.get("intent") == "file"
                    and item.get("target") == "read"
                    and isinstance(item.get("query", ""), str)
                    and item["query"].strip() in python_run_paths
                )
            ]

            if len(tasks_data) != original_task_count:
                print(
                    "[Planner] Removed redundant file/read task "
                    "before Python execution."
                )
        print(
            "[Planner] Tasks selected after semantic validation:",
            tasks_data
        )

        # --------------------------------------------------------
        # Validate corrected plan structurally
        # --------------------------------------------------------

        tasks = []

        for item in tasks_data:

            task = self._validate_task(
                item,
                goal=goal
            )

            if task is None:

                print(
                    "[Planner] Invalid task after semantic validation."
                )

                return None

            tasks.append(
                task
            )

        # --------------------------------------------------------
        # Empty executable plan.
        # --------------------------------------------------------

        if not tasks:

            print(
                "[Planner] Empty plan."
            )

            return Plan(
                goal=data.get(
                    "goal",
                    goal
                ),
                tasks=[]
            )

        # --------------------------------------------------------
        # Build final Plan.
        # --------------------------------------------------------

        return Plan(

            goal=data.get(
                "goal",
                goal
            ),

            tasks=tasks
        )
