from pathlib import Path

from core.plan import Plan
from core.task import Task
from modules.capabilities.base import Capability
from modules.automation.files import create_file


class FileCreateFileCapability(Capability):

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
            name="Create File",
            capability="file.create_file",
            parameters={
                "file_path": file_path
            }
        )

        plan = Plan(
            goal=f"Create file {file_path}"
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

        path = Path(
            file_path
        ).expanduser()

        if not path.is_absolute():

            path = Path.home() / path

        parent = path.parent

        # ---------------------------------
        # CHECK PARENT DIRECTORY
        # ---------------------------------

        if not parent.exists():

            return {
                "success": False,
                "status": "clarification",
                "question": (
                    f"The directory '{parent}' "
                    "does not exist. "
                    "Would you like me to create it?"
                ),
                "create_parent": str(parent)
            }

        if not parent.is_dir():

            return {
                "success": False,
                "error": (
                    f"The parent path '{parent}' "
                    "exists but is not a directory."
                )
            }

        # ---------------------------------
        # CREATE FILE
        # ---------------------------------

        result = create_file(
            str(path)
        )

        if not result.get(
            "success",
            False
        ):

            return result

        return {
            "success": True,
            "message": (
                f"File '{path}' created."
            ),
            "path": str(path)
        }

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