TEXT_INPUT_ROLES = {
    "entry",
    "combo box",
    "text input",
    "textbox",
    "text box",
    "searchbox",
    "search box",
}


ACCESSIBLE_INTERACTIVE_ROLES = {
    "push button",
    "toggle button",
    "button",
    "menu item",
    "link",
    "check box",
    "radio button",
    "tab",
    "page tab",
}


def _normalize_accessible_label(label):
    """Remove only a trailing one-letter keyboard hint, e.g. ``Pause (k)``."""
    normalized = str(label or "").strip()
    if normalized.endswith(")") and " (" in normalized:
        base, suffix = normalized.rsplit(" (", 1)
        shortcut = suffix[:-1].strip()
        if len(shortcut) == 1 and shortcut.isalpha():
            return base.strip().casefold()
    return normalized.casefold()

SEMANTIC_TARGETS = {

    "search_button": {
        "roles": {
            "push button"
        },
        "keywords": [
            "search",
            "find"
        ]
    },

    "send_button": {
        "roles": {
            "push button"
        },
        "keywords": [
            "send",
            "submit"
        ]
    },

    "search_box": {
        "roles": {
            "entry",
            "combo box"
        },
        "keywords": [
            "search",
            "find",
            "query"
        ]
    },

    "text_box": {
        "roles": {
            "entry",
            "combo box"
        },
        "keywords": []
    },

    "button": {
        "roles": {
            "push button"
        },
        "keywords": []
    }
}

