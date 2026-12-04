from datetime import datetime, timezone

import re

from core.plan import Plan
from core.decision import Decision
from core.task import Task
from core.action import Action
from core.action_queue import ActionQueue
from core.world_state import get_state
from modules.capabilities.base import Capability
from modules.automation.mouse_controller import scroll
from modules.perception.manager import PerceptionManager
from modules.agents.reasoning_agent import ReasoningAgent
from modules.agents.ui_agent import UIAgent
from modules.automation.screen_actions import (
    click_text,
    double_click_text,
    right_click_text,
    type_at_text
)


class ScreenCapability(Capability):

    def __init__(self):

        self.perception = PerceptionManager()

        self.reasoner = ReasoningAgent()

        self.ui_agent = UIAgent()

        self.last_execution = None
        self._requested_target = None
        self._last_observation = None
        
    def prepare(self, step, mission):
        # Clear evidence from any previous capability invocation.
        self.last_execution = None



    def build_plan(
        self,
        step,
        mission
    ):

        target = step.target
        self._requested_target = target
        self._last_observation = None

        # ---------------------------------
        # READ-ONLY SCREEN OBSERVATION
        # ---------------------------------

        if target == "observe":

            task = Task(
                name="Observe Screen",
                capability="screen.observe",
                parameters={}
            )

            plan = Plan(
                goal="Observe current screen"
            )

            plan.add_task(task)
            return plan

        # ---------------------------------
        # SCROLL
        # ---------------------------------

        if target == "scroll":

            direction = (
                step.query
                .lower()
                .strip()
            )

            if direction == "down":

                amount = -5

            elif direction == "up":

                amount = 5

            else:

                try:

                    amount = int(direction)

                except ValueError:

                    return None

            queue = ActionQueue()

            queue.add(
                Action(
                    action="scroll",
                    amount=amount
                )
            )

            task = Task(
                name="Scroll",
                action_queue=queue
            )

            plan = Plan(
                goal="Scroll screen"
            )

            plan.add_task(
                task
            )

            return plan


        # ---------------------------------
        # CLICK TEXT
        # ---------------------------------

        if target == "click_text":

            text = (
                step.query
                .strip()
            )

            if not text:
                return None

            task = Task(
                name="Click Text",
                capability="screen.click_text",
                parameters={
                    "text": text,
                    "app": getattr(
                        mission,
                        "app",
                        None
                    )
                }
            )

            plan = Plan(
                goal=f"Click '{text}'"
            )

            plan.add_task(
                task
            )

            return plan


        # ---------------------------------
        # DOUBLE CLICK TEXT
        # ---------------------------------

        if target == "double_click_text":

            text = (
                step.query
                .strip()
            )

            if not text:
                return None

            task = Task(
                name="Double Click Text",
                capability="screen.double_click_text",
                parameters={
                    "text": text
                }
            )

            plan = Plan(
                goal=f"Double click '{text}'"
            )

            plan.add_task(
                task
            )

            return plan


        # ---------------------------------
        # RIGHT CLICK TEXT
        # ---------------------------------

        if target == "right_click_text":

            text = (
                step.query
                .strip()
            )

            if not text:
                return None

            task = Task(
                name="Right Click Text",
                capability="screen.right_click_text",
                parameters={
                    "text": text
                }
            )

            plan = Plan(
                goal=f"Right click '{text}'"
            )

            plan.add_task(
                task
            )

            return plan


        # ---------------------------------
        # TYPE AT TEXT
        # ---------------------------------

        if target == "type_at_text":

            # Expected format:
            #
            # "textbox | text to type"
            #

            if "|" not in step.query:
                return None

            text_to_find, text_to_type = (
                step.query.split(
                    "|",
                    1
                )
            )

            text_to_find = text_to_find.strip()
            text_to_type = text_to_type.strip()

            if not text_to_find:
                return None

            task = Task(
                name="Type At Text",
                capability="screen.type_at_text",
                parameters={
                    "text_to_find": text_to_find,
                    "text_to_type": text_to_type
                }
            )

            plan = Plan(
                goal=f"Type into '{text_to_find}'"
            )

            plan.add_task(
                task
            )

            return plan


        return None


    def execute(
        self,
        task,
        mission
    ):

        capability = task.capability

        parameters = task.parameters

        # ---------------------------------
        # READ-ONLY SCREEN OBSERVATION
        # ---------------------------------

        if capability == "screen.observe":
            # The actual read happens in the pipeline's observe phase.
            # This execution step deliberately performs no UI action.
            return {
                "success": True,
                "read_only": True,
                "message": "Read-only screen observation requested."
            }

        # ---------------------------------
        # SCROLL
        # ---------------------------------

        if capability == "screen.scroll":

            return scroll(
                parameters.get(
                    "amount"
                )
            )


        # ---------------------------------
        # CLICK TEXT
        # ---------------------------------

        if capability == "screen.click_text":

            target = parameters.get(
                "text"
            )

            state = get_state()

            app_name = state.get(
                "active_app"
            )

            if not app_name:

                return {
                    "success": False,
                    "error": "No active application."
                }

            elements = self.perception.observe(
                app_name
            )

            semantic_result = (
                self.reasoner.find_semantic_target(
                    elements,
                    target,
                    action="click"
                )
            )

            if not semantic_result.get(
                "success",
                False
            ):

                return semantic_result

            element = semantic_result[
                "element"
            ]

            result = self.ui_agent.click(
                element
            )

            if result.get("success"):
                bounds = element.get("bounds") or {}
                self.last_execution = {
                    "kind": "accessible_click",
                    "requested_target": str(target),
                    "element_name": str(element.get("name") or ""),
                    "element_role": str(element.get("role") or ""),
                    "element_bounds": {
                        key: bounds.get(key)
                        for key in ("x", "y", "width", "height")
                    } if isinstance(bounds, dict) else {},
                    "execution_success": True,
                }
                result["verified"] = None
                result["method"] = "semantic_ui"
                result["target"] = target
                result["semantic"] = semantic_result.get("semantic")
                result["score"] = semantic_result.get("score")
            else:
                self.last_execution = {
                    "kind": "accessible_click",
                    "requested_target": str(target),
                    "execution_success": False,
                }

            return result


        # ---------------------------------
        # DOUBLE CLICK TEXT
        # ---------------------------------

        if capability == "screen.double_click_text":

            return double_click_text(
                parameters.get(
                    "text"
                )
            )


        # ---------------------------------
        # RIGHT CLICK TEXT
        # ---------------------------------

        if capability == "screen.right_click_text":

            return right_click_text(
                parameters.get(
                    "text"
                )
            )


        # ---------------------------------
        # TYPE AT TEXT
        # ---------------------------------

        if capability == "screen.type_at_text":

            return type_at_text(
                parameters.get(
                    "text_to_find"
                ),
                parameters.get(
                    "text_to_type"
                )
            )


        return {
            "success": False,
            "error": (
                f"Unknown screen capability: "
                f"{capability}"
            )
        }


    def observe(self):
        """Return a serializable, read-only observation of the foreground window."""
        try:
            snapshot = self.perception.observe_active_window()
        except Exception as exc:
            snapshot = {
                "success": False,
                "active_app": None,
                "window": None,
                "elements": [],
                "uncertainties": [
                    f"Active-window perception failed ({type(exc).__name__})."
                ],
            }

        if not isinstance(snapshot, dict):
            snapshot = {
                "success": False,
                "active_app": None,
                "window": None,
                "elements": [],
                "uncertainties": [
                    "Active-window perception returned an invalid result."
                ],
            }

        uncertainties = list(snapshot.get("uncertainties") or [])
        raw_elements = snapshot.get("elements") or []
        safe_elements = []
        visible_text = []
        seen_text = set()
        counts = {"accessibility": 0, "ocr": 0, "other": 0}

        for element in raw_elements:
            if not isinstance(element, dict):
                continue
            text = element.get("name")
            if not isinstance(text, str) or not text.strip():
                continue
            text = " ".join(text.split())

            role = element.get("role")
            role = role.strip() if isinstance(role, str) else "unknown"
            source = element.get("source")
            source = source.strip().lower() if isinstance(source, str) else "other"
            if source not in counts:
                source = "other"
            counts[source] += 1

            # Strip live AT-SPI proxies before the observation is serialized.
            safe_elements.append({
                "text": text,
                "role": role,
                "source": source,
            })
            normalized = text.casefold()
            if normalized not in seen_text:
                seen_text.add(normalized)
                visible_text.append(text)

        window = snapshot.get("window")
        if not isinstance(window, dict):
            window = None

        success = bool(snapshot.get("success") is True and safe_elements)
        result = {
            "success": success,
            "source": "screen",
            "read_only": True,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "active_app": snapshot.get("active_app"),
            "window": window,
            "visible_text": visible_text,
            "elements": safe_elements,
            "evidence_counts": counts,
            "uncertainties": uncertainties,
        }
        if not success:
            result["error"] = (
                "Ruby could not collect reliable content from the foreground window."
            )
        self._last_observation = result
        return result


    def interpret(self, observation):
        return observation


    @staticmethod
    def _normalized_control_name(name):
        text = " ".join(str(name or "").split()).casefold()
        return re.sub(r"\s+\([a-z]\)$", "", text)

    @staticmethod
    def _valid_visible_button(element):
        if not isinstance(element, dict):
            return False
        role = " ".join(str(element.get("role") or "").casefold().split())
        if role != "push button":
            return False
        states = element.get("states") or []
        if isinstance(states, str):
            states = [states]
        state_text = " ".join(str(state).casefold() for state in states)
        return all(token in state_text for token in ("showing", "visible", "enabled"))

    @staticmethod
    def _same_control_bounds(before_bounds, after_bounds, tolerance=10):
        if not isinstance(before_bounds, dict) or not isinstance(after_bounds, dict):
            return False
        for key in ("x", "y", "width", "height"):
            left, right = before_bounds.get(key), after_bounds.get(key)
            if (
                isinstance(left, bool) or isinstance(right, bool)
                or not isinstance(left, (int, float))
                or not isinstance(right, (int, float))
                or abs(left - right) > tolerance
            ):
                return False
        return True

    def _verify_media_toggle(self, observation):
        record = self.last_execution
        if (
            not isinstance(record, dict)
            or record.get("kind") != "accessible_click"
            or record.get("execution_success") is not True
        ):
            return None, None

        role = " ".join(str(record.get("element_role") or "").casefold().split())
        if role != "push button":
            return None, None

        before_label = self._normalized_control_name(record.get("element_name"))
        expected_after = {"pause": "play", "play": "pause"}.get(before_label)
        if expected_after is None or not isinstance(observation, (list, tuple)):
            return None, None

        before_bounds = record.get("element_bounds")
        expected_matches, unchanged_matches = [], []
        for element in observation:
            if not self._valid_visible_button(element):
                continue
            if not self._same_control_bounds(before_bounds, element.get("bounds")):
                continue
            after_label = self._normalized_control_name(element.get("name"))
            if after_label == expected_after:
                expected_matches.append(element)
            elif after_label == before_label:
                unchanged_matches.append(element)

        if len(expected_matches) == 1 and not unchanged_matches:
            element = expected_matches[0]
            return True, {
                "control_before": record.get("element_name"),
                "control_after": element.get("name"),
                "bounds": dict(element.get("bounds") or {}),
            }
        if unchanged_matches and not expected_matches:
            return False, {
                "control_before": record.get("element_name"),
                "control_after": unchanged_matches[0].get("name"),
                "reason": "The media control did not change state after the click.",
            }
        return None, None

    def decide(self, interpretation, mission):
        verified, evidence = self._verify_media_toggle(interpretation)

        class Decision:
            action = "continue"

        decision = Decision()
        decision.verified = verified
        decision.evidence = evidence
        if verified is True:
            decision.reason = "Media control state transition verified."
        elif verified is False:
            decision.reason = "Media control remained in its previous state."
        else:
            decision.reason = "Action was issued; post-action state remains unverified."
        return decision



    @staticmethod
    def _format_observation(observation):
        lines = ["Screen observation captured."]
        lines.append(f"Application: {observation.get('active_app') or 'Unknown'}")

        window = observation.get("window") or {}
        if window.get("title"):
            lines.append(f"Window: {window['title']}")

        elements = observation.get("elements") or []
        lines.append("Visible content:")
        if not elements:
            lines.append("- No readable text or accessible UI elements were detected.")
        else:
            for element in elements[:40]:
                source = element.get("source", "unknown")
                role = element.get("role", "unknown")
                text = element.get("text", "")
                lines.append(f"- [{source}/{role}] {text}")
            if len(elements) > 40:
                lines.append(
                    f"- ...and {len(elements) - 40} additional visible items."
                )

        counts = observation.get("evidence_counts") or {}
        lines.append(
            "Evidence: "
            f"{counts.get('accessibility', 0)} accessibility, "
            f"{counts.get('ocr', 0)} OCR, "
            f"{counts.get('other', 0)} other."
        )

        uncertainties = observation.get("uncertainties") or []
        if uncertainties:
            lines.append("Uncertainties:")
            lines.extend(f"- {item}" for item in uncertainties)

        return "\n".join(lines)


    def apply_result(self, mission, decision):
        result = {
            "action": decision.action,
            "reason": decision.reason,
            "verified": getattr(decision, "verified", None),
        }
        evidence = getattr(decision, "evidence", None)
        if evidence is not None:
            result["evidence"] = evidence
        return result



    def cleanup(
        self,
        mission
    ):

        pass