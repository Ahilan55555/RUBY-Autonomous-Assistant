import subprocess
import unittest
from unittest.mock import patch, Mock

from core.decision import Decision
from core.mission import Mission
from core.mission_step import MissionStep
from core.plan import Plan
from core.pipeline_executor import PipelineExecutor
from core.task import Task
from modules.automation.terminal import run_terminal_command


# ============================================================
# TERMINAL EXECUTION REPORTING
# ============================================================

class TestTerminalExecutionReporting(unittest.TestCase):

    @patch("modules.automation.terminal.subprocess.run")
    def test_zero_exit_code_is_success_but_unverified(self, mock_run):
        mock_run.return_value = subprocess.CompletedProcess(
            args=["pwd"],
            returncode=0,
            stdout="/home/user\n",
            stderr="",
        )

        result = run_terminal_command("pwd")

        self.assertTrue(result["success"])
        self.assertIsNone(result["verified"])
        self.assertEqual(result["status"], "unverified")
        self.assertEqual(result["returncode"], 0)

    @patch("modules.automation.terminal.subprocess.run")
    def test_nonzero_exit_code_is_failure(self, mock_run):
        mock_run.return_value = subprocess.CompletedProcess(
            args=["ls"],
            returncode=2,
            stdout="",
            stderr="Permission denied",
        )

        result = run_terminal_command("ls")

        self.assertFalse(result["success"])
        self.assertFalse(result["verified"])
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["returncode"], 2)

    @patch("modules.automation.terminal.subprocess.run")
    def test_timeout_is_failure(self, mock_run):
        mock_run.side_effect = subprocess.TimeoutExpired(
            cmd=["pwd"],
            timeout=10,
        )

        result = run_terminal_command("pwd")

        self.assertFalse(result["success"])
        self.assertFalse(result["verified"])
        self.assertEqual(result["status"], "failed")
        self.assertIn("timed out", result["error"].lower())

    @patch("modules.automation.terminal.subprocess.run")
    def test_os_error_is_failure(self, mock_run):
        mock_run.side_effect = OSError("Executable unavailable")

        result = run_terminal_command("pwd")

        self.assertFalse(result["success"])
        self.assertFalse(result["verified"])
        self.assertEqual(result["status"], "failed")
        self.assertIn("Executable unavailable", result["error"])

    def test_unknown_command_is_rejected(self):
        result = run_terminal_command("rm -rf /")

        self.assertFalse(result["success"])
        self.assertFalse(result["verified"])
        self.assertEqual(result["status"], "failed")


# ============================================================
# PIPELINE TEST CAPABILITY
# ============================================================

class FakeDecisionCapability:

    def __init__(
        self,
        execution_result=None,
        decision=None,
        apply_result=None,
        plan=None,
    ):
        self.execution_result = (
            {"success": True}
            if execution_result is None
            else execution_result
        )

        self.test_decision = (
            Decision(action="continue", reason="Test decision")
            if decision is None
            else decision
        )

        self.test_apply_result = (
            {}
            if apply_result is None
            else apply_result
        )

        self.test_plan = plan
        self.cleaned_up = False
        self.execution_calls = 0

    def prepare(self, step, mission):
        pass

    def build_plan(self, step, mission):
        return self.test_plan

    def execute(self, task, mission):
        self.execution_calls += 1
        return self.execution_result

    def observe(self):
        return {"test_observation": True}

    def interpret(self, observation):
        return observation

    def decide(self, interpretation, mission):
        return self.test_decision

    def apply_result(self, mission, decision):
        return self.test_apply_result

    def cleanup(self, mission):
        self.cleaned_up = True


def make_test_plan():
    plan = Plan(goal="Test pipeline execution")
    plan.add_task(
        Task(
            name="Test task",
            capability="test.capability",
            parameters={},
        )
    )
    return plan


# ============================================================
# PIPELINE EXECUTION REPORTING
# ============================================================

