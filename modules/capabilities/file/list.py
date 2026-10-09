from core.plan import Plan
from core.task import Task
from modules.capabilities.base import Capability
from modules.automation.files import list_files


class FileListCapability(Capability):

    def prepare(self, step, mission):

        pass


    def build_plan(self, step, mission):

        task = Task(
            name="List Files",
            capability="file.list",
            parameters={}
        )

        plan = Plan(
            goal="List files"
        )

        plan.add_task(task)

        return plan


    def execute(self, task, mission):

        return list_files()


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