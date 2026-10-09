from core.plan import Plan
from core.task import Task

from modules.capabilities.base import Capability
from modules.automation.files import write_file


class FileWriteCapability(Capability):


    def prepare(
        self,
        step,
        mission
    ):

        query = step.query

        if mission is not None:

            mission.context.set(
                "write_query",
                query
            )


    def build_plan(
        self,
        step,
        mission
    ):

        query = step.query

        if not query or "|" not in query:

            return None

        file_path, content = query.split(
            "|",
            1
        )

        if not file_path:

            return None

        task = Task(

            name="Write File",

            capability="file.write",

            parameters={

                "file_path": file_path,

                "content": content

            }

        )

        plan = Plan(

            goal=f"Write file {file_path}"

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

        content = task.parameters.get(
            "content"
        )

        if not file_path:

            return {

                "success": False,

                "error": "No file path provided."

            }

        if content is None:

            return {

                "success": False,

                "error": "No content provided."

            }

        return write_file(

            file_path,

            content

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