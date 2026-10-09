from core.plan import Plan
from core.task import Task

from modules.capabilities.base import Capability

from modules.automation.terminal import (
    run_terminal_command
)


class TerminalCommandCapability(Capability):

    def prepare(
        self,
        step,
        mission
    ):
        command = step.target

        if mission is not None:
            mission.context.set(
                "command",
                command
            )

    def build_plan(
        self,
        step,
        mission
    ):
        command = step.target
        
        if not command:
            return None

        task = Task(
            name="Run Terminal Command",
            capability="terminal.command",
            parameters={
                "command": command
            }
        )

        plan = Plan(
            goal=f"Run terminal command {command}"
        )

        plan.add_task(task)

        return plan

    def execute(
        self,
        task,
        mission
    ):
        command = task.parameters.get(
            "command"
        )

        if not command:
            return {
                "success": False,
                "error": "No terminal command provided."
            }

        result = run_terminal_command(
            command
        )

        return result

    def observe(self):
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