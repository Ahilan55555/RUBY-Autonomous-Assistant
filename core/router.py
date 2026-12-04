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
from core.screen_observe_router import is_screen_observation_request
from core.browser_observe_router import is_browser_observation_request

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
import re
import time
import threading
from types import SimpleNamespace

from modules.llm.classifier_client import (
    classify,
    decompose_mixed,
    mixed_chat_contains_environment_action,
)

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




def _observe_browser_for_response(command):
    """Collect a fresh verified Firefox observation for a read-only question."""
    from modules.agents.iterative_gui import IterativeGUIObserver

    try:
        raw_observation = IterativeGUIObserver().observe()
    except Exception as exc:
        return {
            "success": False,
            "verified": False,
            "status": "failed",
            "error": (
                "I could not inspect the current Firefox page. "
                f"Observation raised {type(exc).__name__}."
            ),
        }

    success = getattr(raw_observation, "success", False) is True
    identity_verified = (
        getattr(raw_observation, "identity_verified", False) is True
    )

    if not success or not identity_verified:
        uncertainties = getattr(raw_observation, "uncertainties", []) or []
        detail = " ".join(str(item) for item in uncertainties[:4]).strip()
        message = "I could not safely verify and read the current Firefox page."
        if detail:
            message += " " + detail
        return {
            "success": False,
            "verified": False,
            "status": "failed",
            "error": message,
        }

    # Convert the Observation object into a small, purpose-built payload.
    # Never pass the raw accessibility tree or form/input state to the LLM.
    raw_tree = getattr(raw_observation, "accessibility_tree", None) or []
    elements = []
    for item in raw_tree:
        if not isinstance(item, dict):
            continue
        text_value = str(
            item.get("name") or item.get("text") or item.get("label") or ""
        ).strip()
        if not text_value:
            continue
        elements.append({
            "text": text_value[:240],
            "role": str(item.get("role") or "unknown")[:80],
            "source": str(item.get("source") or "accessibility")[:40],
        })
        if len(elements) >= 120:
            break

    window_title = str(
        getattr(raw_observation, "window_title", None)
        or getattr(raw_observation, "document_name", None)
        or "Mozilla Firefox"
    )
    observation = {
        "source": "browser",
        "success": True,
        "identity_verified": True,
        "identity_verification_reason": str(
            getattr(raw_observation, "identity_verification_reason", "") or ""
        )[:500],
        "url": str(getattr(raw_observation, "url", None) or "")[:1200],
        "page_title": str(getattr(raw_observation, "page_title", None) or "")[:300],
        "window_title": window_title[:300],
        "window": {"title": window_title[:300]},
        "active_app": "Firefox",
        "elements": elements,
        "visible_text": [
            str(item).strip()[:240]
            for item in (getattr(raw_observation, "visible_text", []) or [])
            if str(item).strip()
        ][:120],
        "page_text": [
            str(item).strip()[:240]
            for item in (getattr(raw_observation, "page_text", []) or [])
            if str(item).strip()
        ][:80],
        "headings": [
            str(item).strip()[:240]
            for item in (getattr(raw_observation, "headings", []) or [])
            if str(item).strip()
        ][:40],
        "links": [
            str(item).strip()[:240]
            for item in (getattr(raw_observation, "links", []) or [])
            if str(item).strip()
        ][:80],
        "uncertainties": [
            str(item)[:300]
            for item in (getattr(raw_observation, "uncertainties", []) or [])[:12]
        ],
    }
    return {
        "success": True,
        "verified": True,
        "status": "verified",
        "observation": observation,
    }


def _respond_from_browser_observation(command):
    """Read the active browser page and synthesize an answer from its evidence."""
    result = _observe_browser_for_response(command)
    response = ResponseAgent().respond(result, user_request=command)
    return {
        "status": "browser_observed" if result.get("success") else "browser_observation_failed",
        "result": result,
        "response": response,
    }


async def _enqueue_command_event(event, collect_result=False):
    completion_future = None
    if collect_result:
        completion_future = asyncio.get_running_loop().create_future()
        event["_completion_future"] = completion_future

    await event_queue.put((5, event))

    if completion_future is not None:
        return await completion_future
    return None



