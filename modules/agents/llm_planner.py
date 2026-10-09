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

            "browser": {
                "open_url",
                "search_google",
                "search_youtube",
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

        if not isinstance(item, dict):
            return item

        intent = str(
            item.get("intent", "")
        ).strip()

        target = str(
            item.get("target", "")
        ).strip()

        query = str(
            item.get("query", "")
        ).strip()

        # --------------------------------------------------------
        # If the LLM already selected a valid capability,
        # keep its selection unchanged.
        # --------------------------------------------------------

        if has_capability(
            intent,
            target
        ):
            return item

        # --------------------------------------------------------
        # The LLM selected an unavailable capability.
        # Ask the LLM to correct ONLY the capability selection.
        # --------------------------------------------------------

        correction_prompt = f"""
You are Ruby's capability selection validator.

The user wants:

{goal}

The previous planner selected:

intent={intent}
target={target}
query={query}

That capability is NOT available.

Available capabilities:

{runtime_capabilities}

Select the ONE available intent/target pair that actually
performs the user's requested action.

Do NOT invent an intent.
Do NOT invent a target.
Do NOT change the user's requested action.
Do NOT change user-provided data.
Do NOT select an unrelated capability.

Return ONLY valid JSON in this exact format:

{{
    "intent": "...",
    "target": "...",
    "query": "..."
}}
"""

        try:

            correction_response = ask_llm(
                correction_prompt
            )

        except Exception as error:

            print(
                "[Planner] Capability correction error:",
                error
            )

            return None

        print(
            "\n===== CAPABILITY CORRECTION ====="
        )

        print(
            correction_response
        )

        print(
            "=================================\n"
        )

        try:

            corrected = self._parse_json(
                correction_response
            )

        except (
            json.JSONDecodeError,
            TypeError,
            AttributeError
        ) as error:

            print(
                "[Planner] Invalid capability correction:",
                error
            )

            return None

        if not isinstance(
            corrected,
            dict
        ):

            return None

        corrected_intent = str(
            corrected.get("intent", "")
        ).strip()

        corrected_target = str(
            corrected.get("target", "")
        ).strip()

        corrected_query = corrected.get(
            "query",
            query
        )

        if not isinstance(
            corrected_query,
            str
        ):

            corrected_query = str(
                corrected_query
            )

        corrected_query = corrected_query.strip()

        # --------------------------------------------------------
        # The correction MUST point to a real capability.
        # --------------------------------------------------------

        if not has_capability(
            corrected_intent,
            corrected_target
        ):

            print(
                "[Planner] Capability correction still invalid:",
                corrected_intent,
                corrected_target
            )

            return None

        # --------------------------------------------------------
        # Preserve the original query when the correction model
        # fails to provide one.
        # --------------------------------------------------------

        if not corrected_query:
            corrected_query = query

        return {
            "intent": corrected_intent,
            "target": corrected_target,
            "query": corrected_query
        }


    # ============================================================
    # SEMANTIC PLAN VALIDATION
    # ============================================================

    def _validate_plan_semantics(
        self,
        tasks_data,
        goal,
        runtime_capabilities
    ):

        validation_prompt = f"""
You are Ruby's semantic plan validator.

Your job is to determine whether the proposed execution plan
actually performs the user's requested goal.

USER GOAL:

{goal}

PROPOSED PLAN:

{json.dumps(tasks_data, indent=4)}

AVAILABLE CAPABILITIES:

{json.dumps(runtime_capabilities, indent=4)}

Evaluate the plan based on the ACTUAL ACTION requested by the user.

A capability being technically available does NOT mean it is
semantically correct.

For example:

User goal:
"create a folder called test"

Correct:
file/create_folder

Incorrect:
screen/click_text
screen/type_at_text
browser/open_url

The plan should use the smallest capability sequence that
directly accomplishes the user's goal.

TERMINAL ACTION DISTINCTIONS:

If the user asks for the current working directory, use:

intent=terminal
target=pwd

Examples:
- "what is my current directory"
- "where am I"
- "show my current working directory"

If the user asks to list files or directories, use:

intent=terminal
target=ls

Examples:
- "list the files in my current directory"
- "show the files here"
- "what files are in this directory"
- "list the contents of the current directory"

If the user asks which operating-system user is active, use:

intent=terminal
target=whoami

Examples:
- "who am I"
- "show the current terminal user"
- "which user am I logged in as"

IMPORTANT:

Do not confuse these terminal actions.

"current directory" -> terminal/pwd
"list files" or "directory contents" -> terminal/ls
"current user" -> terminal/whoami

These are different actions even though they all use the terminal.

If the proposed plan is correct, return:

{{
    "valid": true,
    "tasks": [...]
}}

If the proposed plan is incorrect, replace it with the correct
plan using ONLY available capabilities.

Return:

{{
    "valid": false,
    "tasks": [...]
}}

Rules:

1. Understand the user's actual requested ACTION.
2. Do not select a capability merely because it is available.
3. Do not use GUI actions when a direct capability already
   performs the requested operation.
4. Do not decompose a complete capability into unnecessary
   lower-level actions.
5. Do not invent capabilities.
6. Do not invent intent values.
7. Do not invent target values.
8. Preserve all user-provided data.
9. Do not change file names, paths, content, websites,
   applications, or other user-provided values.
10. Return the smallest plan that completely satisfies the goal.
11. The returned tasks must use the exact intent/target values
    from AVAILABLE CAPABILITIES.

Return ONLY valid JSON.
"""

        try:

            response = ask_llm(
                validation_prompt
            )

        except Exception as error:

            print(
                "[Planner] Semantic plan validation error:",
                error
            )

            return None

        print(
            "\n===== SEMANTIC PLAN VALIDATION ====="
        )

        print(
            response
        )

        print(
            "====================================\n"
        )

        try:

            result = self._parse_json(
                response
            )
            print("\n===== SEMANTIC RESULT OBJECT =====")
            print(result)
            print("==================================\n")

        except (
            json.JSONDecodeError,
            TypeError,
            AttributeError
        ) as error:

            print(
                "[Planner] Invalid semantic validation:",
                error
            )

            return None

        if not isinstance(
            result,
            dict
        ):

            return None

        valid = result.get(
            "valid"
        )

        corrected_tasks = result.get(
            "tasks"
        )

        if not isinstance(
            valid,
            bool
        ):

            return None

        if not isinstance(
            corrected_tasks,
            list
        ):

            return None

        return {
            "valid": valid,
            "tasks": corrected_tasks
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
SCREEN CAPABILITIES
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

========================================
CAPABILITY SELECTION — HIGHEST PRIORITY
========================================

Select the capability based on the ACTION the user is requesting,
not merely on words or values appearing in the request.

The user request:

write Hello RUBY V2 to /tmp/ruby_v2_write_test.txt

means:

ACTION = write
CONTENT = Hello RUBY V2
DESTINATION = /tmp/ruby_v2_write_test.txt

Therefore the correct capability is:

intent=file
target=write

The path is DATA for the file.write capability.
It is NOT a website URL.

Do NOT select browser/open_url merely because the user's request
contains a string that resembles a path or URL.

Capability selection must follow the user's requested action.

Examples of semantic distinctions:

- "write X to FILE" -> file/write
- "create a file FILE" -> file/create_file
- "read FILE" -> file/read
- "list FILE/DIRECTORY" -> file/list
- "create folder FOLDER" -> file/create_folder
- "open WEBSITE" -> browser/open_url

========================================
CAPABILITY PARAMETER FORMAT
========================================

When a selected capability declares a required parameter format,
the query MUST follow that exact format.

For:

intent=file
target=write

the required query format is:

file_path|content

For the current user request:

write Hello RUBY V2 to /tmp/ruby_v2_write_test.txt

the query MUST be:

/tmp/ruby_v2_write_test.txt|Hello RUBY V2

Do NOT replace the "|" delimiter with spaces.

Do NOT merge file_path and content into one natural-language string.

Do NOT change the user's file path or content.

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

        if semantic_result["valid"]:
            tasks_data = semantic_result["tasks"]
        else:
            print(
                "[Planner] Semantic validator corrected the plan."
            )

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