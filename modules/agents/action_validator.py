from core.capability_registry_v2 import get_capability_definition
from core.capability_contracts import LEGACY_ACTION_CONTRACTS


class ActionValidator:

    def __init__(self, definition_getter=None):
        self.definition_getter = definition_getter or get_capability_definition

    @staticmethod
    def result(valid, status, reason):
        return {
            "valid": valid,
            "status": status,
            "reason": reason,
        }

    @staticmethod
    def is_legacy_action(intent, target):
        return (intent, target) in LEGACY_ACTION_CONTRACTS

    def validate(self, action):
        if not isinstance(action, dict):
            if action is None:
                return self.result(False, "invalid", "Action is missing.")

            action = {
                "intent": getattr(action, "intent", None),
                "target": getattr(action, "target", None),
                "query": getattr(action, "query", None),
            }

        intent = action.get("intent")
        target = action.get("target")

        if not isinstance(intent, str) or not intent.strip():
            return self.result(False, "invalid", "Invalid intent.")

        if target is not None and (
            not isinstance(target, str) or not target.strip()
        ):
            return self.result(False, "invalid", "Invalid target.")

        definition = self.definition_getter(intent, target)

        if definition is None:
            schema = LEGACY_ACTION_CONTRACTS.get((intent, target))
            if schema is None:
                return self.result(
                    False, "unsupported", "Capability not registered."
                )
        else:
            schema = definition.get("parameters")

        if schema is None:
            return self.result(
                False, "unvalidated", "Parameter contract not declared."
            )

        if not isinstance(schema, dict):
            return self.result(False, "invalid_schema", "Invalid schema.")

        for name, rule in schema.items():
            if not isinstance(rule, dict):
                return self.result(False, "invalid_schema", f"Invalid rule: {name}")

            value = action.get(name)

            if value is None:
                if rule.get("required", False):
                    return self.result(
                        False, "invalid", f"Missing parameter: {name}"
                    )
                continue

            expected = rule.get("type", "string")

            if expected == "string":
                if not isinstance(value, str):
                    return self.result(False, "invalid", f"{name} must be a string.")

                if not rule.get("allow_empty", False) and not value.strip():
                    return self.result(False, "invalid", f"{name} cannot be empty.")

            elif expected == "integer":
                if isinstance(value, bool) or not isinstance(value, int):
                    return self.result(False, "invalid", f"{name} must be an integer.")

            elif expected == "number":
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    return self.result(False, "invalid", f"{name} must be numeric.")

            elif expected == "boolean":
                if not isinstance(value, bool):
                    return self.result(False, "invalid", f"{name} must be boolean.")

            else:
                return self.result(
                    False, "invalid_schema", f"Unsupported type: {expected}"
                )

            if isinstance(value, str):
                allowed = rule.get("allowed_values", [])

                if allowed and value not in allowed:
                    try:
                        integer_allowed = (
                            rule.get("allow_integer", False)
                            and str(int(value)) == value
                        )
                    except ValueError:
                        integer_allowed = False

                    if not integer_allowed:
                        return self.result(
                            False, "invalid", f"Invalid value for {name}."
                        )

                split = rule.get("split")

                if split:
                    delimiter = split.get("delimiter", "|")
                    parts = value.split(delimiter, split.get("maxsplit", 1))
                    expected_parts = split.get("parts", [])

                    if expected_parts:
                        if len(parts) != len(expected_parts):
                            return self.result(
                                False, "invalid",
                                f"{name} has an invalid number of parts."
                            )
                    elif len(parts) < split.get("min_parts", 0):
                        return self.result(
                            False, "invalid",
                            f"{name} has too few parts."
                        )

                    if (
                        not split.get("allow_empty_parts", True)
                        and any(not part.strip() for part in parts)
                    ):
                        return self.result(
                            False, "invalid",
                            f"{name} contains an empty part."
                        )

                    for part, part_rule in zip(parts, expected_parts):
                        if (
                            not part_rule.get("allow_empty", False)
                            and not part.strip()
                        ):
                            return self.result(
                                False, "invalid",
                                f"{part_rule.get('name', 'Part')} cannot be empty."
                            )

        return self.result(
            True, "valid", "Action satisfies its registered contract."
        )