def _mixed_decomposition_drops_gui_objectives(original_request, command_fragment):
    """Detect when MIXED decomposition omits required browser operations.

    This checks objective coverage, not whether the chat fragment is phrased as
    an imperative. For example, "What are the search results for math?" is a
    question grammatically, but it cannot be answered from a decomposition whose
    command is only "Open Google" when the original request also asked Ruby to
    search, open Videos, and play a numbered result.
    """
    import re

    if not isinstance(original_request, str) or not isinstance(command_fragment, str):
        return True

    original = " ".join(original_request.casefold().split())
    command = " ".join(command_fragment.casefold().split())
    if not original or not command:
        return True

    # Preserve the exact search phrase extracted by the iterative planner.
    requested_query = IterativeGUIPlanner._extract_explicit_search_query(original_request)
    command_query = IterativeGUIPlanner._extract_explicit_search_query(command_fragment)
    def normalize_query(value):
        text = " ".join(str(value or "").split()).casefold()
        # Strip an answer-only clause that a MIXED decomposition may leave
        # outside the executable search command.
        text = re.split(
            r"\s+(?:and|then)(?:\s+after\s+that)?\s+"
            r"(?:summari[sz]e|describe|explain|report|tell\s+me|list)\b",
            text,
            maxsplit=1,
        )[0]
        return text.strip(" ,;.")

    if requested_query and normalize_query(requested_query) != normalize_query(command_query):
        return True

    # Preserve an explicitly requested Google/YouTube Videos filter operation.
    video_filter_pattern = re.compile(
        r"\b(?:videos?\s+(?:section|tab|filter)|"
        r"(?:go|navigate|switch|open|select|click|choose)\s+(?:to\s+)?"
        r"(?:the\s+)?videos?\b)",
        re.IGNORECASE,
    )
    if video_filter_pattern.search(original_request) and not video_filter_pattern.search(command_fragment):
        return True

    # Keep the requested ordinal with the action clause, not in the chat clause.
    requested_ordinal = IterativeGUIPlanner._requested_video_ordinal(original_request)
    command_ordinal = IterativeGUIPlanner._requested_video_ordinal(command_fragment)
    if requested_ordinal is not None and command_ordinal != requested_ordinal:
        return True

    # If the original goal requires playback, the command fragment must retain it.
    requests_playback = bool(re.search(r"\b(?:play|watch)\b", original))
    command_has_playback = bool(re.search(r"\b(?:play|watch)\b", command))
    if requests_playback and not command_has_playback:
        return True

    # Also preserve explicit scroll/pause/resume/download/upload operations.
    for action in ("scroll", "pause", "resume", "download", "upload"):
        if re.search(rf"\b{action}\b", original) and not re.search(rf"\b{action}\b", command):
            return True

    return False



def _mixed_chat_repeats_completed_gui_action(original_command, chat_text):
    """Narrowly detect a capability question repeating the just-executed GUI action."""
    import re
    if not isinstance(original_command, str) or not isinstance(chat_text, str):
        return False
    original = " ".join(original_command.casefold().split())
    chat = " ".join(chat_text.casefold().split())
    if not original or not chat:
        return False
    capability_question = bool(
        re.search(r"\b(?:can|could|would|are|is|do|does)\b", chat)
        and (re.search(r"\b(?:you|ruby)\b", chat) or re.search(r"\b(?:able|capable)\b", chat))
    )
    shared_action = any(
        re.search(rf"\b{word}\b", original) and re.search(rf"\b{word}\b", chat)
        for word in ("play", "watch", "pause", "resume", "open", "search", "click", "control")
    )
    media_context = any(x in original or x in chat for x in ("video", "youtube", "media player", "browser", "firefox"))
    return capability_question and shared_action and media_context