class TestPipelineExecutionReporting(unittest.TestCase):

    def setUp(self):
        self.pipeline = PipelineExecutor()
        self.mission = Mission(goal="Test execution reporting")
        self.step = MissionStep(
            action="test",
            target="test_target",
        )

    def test_continue_without_verification_is_unverified(self):
        capability = FakeDecisionCapability(
            decision=Decision(
                action="continue",
                reason="Action may have succeeded",
            ),
            apply_result={"message": "No verification evidence"},
            plan=make_test_plan(),
        )

        result = self.pipeline.run(
            capability,
            self.step,
            self.mission,
        )

        self.assertTrue(result["success"])
        self.assertIsNone(result["verified"])
        self.assertEqual(result["status"], "unverified")
        self.assertEqual(result["decision"]["action"], "continue")
        self.assertTrue(capability.cleaned_up)
        self.assertTrue(result["attempted"])
        self.assertTrue(result["executed"])

    def test_continue_with_explicit_verification_is_verified(self):
        capability = FakeDecisionCapability(
            decision=Decision(
                action="continue",
                reason="Outcome confirmed",
            ),
            apply_result={
                "verified": True,
                "message": "Expected outcome confirmed",
            },
            plan=make_test_plan(),
        )

        result = self.pipeline.run(
            capability,
            self.step,
            self.mission,
        )

        self.assertTrue(result["success"])
        self.assertTrue(result["verified"])
        self.assertEqual(result["status"], "verified")

    def test_execution_verification_is_preserved_when_apply_result_omits_it(self):
        capability = FakeDecisionCapability(
            execution_result={
                "success": True,
                "verified": True,
                "message": "Execution outcome verified",
            },
            decision=Decision(
                action="continue",
                reason="Continue after successful execution",
            ),
            apply_result={
                "message": "Decision result contains no verification field",
            },
            plan=make_test_plan(),
        )

        result = self.pipeline.run(
            capability,
            self.step,
            self.mission,
        )

        self.assertTrue(result["success"])
        self.assertTrue(result["verified"])
        self.assertEqual(result["status"], "verified")


    def test_explicit_negative_verification_is_not_reported_as_verified(self):
        capability = FakeDecisionCapability(
            execution_result={
                "success": True,
                "verified": False,
                "message": "Action executed, but outcome was not confirmed",
            },
            decision=Decision(
                action="continue",
                reason="Execution completed",
            ),
            apply_result={
                "message": "No additional verification evidence",
            },
            plan=make_test_plan(),
        )

        result = self.pipeline.run(
            capability,
            self.step,
            self.mission,
        )

        self.assertTrue(result["success"])
        self.assertFalse(result["verified"])
        self.assertNotEqual(result["status"], "verified")

        
    def test_abort_decision_is_failure(self):
        capability = FakeDecisionCapability(
            decision=Decision(
                action="abort",
                reason="Verification failed",
            ),
            apply_result={"verified": False},
            plan=make_test_plan(),
        )

        result = self.pipeline.run(
            capability,
            self.step,
            self.mission,
        )

        self.assertFalse(result["success"])
        self.assertFalse(result["verified"])
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error"], "Verification failed")

    def test_execution_failure_stops_pipeline(self):
        capability = FakeDecisionCapability(
            execution_result={
                "success": False,
                "verified": False,
                "error": "Mock execution failure",
            },
            plan=make_test_plan(),
        )

        result = self.pipeline.run(
            capability,
            self.step,
            self.mission,
        )

        self.assertFalse(result["success"])
        self.assertFalse(result["verified"])
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error"], "Mock execution failure")
        self.assertEqual(capability.execution_calls, 1)
        self.assertTrue(capability.cleaned_up)
        self.assertTrue(result["attempted"])
        self.assertFalse(result["executed"])

    def test_missing_plan_is_failure(self):
        capability = FakeDecisionCapability(plan=None)

        result = self.pipeline.run(
            capability,
            self.step,
            self.mission,
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "Unable to build plan")
        self.assertEqual(capability.execution_calls, 0)

    def test_empty_plan_is_failure(self):
        empty_plan = Plan(goal="Empty test plan")
        capability = FakeDecisionCapability(plan=empty_plan)

        result = self.pipeline.run(
            capability,
            self.step,
            self.mission,
        )

        self.assertFalse(result["success"])
        self.assertFalse(result["attempted"])
        self.assertFalse(result["executed"])
        self.assertFalse(result["verified"])
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error"], "Plan contains no tasks")
        self.assertEqual(capability.execution_calls, 0)
        self.assertTrue(capability.cleaned_up)

if __name__ == "__main__":
    unittest.main()
