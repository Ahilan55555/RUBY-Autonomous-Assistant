from core.schemas.task_schema import Task

from core.schemas.plan_schema import Plan

from modules.agents.llm_planner import (
    LLMPlanner
)

from modules.memory.strategy_memory import (
    get_best_strategies
)

from modules.agents.context_agent import (
    ContextAgent
)

from modules.agents.planner_validator import (
    PlannerValidator
)

import time


class AdaptivePlanner:

    def __init__(self):

        self.llm = LLMPlanner()

    def recover(
    self,
    goal,
    context=None
):

        
        overall_start = time.time()
        start = time.time()

        print(
            "\n[Strategy Rankings]"
        )

        strategies = (
            get_best_strategies()
        )

        for strategy in strategies:

            print(strategy)

# TEMPORARILY DISABLED FOR CONVERSATION TESTING:         from core.experience_memory import (
# TEMPORARILY DISABLED FOR CONVERSATION TESTING:             get_best_strategy
# TEMPORARILY DISABLED FOR CONVERSATION TESTING:         )

# TEMPORARILY DISABLED FOR CONVERSATION TESTING:         strategy = get_best_strategy(
# TEMPORARILY DISABLED FOR CONVERSATION TESTING:             goal
# TEMPORARILY DISABLED FOR CONVERSATION TESTING:         )

# TEMPORARILY DISABLED FOR CONVERSATION TESTING:         if strategy:

# TEMPORARILY DISABLED FOR CONVERSATION TESTING:             print(
# TEMPORARILY DISABLED FOR CONVERSATION TESTING:                 "[Adaptive Planner] "
# TEMPORARILY DISABLED FOR CONVERSATION TESTING:                 "Using learned strategy."
# TEMPORARILY DISABLED FOR CONVERSATION TESTING:             )

# TEMPORARILY DISABLED FOR CONVERSATION TESTING:             tasks = []

# TEMPORARILY DISABLED FOR CONVERSATION TESTING:             for step in strategy:

# TEMPORARILY DISABLED FOR CONVERSATION TESTING:                 if step == "open firefox":

# TEMPORARILY DISABLED FOR CONVERSATION TESTING:                     tasks.append(

# TEMPORARILY DISABLED FOR CONVERSATION TESTING:                         Task(
# TEMPORARILY DISABLED FOR CONVERSATION TESTING:                             intent="open_app",
# TEMPORARILY DISABLED FOR CONVERSATION TESTING:                             target="firefox"
# TEMPORARILY DISABLED FOR CONVERSATION TESTING:                         )
# TEMPORARILY DISABLED FOR CONVERSATION TESTING:                     )

# TEMPORARILY DISABLED FOR CONVERSATION TESTING:                 elif step == "search troubleshooting":

# TEMPORARILY DISABLED FOR CONVERSATION TESTING:                     tasks.append(

# TEMPORARILY DISABLED FOR CONVERSATION TESTING:                         Task(
# TEMPORARILY DISABLED FOR CONVERSATION TESTING:                             intent="google_search",
# TEMPORARILY DISABLED FOR CONVERSATION TESTING:                             query="voice assistant troubleshooting"
# TEMPORARILY DISABLED FOR CONVERSATION TESTING:                         )
# TEMPORARILY DISABLED FOR CONVERSATION TESTING:                     )

# TEMPORARILY DISABLED FOR CONVERSATION TESTING:             return Plan(

# TEMPORARILY DISABLED FOR CONVERSATION TESTING:                 goal=goal,