class ReasoningAgent:

    @staticmethod
    def _valid_bounds(bounds):
        """Check that accessibility bounds contain valid geometry."""
        if not isinstance(bounds, dict):
            return False

        required = ("x", "y", "width", "height")

        if any(key not in bounds for key in required):
            return False

        values = [bounds[key] for key in required]

        # bool is a subclass of int, so reject it explicitly.
        if any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            for value in values
        ):
            return False

        x, y, width, height = values

        # Reject NaN and infinity as well as invalid dimensions.
        import math

        if not all(math.isfinite(value) for value in values):
            return False

        return width > 0 and height > 0

    def find_best_element(
        self,
        elements,
        role=None,
        text=None,
        exact=False,
        require_unique=False,
    ):
        if not isinstance(elements, (list, tuple)):
            return None

        requested_text = text.casefold() if isinstance(text, str) else None
        candidates = []

        for element in elements:
            if not isinstance(element, dict):
                continue

            element_role = element.get("role")
            name = element.get("name")
            bounds = element.get("bounds")
            states = element.get("states")

            if not isinstance(element_role, str):
                continue

            if not isinstance(name, str):
                continue

            if not self._valid_bounds(bounds):
                continue

            if not isinstance(states, (list, tuple, set)):
                continue

            state_text = " ".join(str(state).lower() for state in states)

            # Require an element that is currently reported as interactive.
            if not all(
                state in state_text
                for state in ("showing", "visible", "enabled")
            ):
                continue

            normalized_role = element_role.strip().casefold().replace("_", " ")
            if role == "text_input":
                if normalized_role not in TEXT_INPUT_ROLES:
                    continue
            elif role is not None and normalized_role != str(role).strip().casefold().replace("_", " "):
                continue

            if requested_text is not None:
                normalized_name = " ".join(name.casefold().split())
                normalized_requested = " ".join(requested_text.split())
                if exact:
                    if normalized_name != normalized_requested:
                        continue
                elif normalized_requested not in normalized_name:
                    continue

            candidates.append(element)

        if not candidates:
            return None

        if exact and require_unique and len(candidates) != 1:
            return None

        best = None
        best_score = float("-inf")

        print("\n========== CANDIDATES ==========")
        for element in candidates:
            print(element["role"], " | ", element["name"])
        print("===============================\n")

        for element in candidates:
            score = 0
            bounds = element["bounds"]
            states = " ".join(str(state).lower() for state in element["states"])
            name = element["name"].casefold()

            if "visible" in states:
                score += 10
            if "showing" in states:
                score += 10
            if "enabled" in states:
                score += 10
            if "editable" in states:
                score += 10
            if "focused" in states:
                score += 20

            if bounds["width"] > 300:
                score += 5
            if bounds["height"] > 20:
                score += 5
            if bounds["y"] < 300:
                score += 5

            if role == "text_input":
                if "search" in name:
                    score += 100
                if "search youtube" in name:
                    score += 100
                if "address" in name:
                    score += 80
                if "url" in name:
                    score += 80
                if "chat with chatgpt" in name:
                    score -= 200
                if "chatgpt" in name:
                    score -= 200
                if "prompt" in name:
                    score -= 100
                if "message" in name:
                    score -= 100

            print(f"{element['name']} -> {score}")

            if score > best_score:
                best_score = score
                best = element

        return best

    def find_best_textbox(
        self,
        elements
    ):

        return self.find_best_element(
            elements,
            role="text_input"
        )


    def find_best_button(
        self,
        elements,
        text=None
    ):

        return self.find_best_element(
            elements,
            role="push button",
            text=text
        )


    def find_best_link(
        self,
        elements,
        text=None
    ):

        return self.find_best_element(
            elements,
            role="link",
            text=text
        )
    def find_semantic_target(
        self,
        elements,
        target,
        action=None
    ):

        target = target.lower().strip()
                # ---------------------------------
        # Literal visible-text matching.
        # Prefer exact labels. Some applications append a keyboard shortcut
        # to an otherwise exact accessible name, e.g. YouTube's "Pause (k)".
        # Only normalize that narrow suffix form, and only for interactive roles.
        shortcut_candidates = []

        for element in elements:
            if not isinstance(element, dict):
                continue

            name = str(element.get("name") or "").strip()
            role = (
                str(element.get("role") or "")
                .strip()
                .casefold()
                .replace("_", " ")
            )
            bounds = element.get("bounds")
            states = element.get("states")

            if not bounds or not isinstance(states, (list, tuple, set)):
                continue

            state_text = " ".join(str(state).casefold() for state in states)
            if not all(
                required in state_text
                for required in ("showing", "visible", "enabled")
            ):
                continue

            if name.casefold() == target:
                print("\n========== LITERAL TARGET ==========")
                print("Target:", target)
                print("Matched:", name)
                print("Role:", element.get("role"))
                print("====================================\n")
                return {
                    "success": True,
                    "element": element,
                    "semantic": "literal_text",
                    "score": 200,
                }

            if (
                role in ACCESSIBLE_INTERACTIVE_ROLES
                and _normalize_accessible_label(name) == target
            ):
                shortcut_candidates.append(element)

        if len(shortcut_candidates) == 1:
            element = shortcut_candidates[0]
            print("\n========== LITERAL TARGET (SHORTCUT SUFFIX) ==========")
            print("Target:", target)
            print("Matched:", element.get("name"))
            print("Role:", element.get("role"))
            print("======================================================\n")
            return {
                "success": True,
                "element": element,
                "semantic": "literal_text_shortcut_suffix",
                "score": 198,
            }

        if len(shortcut_candidates) > 1:
            return {
                "success": False,
                "ambiguous": True,
                "error": (
                    f"Multiple visible controls matched '{target}' "
                    "after keyboard-shortcut normalization."
                ),
                "candidates": shortcut_candidates[:5],
            }

        print(
            "\n========== SEMANTIC REASONING INPUT =========="
        )

        print(
            "Requested target:",
            target
        )

        print(
            "Available elements:"
        )

        for element in elements:

            print(
                element.get("role"),
                "|",
                element.get("name"),
                "|",
                element.get("states")
            )

        print(
            "===============================================\n"
        )

        candidates = []

        # ---------------------------------
        # Determine semantic intent
        # ---------------------------------

        semantic = None

        if "search" in target and "button" in target:

            semantic = "search_button"

        elif "search" in target and (
            "box" in target
            or "field" in target
            or "input" in target
        ):

            semantic = "search_box"

        elif "send" in target and "button" in target:

            semantic = "send_button"

        elif "text" in target and (
            "box" in target
            or "field" in target
            or "input" in target
        ):

            semantic = "text_box"

        elif "button" in target:

            semantic = "button"

        if semantic is None:

            return {
                "success": False,
                "error": (
                    f"Unknown semantic target: "
                    f"{target}"
                )
            }

        definition = SEMANTIC_TARGETS[
            semantic
        ]

        allowed_roles = definition[
            "roles"
        ]

        keywords = definition[
            "keywords"
        ]

        # ---------------------------------
        # Candidate filtering
        # ---------------------------------

        for element in elements:

            role = (
                element.get("role")
                or ""
            ).lower()

            name = (
                element.get("name")
                or ""
            ).lower()

            bounds = element.get(
                "bounds"
            )

            states = element.get(
                "states"
            ) or []

            state_text = " ".join(
                str(state).lower()
                for state in states
            )

            if role not in allowed_roles:
                continue

            if not self._valid_bounds(bounds):
                continue

            if "showing" not in state_text:
                continue

            if "visible" not in state_text:
                continue

            if "enabled" not in state_text:
                continue
            # Require positive semantic evidence for search/send buttons.
            # Skip unrelated buttons instead of aborting the entire search.
            if semantic in {"search_button", "send_button"}:
                if not any(keyword in name for keyword in keywords):
                    continue
            # ---------------------------------
            # Score
            # ---------------------------------

            score = 0

            # Role match
            score += 30

            # Name semantics
            for keyword in keywords:

                if keyword in name:

                    score += 100

            # Exact semantic phrase
            if semantic in name:

                score += 100

            # Accessibility state
            if "focused" in state_text:

                score += 10

            # Interactive bounds
            if bounds["width"] > 20:
                score += 5

            if bounds["height"] > 10:
                score += 5

            # ---------------------------------
            # Semantic negative scoring
            # ---------------------------------

            if semantic == "search_button":

                if "sidebar" in name:
                    score -= 50

                if "model" in name:
                    score -= 50

                if "voice" in name:
                    score -= 50

                if "dictation" in name:
                    score -= 50

                if "file" in name:
                    score -= 50

                if "more" in name:
                    score -= 50


            elif semantic == "send_button":

                if "voice" in name:
                    score -= 50

                if "dictation" in name:
                    score -= 50

                if "file" in name:
                    score -= 50

                if "more" in name:
                    score -= 50


            elif semantic == "search_box":

                if "chatgpt" in name:
                    score -= 100

                if "message" in name:
                    score -= 100

                if "prompt" in name:
                    score -= 100


            elif semantic == "text_box":

                if "search" in name:
                    score -= 50

            candidates.append(
                (
                    score,
                    element
                )
            )

        # ---------------------------------
        # No candidates
        # ---------------------------------

        if not candidates:

            return {
                "success": False,
                "error": (
                    f"No semantic target found "
                    f"for '{target}'"
                )
            }

        # ---------------------------------
        # Rank
        # ---------------------------------

        candidates.sort(
            key=lambda item: item[0],
            reverse=True
        )

        best_score, best = candidates[0]

        # ---------------------------------
        # Confidence
        # ---------------------------------

        if len(candidates) > 1:

            second_score = candidates[1][0]

            confidence_gap = (
                best_score - second_score
            )

        else:

            confidence_gap = best_score

        print(
            "\n========== SEMANTIC TARGET =========="
        )

        print(
            "Target:",
            target
        )

        print(
            "Semantic:",
            semantic
        )

        for score, element in candidates:

            print(
                score,
                "|",
                element.get("role"),
                "|",
                element.get("name")
            )

        print(
            "Selected:",
            best.get("name")
        )

        print(
            "Confidence gap:",
            confidence_gap
        )

        print(
            "=====================================\n"
        )

        # ---------------------------------
        # Safety threshold
        # ---------------------------------

        if confidence_gap < 20:

            return {
                "success": False,
                "ambiguous": True,
                "error": (
                    f"Ambiguous target: "
                    f"'{target}'"
                ),
                "candidates": [
                    element
                    for _, element in candidates[:5]
                ]
            }

        return {
            "success": True,
            "element": best,
            "score": best_score,
            "semantic": semantic
        }