def _mixed_action_success_response(original_command, action_result):
    """Return a deterministic response only for a verified completed action."""
    import re
    if not isinstance(action_result, dict) or action_result.get("status") != "completed":
        return None
    verified = action_result.get("goal_verification")
    if not isinstance(verified, dict) or verified.get("status") != "success":
        return None
    evidence = verified.get("evidence")
    evidence = evidence if isinstance(evidence, dict) else {}
    request = str(original_command or "").casefold()
    if re.search(r"\b(?:play|watch)\b", request) and re.search(r"\b(?:video|youtube|media)\b", request) and evidence.get("pause_control") is True:
        title = evidence.get("result_name")
        if isinstance(title, str) and title.strip():
            return f"Done — I started playback of '{title.strip()}' and verified that the video is playing in Firefox."
        return "Done — I started playback of the video in Firefox and verified that it is playing."
    return "Done — I completed the requested browser action and verified its result."


async def _run_mixed_request(original_command, command_text, chat_text):
    """Execute the action clause, then answer without contradicting its outcome."""
    action_result = await handle_command(command_text, _internal=True, _collect_execution_result=True)
    extra_context = {
        "original_request": original_command,
        "executed_command": command_text,
        "action_result": action_result,
    }
    browser_result = None
    repeated_action_response = None
    if _mixed_chat_repeats_completed_gui_action(original_command, chat_text):
        repeated_action_response = _mixed_action_success_response(original_command, action_result)
    if repeated_action_response is not None:
        # A verified action outcome takes precedence over generic capability
        # wording or a read-only browser-observation classification.
        response = repeated_action_response
    elif is_browser_observation_request(chat_text):
        browser_result = _respond_from_browser_observation(chat_text)
        response = browser_result["response"]
    else:
        response = chat_agent.reply(chat_text, extra_context=extra_context)
    print("\nAssistant:\n")
    print(response)
    threading.Thread(target=speak, args=(response,), daemon=True).start()
    return {"status": "mixed_completed", "action_result": action_result, "response": response}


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

        if not _internal and is_browser_observation_request(command):
            save_command(command)
            store_experience(command)
            print("[Request Classification] COMMAND (deterministic browser.observe route)")
            browser_result = _respond_from_browser_observation(command)
            response = browser_result["response"]
            print("\nAssistant:\n")
            print(response)
            threading.Thread(target=speak, args=(response,), daemon=True).start()
            return browser_result

        # Explicit screen-observation requests are routed deterministically.
        # Do not let the chat classifier or free-form planner reinterpret them.
        if is_screen_observation_request(command):
            save_command(command)
            store_experience(command)
            print(
                "[Request Classification] COMMAND "
                "(deterministic screen.observe route)"
            )

            observation_task = SimpleNamespace(
                intent="screen",
                target="observe",
                query=None,
            )
            result = execute_intent(observation_task)
            response = ResponseAgent().respond(result, user_request=command)

            print("\nAssistant:\n")
            print(response)
            threading.Thread(
                target=speak,
                args=(response,),
                daemon=True,
            ).start()

            return {
                "status": "screen_observed",
                "result": result,
                "response": response,
            }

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

                # A decomposer must not turn a later UI operation into a
                # conversational request. For browser goals, preserve the
                # original request and let the observe-act-observe controller
                # plan every action against the same complete goal.
                if (
                    should_use_iterative_gui_goal(command, None)
                    and (
                        mixed_chat_contains_environment_action(parts["chat"])
                        or _mixed_decomposition_drops_gui_objectives(
                            command,
                            parts.get("command", ""),
                        )
                    )
                ):
                    print(
                        "[MIXED ROUTING GUARD] The chat fragment contains an "
                        "unexecuted computer action. Preserving the original "
                        "goal for the browser controller."
                    )
                    request_type = "COMMAND"
                else:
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

        if (
            isinstance(plan, dict)
            and plan.get("status") == "unsupported"
        ):
            message = (
                plan.get("message")
                or "Ruby could not map that request to an available action."
            )
            print("\nAssistant:\n")
            print(message)
            threading.Thread(
                target=speak,
                args=(message,),
                daemon=True
            ).start()
            return (
                {"status": "unsupported", "reason": message, "message": message}
                if _collect_execution_result
                else None
            )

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
