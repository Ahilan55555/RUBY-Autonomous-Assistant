import time
import uuid

from modules.agents.action_validator import ActionValidator

from collections.abc import Mapping
from dataclasses import asdict, is_dataclass

class GoalExecutionController:

    VALID_DECISIONS = {
        "execute",
        "goal_complete",
        "clarification",
        "unsupported",
    }

    VALID_VERIFICATION = {
        "success",
        "failure",
        "uncertain",
    }

    def __init__(
        self,
        planner,
        executor,
        observer,
        verifier,
        max_steps=30,
        action_validator=None,
    ):
        if max_steps < 1:
            raise ValueError("max_steps must be positive")

        self.planner = planner
        self.executor = executor
        self.observer = observer
        self.verifier = verifier
        self.max_steps = max_steps
        self.action_validator = action_validator or ActionValidator()
        self._last_observation_failure = None

    def _observe(self):
        try:
            raw_observation = self.observer.observe()

            if isinstance(raw_observation, Mapping):
                observation = dict(raw_observation)

            elif is_dataclass(raw_observation):
                observation = asdict(raw_observation)

            elif hasattr(raw_observation, "__dict__"):
                observation = vars(raw_observation).copy()

            else:
                self._last_observation_failure = {
                    "reason": "Observer returned an unsupported observation type."
                }
                return None

            if observation.get("success") is not True:
                uncertainties = observation.get("uncertainties", [])
                if not isinstance(uncertainties, (list, tuple)):
                    uncertainties = [str(uncertainties)]
                self._last_observation_failure = {
                    "identity_verification_reason": observation.get("identity_verification_reason"),
                    "uncertainties": [str(item)[:500] for item in uncertainties[:20]],
                    "success": observation.get("success"),
                }
                return None

            self._last_observation_failure = None
            return observation

        except Exception as exc:
            self._last_observation_failure = {
                "reason": f"Observation raised {type(exc).__name__}.",
            }
            print(
                "[GoalExecutionController] Observation failed:",
                type(exc).__name__,
                str(exc),
            )
            return None

    def _verification_status(self, result):
        if not isinstance(result, dict):
            return "uncertain"

        status = result.get("status")

        if status not in self.VALID_VERIFICATION:
            return "uncertain"

        return status

    def _finish(self, session, status, **extra):
        session["status"] = status

        result = {
            "status": status,
            "session": session,
        }

        result.update(extra)
        return result

    def _wait_for_numbered_video_navigation(self, task, after, execution_result):
        """Poll fresh observations briefly; never repeat the selected-result click."""
        if not (
            isinstance(task, dict)
            and task.get("intent") == "browser"
            and task.get("target") == "click_element"
            and isinstance(task.get("result_ordinal"), int)
            and not isinstance(task.get("result_ordinal"), bool)
            and task.get("result_ordinal") > 0
            and isinstance(task.get("result_href"), str)
            and task.get("result_href").strip()
            and isinstance(execution_result, dict)
            and execution_result.get("success") is True
        ):
            return after
        same_destination = getattr(self.verifier, "_same_video_destination", None)
        if not callable(same_destination):
            return after
        expected_href = task["result_href"].strip()
        def matches(observation):
            if not isinstance(observation, dict) or observation.get("success") is not True or observation.get("identity_verified") is not True:
                return False
            try:
                return same_destination(observation.get("url"), expected_href) is True
            except Exception:
                return False
        if matches(after):
            return after
        latest = after
        max_refreshes = 4
        for attempt in range(1, max_refreshes + 1):
            print("[GoalExecutionController] Waiting for selected video navigation:", f"refresh={attempt}/{max_refreshes}")
            time.sleep(0.35)
            candidate = self._observe()
            if candidate is None:
                continue
            latest = candidate
            if matches(latest):
                print(f"[GoalExecutionController] Selected video destination verified after refresh {attempt}.")
                return latest
        print(f"[GoalExecutionController] Selected video destination did not appear after {max_refreshes} bounded refreshes.")
        return latest

    def run(self, goal):

        if not isinstance(goal, str) or not goal.strip():
            return {
                "status": "invalid_goal",
                "error": "A non-empty goal is required.",
            }

        self._last_observation_failure = None

        session = {
            "session_id": uuid.uuid4().hex,
            "goal": goal,
            "status": "in_progress",
            "step_count": 0,
            "max_steps": self.max_steps,
            "completed_steps": [],
            "failed_steps": [],
            "action_history": [],
            "current_observation": None,
            "last_action": None,
            "last_verification": None,
            "remaining_goal": goal,
            "last_validation": None,
            "rejected_actions": [],
        }

        observation = self._observe()

        if observation is None:
            return self._finish(
                session,
                "uncertain",
                reason="Initial environment observation failed.",
                observation_failure=self._last_observation_failure,
            )

        session["current_observation"] = observation

        while session["step_count"] < self.max_steps:

            # 1. Ask the planner for the next decision.
            try:
                decision = self.planner.next_decision(
                    goal,
                    session,
                    observation,
                )
            except Exception as exc:
                return self._finish(
                    session,
                    "planner_error",
                    error=str(exc),
                )

            if not isinstance(decision, dict):
                return self._finish(
                    session,
                    "invalid_decision",
                    reason="Planner did not return a dictionary.",
                )

            decision_type = decision.get("decision")

            if decision_type not in self.VALID_DECISIONS:
                return self._finish(
                    session,
                    "invalid_decision",
                    reason="Unknown planner decision.",
                )

            # 2. Handle terminal and user-interaction decisions.
            if decision_type == "goal_complete":

                try:
                    goal_verification = self.verifier.verify_goal(
                        goal,
                        observation,
                        session,
                    )
                except Exception:
                    goal_verification = {"status": "uncertain"}

                status = self._verification_status(
                    goal_verification
                )

                if status == "success":
                    return self._finish(
                        session,
                        "completed",
                        summary=decision.get("summary", ""),
                        goal_verification=goal_verification,
                    )

                if status == "failure":
                    return self._finish(
                        session,
                        "goal_not_completed",
                        goal_verification=goal_verification,
                    )

                return self._finish(
                    session,
                    "uncertain",
                    goal_verification=goal_verification,
                )

            if decision_type == "clarification":
                return self._finish(
                    session,
                    "clarification",
                    question=decision.get("question", ""),
                )

            if decision_type == "unsupported":
                return self._finish(
                    session,
                    "unsupported",
                    reason=decision.get("reason", ""),
                )

            # 3. Validate the proposed action structure.
            task = decision.get("task")

            if not isinstance(task, dict):
                return self._finish(
                    session,
                    "invalid_action",
                    reason="Planner task must be a dictionary.",
                )

            if not all(
                isinstance(task.get(key), str)
                and task[key].strip()
                for key in ("intent", "target")
            ):
                return self._finish(
                    session,
                    "invalid_action",
                    reason="Task intent or target is missing.",
                )

            # Validate the action before it reaches the executor.
            try:
                validation = self.action_validator.validate(task)
            except Exception as exc:
                validation = {
                    "valid": False,
                    "status": "validator_error",
                    "reason": str(exc),
                }

            session["last_validation"] = validation

            if (
                not isinstance(validation, dict)
                or validation.get("valid") is not True
            ):
                session["rejected_actions"].append({
                    "task": task,
                    "validation": validation,
                    "execution_attempted": False,
                })

                return self._finish(
                    session,
                    "invalid_action",
                    validation=validation,
                    reason=(
                        validation.get("reason", "Action validation failed.")
                        if isinstance(validation, dict)
                        else "Invalid validator response."
                    ),
                )

            # Preserve the observation before execution.
            before = observation

            # 4. Execute exactly one action in the same desktop window
            # that produced the verified pre-action observation. The internal
            # window binding is metadata for the executor, not an LLM parameter.
            execution_task = dict(task)
            expected_window_id = before.get("window_id")
            if expected_window_id is not None:
                execution_task["_expected_window_id"] = expected_window_id

            try:
                execution_result = self.executor.execute(execution_task)

                if not isinstance(execution_result, dict):
                    execution_result = {
                        "success": False,
                        "error": "Invalid executor response.",
                    }

            except Exception as exc:
                execution_result = {
                    "success": False,
                    "error": str(exc),
                    "exception": True,
                }

            session["step_count"] += 1
            session["last_action"] = task

            # 5. Observe the environment after execution.
            after = self._observe()
            # Wait briefly for the selected video destination if Firefox still
            # exposes the pre-navigation page. This never repeats the click.
            after = self._wait_for_numbered_video_navigation(task, after, execution_result)

            if after is None:
                verification = {
                    "status": "uncertain",
                    "reason": "Post-action observation failed.",
                }
            else:
                # 6. Verify independently of the executor response.
                try:
                    verification = self.verifier.verify_action(
                        task,
                        before,
                        after,
                        execution_result,
                    )
                except Exception as exc:
                    verification = {
                        "status": "uncertain",
                        "reason": str(exc),
                    }

            verification_status = self._verification_status(
                verification
            )
            verification_reason = (
                verification.get("reason", "")
                if isinstance(verification, dict)
                else "invalid verifier response"
            )
            print(
                "[GoalExecutionController] Step outcome:",
                f"step={session['step_count']}",
                f"action={task.get('intent')}/{task.get('target')}",
                f"executor_success={execution_result.get('success')}",
                f"verification={verification_status}",
                f"reason={verification_reason or 'none'}",
            )

            record = {
                "step": session["step_count"],
                "task": task,
                "validation": validation,
                "execution_result": execution_result,
                "verification": verification,
                "observation_available": after is not None,
            }

            session["action_history"].append(record)
            session["last_verification"] = verification

            if after is not None:
                observation = after
                session["current_observation"] = after

            # 7. Continue only when the action is verified.
            if verification_status == "success":
                session["completed_steps"].append(record)

                session["remaining_goal"] = decision.get(
                    "remaining_goal",
                    session["remaining_goal"],
                )

                # Check the overall goal after each verified action. This avoids
                # an unnecessary planner/LLM round-trip when the action itself
                # has already satisfied the goal (e.g. verified video playback).
                try:
                    post_action_goal_verification = self.verifier.verify_goal(
                        goal,
                        observation,
                        session,
                    )
                except Exception as exc:
                    post_action_goal_verification = {
                        "status": "uncertain",
                        "reason": str(exc),
                    }

                if (
                    self._verification_status(post_action_goal_verification)
                    == "success"
                ):
                    return self._finish(
                        session,
                        "completed",
                        summary="Goal verified after successful action.",
                        goal_verification=post_action_goal_verification,
                    )

                continue

            if verification_status == "failure":
                session["failed_steps"].append(record)

                return self._finish(
                    session,
                    "failed",
                    reason="Action failure was verified.",
                )

            # Never blindly retry an uncertain action.
            return self._finish(
                session,
                "uncertain",
                reason="Action outcome could not be established.",
            )

        return self._finish(
            session,
            "max_steps_exceeded",
            reason="Execution step limit reached.",
        )
