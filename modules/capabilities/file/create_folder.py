from pathlib import Path

from core.plan import Plan
from core.task import Task
from modules.capabilities.base import Capability
from modules.automation.files import create_folder
from modules.agents.verification_agent import VerificationAgent

class FileCreateFolderCapability(Capability):

    def prepare(self, step, mission):

        folder_name = step.query

        if mission is not None:
            mission.context.set(
                "folder_name",
                folder_name
            )

    def build_plan(self, step, mission):

        folder_name = step.query

        if not folder_name:
            return None

        task = Task(
            name="Create Folder",
            capability="file.create_folder",
            parameters={
                "folder_name": folder_name
            }
        )

        plan = Plan(
            goal=f"Create folder {folder_name}"
        )

        plan.add_task(task)

        return plan

    def execute(self, task, mission):

        folder_name = task.parameters.get(
            "folder_name"
        )

        if not folder_name:
            return {
                "success": False,
                "error": "No folder name provided."
            }

        path = Path(folder_name).expanduser()

        if not path.is_absolute():
            path = Path.home() / path

        result = create_folder(
            str(path)
        )

        if not result.get("success"):
            return result

        verifier = VerificationAgent()

        verified = verifier.verify_folder_exists(
            str(path)
        )

        if not verified:
            return {
                "success": False,
                "error": f"Folder creation could not be verified: {path}"
            }

        return {
            "success": True,
            "message": f"Folder '{path}' created and verified.",
            "path": str(path),
            "verified": True
        }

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