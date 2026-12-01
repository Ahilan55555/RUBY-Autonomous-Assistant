"""Deterministic GUI simulation and independent ground-truth ledger."""

from collections import defaultdict
from copy import deepcopy


class GroundTruthLedger:

    def __init__(self):
        self.events = []

    def record(self, action_id, attempt, applied, before, after):
        self.events.append({
            "action_id": action_id,
            "attempt": attempt,
            "effect_applied": applied,
            "state_before": before,
            "state_after": after,
        })

    def effect_count(self, action_id):
        return sum(
            event["effect_applied"]
            for event in self.events
            if event["action_id"] == action_id
        )

    def duplicate_effects(self):
        counts = defaultdict(int)

        for event in self.events:
            if event["effect_applied"]:
                counts[event["action_id"]] += 1

        return sum(max(count - 1, 0) for count in counts.values())


class MockGUIEnvironment:

    def __init__(
        self,
        execution_faults=None,
        observation_faults=None,
    ):
        self.counter = 0
        self.version = 0
        self.observation_sequence = 0

        self.ledger = GroundTruthLedger()

        self.execution_faults = execution_faults or {}
        self.observation_faults = observation_faults or {}

        self.attempts = defaultdict(int)
        self.last_action_id = None
        self.pre_action_snapshot = self.snapshot()
        self.delayed_observation_pending = False

    def snapshot(self):
        return {
            "success": True,
            "counter": self.counter,
            "version": self.version,
            "observation_sequence": self.observation_sequence,
        }

    def execute(self, action):
        if not isinstance(action, dict):
            return {"success": False, "error": "Invalid action"}

        action_id = action.get("action_id")

        if not isinstance(action_id, str) or not action_id.strip():
            return {"success": False, "error": "Missing action_id"}

        if action.get("operation") != "increment":
            return {"success": False, "error": "Unsupported operation"}

        self.last_action_id = action_id
        self.attempts[action_id] += 1

        attempt = self.attempts[action_id]

        self.pre_action_snapshot = self.snapshot()

        profiles = self.execution_faults.get(action_id, [])
        profile = (
            profiles[attempt - 1]
            if attempt <= len(profiles)
            else {}
        )

        before = self.counter
        applied = profile.get("apply_effect", True)

        if applied:
            amount = action.get("amount", 1)

            if isinstance(amount, bool) or not isinstance(amount, int):
                return {"success": False, "error": "Invalid amount"}

            self.counter += amount
            self.version += 1

        self.ledger.record(
            action_id,
            attempt,
            applied,
            before,
            self.counter,
        )

        acknowledgement = profile.get("acknowledgement", "success")

        if acknowledgement == "success":
            return {
                "success": True,
                "acknowledgement": "received",
                "action_id": action_id,
            }

        if acknowledgement == "failure":
            return {
                "success": False,
                "acknowledgement": "received",
                "action_id": action_id,
                "error": "Execution reported failure",
            }

        if acknowledgement == "lost":
            return {
                "success": False,
                "acknowledgement": "lost",
                "action_id": action_id,
                "error": "Acknowledgement lost",
            }

        return {
            "success": False,
            "acknowledgement": "invalid",
            "error": "Unknown acknowledgement fault",
        }

    def observe(self):
        self.observation_sequence += 1
        action_id = self.last_action_id

        if self.delayed_observation_pending:
            self.delayed_observation_pending = False
            return self.snapshot()

        profiles = self.observation_faults.get(action_id, [])

        mode = profiles.pop(0) if profiles else "fresh"

        if mode == "fresh":
            return self.snapshot()

        if mode == "stale":
            return deepcopy(self.pre_action_snapshot)

        if mode == "unavailable":
            return {
                "success": False,
                "error": "Observation unavailable",
            }

        if mode == "delayed":
            self.delayed_observation_pending = True
            return deepcopy(self.pre_action_snapshot)

        return {
            "success": False,
            "error": "Unknown observation fault",
        }