# TEMPORARILY DISABLED FOR CONVERSATION TESTING:                 tasks=tasks
# TEMPORARILY DISABLED FOR CONVERSATION TESTING:             )

        goal_lower = goal.lower()

        # -------------------------
        # CONTEXT AWARENESS
        # -------------------------

        runtime_context = (

            ContextAgent()

            .build_context()
        )

        state = (

            runtime_context["situation"]

            .get(
                "state",
                {}
            )
        )

        active_app = state.get(
            "active_app"
        )

        current_website = state.get(
            "current_website"
        )

        # -------------------------
        # INSPECT PROJECT
        # -------------------------

        if "inspect project" in goal_lower:

            return Plan(

                goal=goal,

                tasks=[

                    Task(
                        intent="file",
                        target="list"
                    ),

                    Task(
                        intent="terminal",
                        target="pwd"
                    )
                ]
            )

        # -------------------------
        # SHOW FILES
        # -------------------------

        if "show files" in goal_lower:

            return Plan(

                goal=goal,

                tasks=[

                    Task(
                        intent="file",
                        target="list"
                    )
                ]
            )

        
        # -------------------------
        # VOICE TROUBLESHOOTING
        # -------------------------

        if "voice" in goal_lower:

            tasks = []

            if active_app != "firefox":

                tasks.append(

                    Task(
                        intent="open_app",
                        target="firefox"
                    )
                )

            tasks.append(

                Task(
                    intent="google_search",
                    query="voice assistant troubleshooting"
                )
            )

            return Plan(

                goal=goal,

                tasks=tasks
            )

        
        # -------------------------
        # RUN MEMORY TEST
        # -------------------------

        if "run memory test" in goal_lower:

            return Plan(

                goal=goal,

                tasks=[

                    Task(
                        intent="python",
                        target="run",
                        query="test_memory.py"
                    )
                ]
            )

        # -------------------------
        # ANALYZE PROJECT
        # -------------------------

        if "analyze project" in goal_lower:

            return Plan(

                goal=goal,

                tasks=[

                    Task(
                        intent="project",
                        target="analyze"
                    )
                ]
            )

        # -------------------------
        # SMART BROWSER REUSE
        # -------------------------

        if (
            active_app == "firefox"
            and current_website == "google"
        ):

            print(
                "[Adaptive Planner] "
                "Reusing active browser context."
            )

        # -------------------------
        # FALLBACK
        # -------------------------

        print(
            "[Adaptive Planner] Using LLM fallback."
        )

        start = time.time()

        planner_start = time.time()

        planner_context = {
            "active_app": active_app,
            "current_website": current_website
        }

        if context:
            planner_context.update(
                context
            )

        print(
            "[DEBUG] LLM planner:",
            type(self.llm),
            self.llm.plan
        )

        print(
            "[DEBUG] Planner context:",
            planner_context
        )

        plan = self.llm.plan(
            goal,
            planner_context
        )

        # ---------------------------------
        # Conversation
        # ---------------------------------

        if (
            isinstance(plan, dict)
            and plan.get("status") == "conversation"
        ):
            return plan



        # ---------------------------------
        # Clarification
        # ---------------------------------

        if (
            isinstance(plan, dict)
            and plan.get("status") == "clarification"
        ):

            return plan

        # Unsupported is a planner outcome, not an executable Plan.
        # Return it before PlannerValidator or any access to plan.tasks.
        if (
            isinstance(plan, dict)
            and plan.get("status") == "unsupported"
        ):
            return plan

        validator = PlannerValidator()

        validation = validator.validate(
            plan
        )

        if not validation["valid"]:

            print()

            print(
                "========== PLANNER VALIDATION FAILED =========="
            )

            print(
                "Intent:",
                validation.get(
                    "intent",
                    "unknown"
                )
            )

            print(
                "Target:",
                validation.get(
                    "target",
                    "unknown"
                )
            )

            print(
                "Reason:",
                validation.get(
                    "reason",
                    "Unknown validation failure."
                )
            )

            print(
                "=============================================="
            )

            return Plan(
                goal=goal,
                tasks=[]
            )



        print(
            "LLM PLAN TIME:",
            time.time() - planner_start
        )

        print(
            f"[PLANNER TIME] "
            f"{time.time()-start:.2f}s"
        )

        print("\n===== FINAL PLAN =====")
        print(plan.tasks)
        print("======================\n")

        print(
            f"[PLANNER TIME] "
            f"{time.time() - start:.2f}s"
        )
        print(
            "TOTAL ADAPTIVE:",
            time.time() - overall_start
        )

        return plan