import asyncio
import unittest
from unittest.mock import patch

from core import router
from core.plan import Plan
from core.task import Task


class TestRouterStopsAfterFailure(unittest.TestCase):

    def test_router_does_not_execute_next_task_after_explicit_failure(self):
        plan = Plan(goal="Test stopping after task failure")

        first_task = Task(
            name="First task",
            capability="test.first",
        )
        second_task = Task(
            name="Second task",
            capability="test.second",
        )

        plan.add_task(first_task)
        plan.add_task(second_task)

        failure_result = {
            "success": False,
            "status": "failed",
            "error": "First task failed.",
        }

        later_result = {
            "success": True,
            "status": "verified",
            "verified": True,
        }

        with (
            patch(
                "core.router.conversation_manager.has_pending",
                return_value=False,
            ),
            patch("core.router.save_command"),
            patch("core.router.store_experience"),
            patch("core.router.classify", return_value="COMMAND"),
            patch(
                "core.router.parse_command",
                return_value={
                    "verb": "audit",
                    "target": "multi_task_test",
                    "args": [],
                },
            ),
            patch("core.router.AdaptivePlanner") as planner_class,
            patch(
                "core.router.execute_intent",
                side_effect=[failure_result, later_result],
            ) as execute_mock,
            patch("core.router.threading.Thread"),
        ):
            planner_class.return_value.recover.return_value = plan

            asyncio.run(
                router.handle_command("audit multi_task_test")
            )

        self.assertEqual(
            execute_mock.call_count,
            1,
            "The router must stop executing tasks after an explicit failure.",
        )

        execute_mock.assert_called_once_with(first_task)


    def test_router_continues_when_tasks_succeed(self):
        plan = Plan(goal="Test successful multi-task execution")

        first_task = Task(
            name="First task",
            capability="test.first",
        )
        second_task = Task(
            name="Second task",
            capability="test.second",
        )

        plan.add_task(first_task)
        plan.add_task(second_task)

        success_result = {
            "success": True,
            "status": "verified",
            "verified": True,
        }

        with (
            patch(
                "core.router.conversation_manager.has_pending",
                return_value=False,
            ),
            patch("core.router.save_command"),
            patch("core.router.store_experience"),
            patch("core.router.classify", return_value="COMMAND"),
            patch(
                "core.router.parse_command",
                return_value={
                    "verb": "audit",
                    "target": "multi_task_test",
                    "args": [],
                },
            ),
            patch("core.router.AdaptivePlanner") as planner_class,
            patch(
                "core.router.execute_intent",
                return_value=success_result,
            ) as execute_mock,
            patch("core.router.threading.Thread"),
        ):
            planner_class.return_value.recover.return_value = plan

            asyncio.run(
                router.handle_command("audit multi_task_test")
            )

        self.assertEqual(execute_mock.call_count, 2)
        execute_mock.assert_any_call(first_task)
        execute_mock.assert_any_call(second_task)


    def test_router_stops_after_unverified_task(self):
        plan = Plan(goal="Test stopping after an unverified task")

        first_task = Task(
            name="Create prerequisite",
            capability="test.create_prerequisite",
        )
        second_task = Task(
            name="Use prerequisite",
            capability="test.use_prerequisite",
        )

        plan.add_task(first_task)
        plan.add_task(second_task)

        unverified_result = {
            "success": True,
            "status": "unverified",
            "verified": None,
            "attempted": True,
            "executed": True,
        }

        with (
            patch(
                "core.router.conversation_manager.has_pending",
                return_value=False,
            ),
            patch("core.router.save_command"),
            patch("core.router.store_experience"),
            patch("core.router.classify", return_value="COMMAND"),
            patch(
                "core.router.parse_command",
                return_value={
                    "verb": "audit",
                    "target": "unverified_dependency_test",
                    "args": [],
                },
            ),
            patch("core.router.AdaptivePlanner") as planner_class,
            patch(
                "core.router.execute_intent",
                return_value=unverified_result,
            ) as execute_mock,
            patch("core.router.threading.Thread"),
        ):
            planner_class.return_value.recover.return_value = plan

            asyncio.run(
                router.handle_command(
                    "audit unverified_dependency_test"
                )
            )

        self.assertEqual(
            execute_mock.call_count,
            1,
            "The router must not continue to a dependent task "
            "when the previous outcome is unverified.",
        )

        execute_mock.assert_called_once_with(first_task)


if __name__ == "__main__":
    unittest.main()
