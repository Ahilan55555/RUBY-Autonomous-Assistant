"""
Pipeline Executor

Runs the complete lifecycle of a capability.

Lifecycle:
prepare -> build_plan -> execute -> observe -> interpret
-> decide -> apply_result -> cleanup
"""

from core.executor import Executor


class PipelineExecutor:

    def __init__(self):
        self.executor = Executor()

    def run(self, capability, step, mission=None):
        capability.prepare(step, mission)

        plan = capability.build_plan(step, mission)

        if plan is None or not plan.tasks:
            capability.cleanup(mission)

            return {
                "success": False,
                "attempted": False,
                "executed": False,
                "verified": False,
                "status": "failed",
                "error": (
                    "Unable to build plan"
                    if plan is None
                    else "Plan contains no tasks"
                ),
            }

        attempted = False
        executed = False
        execution = None

        for task in plan.tasks:
            attempted = True

            if task.capability is not None:
                execution = capability.execute(task, mission)

            elif task.action_queue is not None:
                expected_window_id = (
                    task.parameters.get("expected_window_id")
                    if isinstance(task.parameters, dict)
                    else None
                )

                execution = self.executor.execute_queue(
                    task.action_queue,
                    expected_window_id=expected_window_id,
                )

            else:
                execution = {
                    "success": False,
                    "error": (
                        f"Task '{task.name}' has "
                        "no capability or action queue."
                    ),
                }

            if isinstance(execution, dict):
                task_success = execution.get("success") is True
            else:
                task_success = execution is not False

            if not task_success:
                capability.cleanup(mission)

                verified = (
                    execution.get("verified")
                    if isinstance(execution, dict)
                    else False
                )

                return {
                    "success": False,
                    "attempted": attempted,
                    "executed": executed,
                    "verified": verified,
                    "status": "failed",
                    "result": execution,
                    "error": (
                        execution.get(
                            "error",
                            f"Task '{task.name}' failed.",
                        )
                        if isinstance(execution, dict)
                        else f"Task '{task.name}' failed."
                    ),
                }

            executed = True

        observation = capability.observe()
        interpretation = capability.interpret(observation)
        decision = capability.decide(interpretation, mission)

        # Action-only capability: execution result is the primary report.
        if decision is None:
            capability.cleanup(mission)

            if isinstance(execution, dict):
                execution_success = execution.get("success") is True
                verified = execution.get("verified")

                if not execution_success:
                    status = "failed"
                elif verified is True:
                    status = "verified"
                else:
                    status = "unverified"

                return {
                    "success": execution_success,
                    "attempted": attempted,
                    "executed": executed,
                    "verified": verified,
                    "status": status,
                    "result": execution,
                }

            execution_success = execution is not False

            return {
                "success": execution_success,
                "attempted": attempted,
                "executed": executed,
                "verified": None,
                "status": (
                    "unverified"
                    if execution_success
                    else "failed"
                ),
                "result": execution,
            }

        # Decision-based capability.
        result = capability.apply_result(mission, decision)

        decision_data = {
            "action": decision.action,
            "reason": decision.reason,
        }

        capability.cleanup(mission)

        success = decision.action == "continue"

        # Preserve explicit verification evidence from execution or apply_result.
        execution_verified = (
            execution.get("verified")
            if isinstance(execution, dict)
            else None
        )

        result_verified = (
            result.get("verified")
            if isinstance(result, dict)
            else None
        )

        # Explicit negative verification must not be overridden by success.
        if not success:
            verified = False
            status = "failed"
        elif result_verified is False or execution_verified is False:
            verified = False
            status = "unverified"
        elif result_verified is True or execution_verified is True:
            verified = True
            status = "verified"
        else:
            verified = None
            status = "unverified"

        return {
            "success": success,
            "attempted": attempted,
            "executed": executed,
            "verified": verified,
            "status": status,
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
            ),
        }