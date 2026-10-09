from core.plan import Plan
from core.task import Task
from modules.capabilities.base import Capability
from modules.automation.files import read_file


class FileReadCapability(Capability):

    def prepare(
        self,
        step,
        mission
    ):

        file_path = step.query

        if mission is not None:

            mission.context.set(
                "file_path",
                file_path
            )

    def build_plan(
        self,
        step,
        mission
    ):

        file_path = step.query

        if not file_path:

            return None

        task = Task(
            name="Read File",
            capability="file.read",
            parameters={
                "file_path": file_path
            }
        )

        plan = Plan(
            goal=f"Read {file_path}"
        )

        plan.add_task(
            task
        )

        return plan

    def execute(
        self,
        task,
        mission
    ):

        file_path = task.parameters.get(
            "file_path"
        )

        if not file_path:

            return {
                "success": False,
                "error": "No file path provided."
            }

        return read_file(
            file_path
        )

    def observe(
        self
    ):

        return None

    def interpret(
        self,
        observation
    ):

        return observation

    def decide(
        self,
        interpretation,
        mission
    ):

        return interpretation

    def apply_result(
        self,
        mission,
        interpretation
    ):

        return interpretation

    def cleanup(
        self,
        mission
    ):

        pass