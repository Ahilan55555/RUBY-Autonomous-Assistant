from core.logger import log_action, log_error
from core.parser import parse_command
from modules.memory.session_memory import save_command
from core.event_queue import event_queue
from modules.memory.experience_manager import (

    store_experience
)


from core.handlers import (
    handle_create_folder,
    handle_delete_folder,
    handle_google_search,
    handle_terminal_command,
    handle_history,
    handle_open_last_folder,
    handle_reminder
)

from core.conversation_manager import (
    ConversationManager
)

from modules.automation.apps import (
    open_firefox,
    open_sublime
)

from modules.automation.browser import (
    open_youtube,
    open_github,
    
)
from modules.actions.file_actions import (
    create_file,
    open_file
)

from modules.automation.files import (
    
    list_files
)

from modules.agents.adaptive_planner import (
    AdaptivePlanner
)

from core.intent_executor import (
    execute_intent
)

from modules.agents.response_agent import (
    ResponseAgent
)
from modules.agents.chat_agent import (
    ChatAgent
)
from modules.voice.tts import speak



from modules.actions.desktop_actions import (
    open_terminal,
    open_chatgpt
)
from core.file_handlers import (
    handle_create_file,
    handle_open_file,
    handle_read_file
)
from core.code_handlers import (
    handle_run_python
)

import time
import threading
from types import SimpleNamespace

chat_agent = ChatAgent()

conversation_manager = ConversationManager()


COMMAND_WORDS = [
    "open",
    "close",
    "search",
    "run",
    "create",
    "delete",
    "list",
    "show",
    "remind"
]
# Fixed commands
COMMANDS = {
    "open terminal": open_terminal,

    "open chatgpt": open_chatgpt,

    "open firefox": open_firefox,

    "open sublime": open_sublime,

    "open youtube": open_youtube,

    "open github": open_github,

    "list files": list_files,

    "history": lambda: handle_history("history", []),

    "open last folder": lambda: handle_open_last_folder("", [])


}





# Parsed command registry
PARSED_COMMANDS = {
    
    "run terminal": handle_terminal_command,

    "create folder": handle_create_folder,

    "delete folder": handle_delete_folder,

    "search google": handle_google_search,

    "create file": handle_create_file,

    "open file": handle_open_file,

    "read file": handle_read_file,

    "run python": handle_run_python,

    "remind me": handle_reminder
}


