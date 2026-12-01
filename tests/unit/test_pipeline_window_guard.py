import unittest
from unittest.mock import Mock

from core.pipeline_executor import PipelineExecutor
from core.plan import Plan
from core.task import Task


class FakeCapability:
    def __init__(self, task):
        self.task = task
        self.cleaned_up = False

    def prepare(self, step, mission):
        pass

    def build_plan(self, step, mission):
        plan = Plan(goal="Window guard test")
        plan.add_task(self.task)
        return plan

    def cleanup(self, mission):
        self.cleaned_up = True

    def observe(self):
        return {}

    def interpret(self, observation):
        return observation

    def decide(self, interpretation, mission):
        return None


class TestPipelineWindowGuard(unittest.TestCase):

    def setUp(self):
        self.pipeline = PipelineExecutor()
        self.pipeline.executor.execute_queue = Mock(
            return_value={"success": True, "verified": True}
        )

    def test_expected_window_id_is_forwarded(self):
        task = Task(
            name="Browser search",
            action_queue=[],
            parameters={
                "expected_window_id": "0x123",
                "browser_window_title": "Example — Mozilla Firefox",
            },
        )
        capability = FakeCapability(task)

        result = self.pipeline.run(
            capability,
            step=None,
            mission=None,
        )

        self.assertTrue(result["success"])
        self.pipeline.executor.execute_queue.assert_called_once_with(
            task.action_queue,
            expected_window_id="0x123",
        )

    def test_missing_window_id_preserves_unguarded_task_path(self):
        task = Task(
            name="Ordinary task",
            action_queue=[],
            parameters={},
        )
        capability = FakeCapability(task)

        result = self.pipeline.run(
            capability,
            step=None,
            mission=None,
        )

        self.assertTrue(result["success"])
        self.pipeline.executor.execute_queue.assert_called_once_with(
            task.action_queue,
            expected_window_id=None,
        )


if __name__ == "__main__":
    unittest.main()