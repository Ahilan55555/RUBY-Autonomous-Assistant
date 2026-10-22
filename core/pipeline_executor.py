"""
Pipeline Executor

Runs the complete lifecycle of a capability.

Lifecycle

prepare()
↓

build_plan()
↓

execute_plan()
↓

observe()
↓

interpret()
↓

decide()
↓

apply_result()
↓

cleanup()
"""

from core.executor import Executor


class PipelineExecutor:

    def __init__(self):
        self.executor = Executor()

    def run(
        self,
        capability,
        step,
        mission=None
    ):

        capability.prepare(
            step,
            mission
        )

        plan = capability.build_plan(
            step,
            mission
        )

        if plan is None:

            return {
                "success": False,
                "error": "Unable to build plan"
            }

        # ---------------------------------
        # EXECUTE PLAN
        # ---------------------------------

        for task in plan.tasks:

            if task.capability is not None:

                execution = capability.execute(
                    task,
                    mission
                )

            elif task.action_queue is not None:

                execution = self.executor.execute_queue(
                    task.action_queue
                )

            else:

                execution = {
                    "success": False,
                    "error": (
                        f"Task '{task.name}' has "
                        "no capability or action queue."
                    )
                }

            if isinstance(execution, dict):

                if not execution.get("success", False):

                    capability.cleanup(mission)

                    return {
                        "success": False,
                        "verified": execution.get("verified", False),
                        "status": "failed",
                        "result": execution,
                        "error": execution.get(
                            "error",
                            f"Task '{task.name}' failed."
                        )
                    }

            elif execution is False:

                capability.cleanup(mission)

                return {
                    "success": False,
                    "verified": False,
                    "status": "failed",
                    "error": f"Task '{task.name}' failed."
                }

        # ---------------------------------
        # OBSERVE
        # ---------------------------------

        observation = capability.observe()

        interpretation = capability.interpret(
            observation
        )

        decision = capability.decide(
            interpretation,
            mission
        )


        # ---------------------------------
        # ACTION-ONLY CAPABILITY
        # ---------------------------------


        if decision is None:

            capability.cleanup(mission)

            if isinstance(execution, dict):

                execution_success = execution.get(
                    "success",
                    False
                )

                verified = execution.get("verified")

                if not execution_success:
                    status = "failed"

                elif verified is True:
                    status = "verified"

                else:
                    status = "unverified"

                return {
                    "success": execution_success,
                    "verified": verified,
                    "status": status,
                    "result": execution
                }

            execution_success = execution is not False

            return {
                "success": execution_success,
                "verified": None,
                "status": (
                    "unverified"
                    if execution_success
                    else "failed"
                ),
                "result": execution
            }

        # ---------------------------------
        # DECISION-BASED CAPABILITY
        # ---------------------------------

        result = capability.apply_result(
            mission,
            decision
        )

        decision_data = {

            "action": decision.action,

            "reason": decision.reason

        }

        capability.cleanup(
            mission
        )

        success = decision.action == "continue"

        return {
            "success": success,
            "verified": success,
            "status": "verified" if success else "failed",
            "decision": decision_data,
            "result": result,
            **(
                {}
                if success
                else {
                    "error": (
                        decision.reason
                        or f"Task ended with action: {decision.action}"
                    )
                }
            )
        }