async def handle_command(command):

    try:

        follow_up_answer = ""
        confirmation_context = None

        command = command.strip()

        if not command:
            return

        # --------------------------------
        # CONVERSATION CONTINUATION
        # --------------------------------

        if conversation_manager.has_pending():

            resolution = (
                conversation_manager
                .resolve(command)
            )
            print(
                "[DEBUG Resolution]",
                resolution
            )

            if resolution is None:
                return

            if resolution["type"] == "cancel":

                print(
                    "\nAssistant:\n"
                )

                print(
                    "Okay, cancelled."
                )

                return

            if resolution["type"] == "invalid_answer":

                print(
                    "[Conversation] Input is not a valid answer."
                )

                conversation_manager.clear()

                print(
                    "[Conversation] Cancelling previous clarification "
                    "and processing new input."
                )

            if resolution["type"] == "continue":

                command = resolution["command"]

                confirmation_context = resolution.get(
                    "context"
                )

                print(
                    "[Conversation] "
                    "Continuing previous task:"
                )

                print(
                    command
                )

            elif resolution["type"] == "answer":

                command = (
                    resolution["command"]
                )

                follow_up_answer = (
                    resolution["answer"]
                )

                print(
                    "[Conversation] "
                    "Continuing previous task "
                    "with answer:"
                )

                print(
                    follow_up_answer
                )

        save_command(command)
        store_experience(command)

        command_lower = command.lower()


        parsed = parse_command(
            command_lower
        )

        # -------------------------
        # Grammar Commands
        # -------------------------

        if isinstance(parsed, dict) and "handler" in parsed:

            await event_queue.put(

                (
                    5,
                    {
                        "type": "command",
                        "command": command_lower,
                        "handler": parsed["handler"],
                        "args": parsed["args"]
                    }
                )
            )

            return

        # -------------------------
        # Safe Extraction
        # -------------------------

        verb = parsed.get(
            "verb",
            ""
        )

        target = parsed.get(
            "target",
            ""
        )

        args = parsed.get(
            "args",
            []
        )

        command_key = (
            f"{verb} {target}"
            .strip()
        )

        # -------------------------
        # Fixed Commands
        # -------------------------

        if command_lower in COMMANDS:

            log_action(
                command_lower
            )

            await event_queue.put(

                (
                    5,
                    {
                        "type":
                        "fixed_command",

                        "command":
                        command_lower,

                        "handler":
                        COMMANDS[
                            command_lower
                        ]
                    }
                )
            )

            return

        # -------------------------
        # Parsed Commands
        # -------------------------

        if command_key in PARSED_COMMANDS:

            await event_queue.put(

                (
                    5,
                    {
                        "type":
                        "command",

                        "command":
                        command_lower,

                        "handler":
                        PARSED_COMMANDS[
                            command_key
                        ],

                        "args":
                        args
                    }
                )
            )

            return

        # -------------------------
        # Planner Fallback
        # -------------------------
        # -------------------------
        # Planner Fallback
        # -------------------------
        # --------------------------------
        # APPROVED DIRECTORY CREATION
        # --------------------------------

        if confirmation_context:

            parent_to_create = (
                confirmation_context.get(
                    "create_parent"
                )
            )

            if parent_to_create:

                print(
                    "[Conversation] "
                    f"Creating approved directory: "
                    f"{parent_to_create}"
                )

                directory_task = SimpleNamespace(
                    intent="file",
                    target="create_folder",
                    query=parent_to_create
                )
                directory_result = execute_intent(
                    directory_task
                )

                if not directory_result.get(
                    "success",
                    False
                ):

                    print(
                        "\nAssistant:\n"
                    )

                    print(
                        "I could not create the directory."
                    )

                    return

        planner = AdaptivePlanner()

        planner_context = {}

        if follow_up_answer:

            planner_context["follow_up_answer"] = (
                follow_up_answer
            )

        print(
            "[DEBUG Router Context]",
            planner_context
        )
        print(
            "[DEBUG Router Command]",
            command
        )

        plan = planner.recover(
            command,
            context=planner_context
        )
                # --------------------------------
        # PLANNER CLARIFICATION
        # --------------------------------
                # ---------------------------------
        # Conversation Response
        # ---------------------------------

        if (
            isinstance(plan, dict)
            and plan.get("status") == "conversation"
        ):

            response = plan.get(
                "response",
                ""
            )

            print("\nAssistant:\n")
            print(response)

            threading.Thread(
                target=speak,
                args=(response,),
                daemon=True
            ).start()

            return
        if (
            isinstance(plan, dict)
            and plan.get("status") == "clarification"
        ):

            question = (
                plan.get("question")
                or plan.get("message")
                or plan.get("clarification")
            )

            if not question:

                question = (
                    "I need more information "
                    "to continue."
                )

            conversation_manager.set_clarification(
                original_command=command,
                question=question,
                resolution=plan.get(
                    "resolution",
                    ""
                ),
                context=plan
            )

            print(
                "\nAssistant:\n"
            )

            print(
                question
            )

            threading.Thread(
                target=speak,
                args=(question,),
                daemon=True
            ).start()

            return

        if not plan:

            print(
                "\nAssistant:"
            )

            print(
                "I could not create a valid plan."
            )

            return

        print(
            f"[PLAN TASKS] {len(plan.tasks)}"
        )

        if plan.goal == "unsupported":

            print(
                "\nAssistant:\n"
            )

            print(
                "I don't currently support that action."
            )

            return
            
        if not plan.tasks:

            message = (
                "I couldn't create a valid action plan, "
                "so I haven't executed that request."
            )

            print("\nAssistant:\n")
            print(message)

            threading.Thread(
                target=speak,
                args=(message,),
                daemon=True
            ).start()

            return


        

        response_agent = (
            ResponseAgent()
        )

        

        for step in plan.tasks:

            result = execute_intent(
                step
            )

            # --------------------------------
            # CAPABILITY CLARIFICATION
            # --------------------------------

            if (
                isinstance(result, dict)
                and result.get("status") == "clarification"
            ):

                question = result.get(
                    "question",
                    "I need your confirmation to continue."
                )

                conversation_manager.set_clarification(
                    original_command=command,
                    question=question,
                    context=result,
                    clarification_type="confirmation"
                )

                print(
                    "\nAssistant:\n"
                )

                print(
                    question
                )

                threading.Thread(
                    target=speak,
                    args=(question,),
                    daemon=True
                ).start()

                return

            response = (
                response_agent
                .respond(result)
            )

            print(
                "\nAssistant:"
            )

            print(
                response
            )
            threading.Thread(
                target=speak,
                args=(response,),
                daemon=True
            ).start()

            # Stop the remaining plan when a task fails or its
            # outcome cannot be verified. Preserve the original result
            # so the response distinguishes failure from uncertainty.
            if isinstance(result, dict) and (
                result.get("status") in ("failed", "unverified")
                or result.get("success") is False
                or result.get("verified") is False
            ):
                break

    except Exception as e:

        print(
            f"Error: {e}"
        )

        log_error(
            str(e)
        )