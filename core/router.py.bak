from core.logger import log_action, log_error
from core.parser import parse_command, normalize_command_key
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

from modules.agents.goal_execution_controller import (
    GoalExecutionController
)
from modules.agents.iterative_gui import (
    IterativeGUIPlanner,
    IterativeGUIExecutor,
    BrowserStepVerifier,
    should_use_iterative_gui_goal,
    IterativeGUIObserver,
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

import asyncio
import time
import threading
from types import SimpleNamespace

from modules.llm.classifier_client import classify, decompose_mixed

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


def _run_iterative_gui_goal(command, follow_up_answer=""):
    """Run a browser goal through Ruby's observe-act-observe controller."""
    iterative_goal = command
    if follow_up_answer:
        iterative_goal += "\nUser clarification: " + str(follow_up_answer)

    controller = GoalExecutionController(
        planner=IterativeGUIPlanner(),
        executor=IterativeGUIExecutor(),
        observer=IterativeGUIObserver(),
        verifier=BrowserStepVerifier(),
        max_steps=30,
    )
    iterative_result = controller.run(iterative_goal)
    status = iterative_result.get("status")

    if status == "completed":
        message = iterative_result.get("summary") or "The browser task completed and its final state was verified."
    elif status == "clarification":
        message = iterative_result.get("question") or "I need one clarification before continuing."
        conversation_manager.set_clarification(
            original_command=command,
            question=message,
            context=iterative_result,
        )
    elif status == "uncertain":
        message = "I stopped because I could not safely verify the latest browser action. " + str(iterative_result.get("reason", ""))
    elif status == "unsupported":
        message = "I cannot safely perform that browser step: " + str(iterative_result.get("reason", ""))
    else:
        message = "The browser workflow stopped with status " + str(status) + ". " + str(iterative_result.get("reason", iterative_result.get("error", "")))

    print("\nAssistant:\n")
    print(message)
    threading.Thread(
        target=speak,
        args=(message,),
        daemon=True,
    ).start()
    return iterative_result


async def _enqueue_command_event(event, collect_result=False):
    completion_future = None
    if collect_result:
        completion_future = asyncio.get_running_loop().create_future()
        event["_completion_future"] = completion_future

    await event_queue.put((5, event))

    if completion_future is not None:
        return await completion_future
    return None


async def _run_mixed_request(original_command, command_text, chat_text):
    """Execute the action clause first, then answer using only captured evidence."""
    action_result = await handle_command(
        command_text,
        _internal=True,
        _collect_execution_result=True,
    )
    extra_context = {
        "original_request": original_command,
        "executed_command": command_text,
        "action_result": action_result,
    }
    response = chat_agent.reply(chat_text, extra_context=extra_context)

    print("\nAssistant:\n")
    print(response)
    threading.Thread(
        target=speak,
        args=(response,),
        daemon=True,
    ).start()
    return {
        "status": "mixed_completed",
        "action_result": action_result,
        "response": response,
    }


async def handle_command(command, _internal=False, _collect_execution_result=False):

    try:

        follow_up_answer = ""
        confirmation_context = None

        command = command.strip()

        if not command:
            return

        # --------------------------------
        # CONVERSATION CONTINUATION
        # --------------------------------

        if not _internal and conversation_manager.has_pending():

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

        if not _internal:
            try:
                request_type = classify(command)
            except Exception as exc:
                message = (
                    "I could not reliably classify that request, so I did not "
                    "execute anything. Please try rephrasing it."
                )
                print("\nAssistant:\n")
                print(message)
                print(f"[Request Classifier Error] {type(exc).__name__}: {exc}")
                threading.Thread(
                    target=speak,
                    args=(message,),
                    daemon=True,
                ).start()
                return {"status": "classification_error", "error": str(exc)}

            print(f"[Request Classification] {request_type}")

            if request_type == "CHAT":
                response = chat_agent.reply(command)
                print("\nAssistant:\n")
                print(response)
                threading.Thread(
                    target=speak,
                    args=(response,),
                    daemon=True,
                ).start()
                return {"status": "chat", "response": response}

            if request_type == "MIXED":
                try:
                    parts = decompose_mixed(command)
                except Exception as exc:
                    message = (
                        "I recognized a combined action and question, but could not "
                        "separate them safely. Nothing was executed. Please split "
                        "the request into an action and a question."
                    )
                    print("\nAssistant:\n")
                    print(message)
                    print(f"[Mixed Request Decomposition Error] {type(exc).__name__}: {exc}")
                    threading.Thread(
                        target=speak,
                        args=(message,),
                        daemon=True,
                    ).start()
                    return {"status": "decomposition_error", "error": str(exc)}

                return await _run_mixed_request(
                    command,
                    parts["command"],
                    parts["chat"],
                )

            if request_type != "COMMAND":
                message = "I received an unsupported classification, so I did not execute anything."
                print("\nAssistant:\n")
                print(message)
                return {"status": "classification_error", "error": "Unsupported label."}

        save_command(command)
        store_experience(command)

        command_lower = command.lower()
        fixed_command_key = normalize_command_key(command)


        # Route compound browser goals before grammar and legacy command handlers.
        # One-action requests such as "Search Google for robotics" remain on
        # their existing simple-command path.
        if should_use_iterative_gui_goal(command, None):
            iterative_result = _run_iterative_gui_goal(command, follow_up_answer)
            if _collect_execution_result:
                return iterative_result
            return

        parsed = parse_command(
            command_lower
        )

        # -------------------------
        # Grammar Commands
        # -------------------------

        if isinstance(parsed, dict) and "handler" in parsed:

            return await _enqueue_command_event(
                {
                    "type": "command",
                    "command": command_lower,
                    "handler": parsed["handler"],
                    "args": parsed["args"],
                },
                collect_result=_collect_execution_result,
            )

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

        if fixed_command_key in COMMANDS:

            log_action(
                fixed_command_key
            )

            return await _enqueue_command_event(
                {
                    "type": "fixed_command",
                    "command": fixed_command_key,
                    "handler": COMMANDS[fixed_command_key],
                },
                collect_result=_collect_execution_result,
            )

        # -------------------------
        # Parsed Commands
        # -------------------------

        if command_key in PARSED_COMMANDS:

            return await _enqueue_command_event(
                {
                    "type": "command",
                    "command": command_lower,
                    "handler": PARSED_COMMANDS[command_key],
                    "args": args,
                },
                collect_result=_collect_execution_result,
            )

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

            return plan if _collect_execution_result else None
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

            return plan if _collect_execution_result else None

        # Keep the plan-based fallback for browser tasks identified by the planner.
        if should_use_iterative_gui_goal(command, plan):
            iterative_result = _run_iterative_gui_goal(command, follow_up_answer)
            if _collect_execution_result:
                return iterative_result
            return

        if not plan:

            print(
                "\nAssistant:"
            )

            print(
                "I could not create a valid plan."
            )

            return {"status": "not_executed", "reason": "No valid plan."} if _collect_execution_result else None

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

            return {"status": "unsupported", "reason": "Unsupported action."} if _collect_execution_result else None
            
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

            return {"status": "not_executed", "reason": message} if _collect_execution_result else None


        

        response_agent = (
            ResponseAgent()
        )

        

        execution_results = []
        for step in plan.tasks:

            result = execute_intent(
                step
            )
            execution_results.append(result)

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

                return result if _collect_execution_result else None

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
                result.get("status") in ("failed", "unverified", "uncertain")
                or result.get("success") is False
                or result.get("verified") is False
            ):
                break

        if _collect_execution_result:
            failed = any(
                isinstance(item, dict)
                and (
                    item.get("status") in ("failed", "unverified", "uncertain")
                    or item.get("success") is False
                    or item.get("verified") is False
                )
                for item in execution_results
            )
            return {
                "status": "failed_or_unverified" if failed else "result_captured",
                "results": execution_results,
            }

    except Exception as e:

        print(
            f"Error: {e}"
        )

        log_error(
            str(e)
        )
        if _collect_execution_result:
            return {
                "status": "failed",
                "success": False,
                "error": f"{type(e).__name__}: {e}",
            }
