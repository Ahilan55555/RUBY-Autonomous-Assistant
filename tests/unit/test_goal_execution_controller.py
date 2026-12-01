import unittest

from modules.agents.goal_execution_controller import (
    GoalExecutionController,
)


class AcceptingValidator:
    def validate(self, action):
        return {
            "valid": True,
            "status": "valid",
            "reason": "Accepted by test validator.",
        }


class RejectingValidator:
    def validate(self, action):
        return {
            "valid": False,
            "status": "invalid",
            "reason": "Rejected by test validator.",
        }


class MockEnvironment:

    def __init__(self, target_steps):
        self.completed = 0
        self.target_steps = target_steps
        self.execute_calls = 0

    def observe(self):
        return {
            "success": True,
            "completed": self.completed,
            "target": self.target_steps,
        }

    def execute(self, task):
        self.execute_calls += 1
        self.completed += 1

        return {
            "success": True,
            "attempted": True,
            "executed": True,
        }


class MockPlanner:

    def __init__(self, target_steps):
        self.target_steps = target_steps
        self.calls = 0

    def next_decision(self, goal, session, observation):
        self.calls += 1

        if observation["completed"] >= self.target_steps:
            return {
                "decision": "goal_complete",
                "summary": "All steps completed.",
            }

        return {
            "decision": "execute",
            "task": {
                "intent": "mock",
                "target": "advance",
                "query": str(observation["completed"]),
            },
            "expected_result": "State advances by one step.",
        }


class MockVerifier:

    def __init__(self, forced_status=None):
        self.forced_status = forced_status

    def verify_action(
        self,
        task,
        before,
        after,
        execution_result,
    ):
        if self.forced_status:
            return {"status": self.forced_status}

        if after["completed"] > before["completed"]:
            return {"status": "success"}

        return {"status": "uncertain"}

    def verify_goal(self, goal, observation, session):
        if observation["completed"] >= observation["target"]:
            return {"status": "success"}

        return {"status": "uncertain"}


class TestGoalExecutionController(unittest.TestCase):

    def build_controller(
        self,
        target_steps,
        max_steps=30,
        forced_status=None,
    ):
        environment = MockEnvironment(target_steps)
        planner = MockPlanner(target_steps)
        verifier = MockVerifier(forced_status)

        controller = GoalExecutionController(
            planner=planner,
            executor=environment,
            observer=environment,
            verifier=verifier,
            max_steps=max_steps,
            action_validator=AcceptingValidator(),
        )

        return controller, environment, planner

    def test_handles_different_workflow_lengths(self):
        for length in (3, 5, 10, 20):
            with self.subTest(workflow_length=length):
                controller, environment, planner = (
                    self.build_controller(length)
                )

                result = controller.run(
                    f"Complete {length} dependent actions."
                )

                self.assertEqual(result["status"], "completed")
                self.assertEqual(environment.completed, length)
                self.assertEqual(environment.execute_calls, length)
                self.assertEqual(
                    result["session"]["step_count"],
                    length,
                )
                queries = [
                    record["task"]["query"]
                    for record in result["session"]["action_history"]
                ]

                self.assertEqual(
                    queries,
                    [str(i) for i in range(length)],
                )

                # Final-state verification avoids an unnecessary planning call.
                self.assertEqual(planner.calls, length)

    def test_uncertain_outcome_does_not_trigger_blind_retry(self):
        controller, environment, planner = self.build_controller(
            target_steps=5,
            forced_status="uncertain",
        )

        result = controller.run("Complete five actions.")

        self.assertEqual(result["status"], "uncertain")
        self.assertEqual(environment.execute_calls, 1)
        self.assertEqual(planner.calls, 1)

    def test_lost_acknowledgement_does_not_repeat_side_effect(self):
        controller, environment, planner = (
            self.build_controller(target_steps=1)
        )

        original_execute = environment.execute

        def execute_with_lost_acknowledgement(task):
            result = original_execute(task)

            # Side effect occurred, but acknowledgement was lost.
            result["success"] = False
            result["status"] = "failed"

            return result

        controller.executor.execute = (
            execute_with_lost_acknowledgement
        )

        result = controller.run("Complete one action.")

        self.assertEqual(result["status"], "completed")
        self.assertEqual(environment.completed, 1)
        self.assertEqual(environment.execute_calls, 1)

        record = result["session"]["action_history"][0]

        self.assertFalse(record["execution_result"]["success"])
        self.assertEqual(
            record["verification"]["status"],
            "success",
        )

    def test_planner_cannot_claim_completion_without_verification(self):
        controller, environment, _ = self.build_controller(
            target_steps=3
        )

        class PrematurePlanner:

            def next_decision(self, goal, session, observation):
                return {
                    "decision": "goal_complete",
                    "summary": "Everything is complete.",
                }

        controller.planner = PrematurePlanner()

        result = controller.run("Complete three actions.")

        self.assertEqual(result["status"], "uncertain")
        self.assertEqual(environment.execute_calls, 0)
        self.assertEqual(result["session"]["step_count"], 0)



    def test_invalid_action_never_reaches_executor(self):
        controller, environment, planner = self.build_controller(
            target_steps=3
        )
        controller.action_validator = RejectingValidator()

        result = controller.run("Complete three actions.")

        self.assertEqual(result["status"], "invalid_action")
        self.assertEqual(environment.execute_calls, 0)
        self.assertEqual(planner.calls, 1)
        self.assertEqual(
            len(result["session"]["rejected_actions"]),
            1,
        )
        self.assertFalse(
            result["session"]["rejected_actions"][0]["execution_attempted"]
        )

    def test_maximum_step_limit_is_respected(self):
        controller, environment, planner = self.build_controller(
            target_steps=10,
            max_steps=3,
        )

        result = controller.run("Complete ten actions.")

        self.assertEqual(result["status"], "max_steps_exceeded")
        self.assertEqual(environment.execute_calls, 3)
        self.assertEqual(environment.completed, 3)


if __name__ == "__main__":
    unittest.main()
