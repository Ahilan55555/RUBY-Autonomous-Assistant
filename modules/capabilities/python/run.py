from core.plan import Plan
from core.task import Task
from modules.capabilities.base import Capability
from modules.automation.python import run_python_file


class PythonRunCapability(Capability):

    def prepare(self, step, mission):

        file_path = step.query

        if mission is not None:
            mission.context.set(
                "file_path",
                file_path
            )

    def build_plan(self, step, mission):

        file_path = step.query

        if not file_path:
            return None

        task = Task(
            name="Run Python File",
            capability="python.run",
            parameters={
                "file_path": file_path
            }
        )

        plan = Plan(
            goal=f"Run Python file {file_path}"
        )

        plan.add_task(task)

        return plan

    def execute(self, task, mission):

        file_path = task.parameters.get(
            "file_path"
        )

        if not file_path:

            return {
                "success": False,
                "error": "No Python file path provided."
            }

        result = run_python_file(file_path)

        return result

    def observe(self):

        return None

    def interpret(self, observation):

        return observation

    def decide(self, interpretation, mission):

        return interpretation

    def apply_result(self, mission, interpretation):

        return interpretation

    def cleanup(self, mission):

        pass