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
        item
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

7. NEVER invent parameters or information that the user did not
   provide unless that information is directly required and
   unambiguous from the selected capability.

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
        # Validate and build tasks.
        # --------------------------------------------------------

        tasks = []

        for item in tasks_data:

            task = self._validate_task(
                item
            )

            if task is None:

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