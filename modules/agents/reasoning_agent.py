TEXT_INPUT_ROLES = {

    "entry",

    "combo box"

}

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

    def find_best_element(
        self,
        elements,
        role=None,
        text=None
    ):

        candidates = elements

        if role == "text_input":

            candidates = [

                e

                for e in candidates

                if e["role"] in TEXT_INPUT_ROLES

            ]

        elif role is not None:

            candidates = [

                e

                for e in candidates

                if e["role"] == role

            ]

        if text is not None:

            text = text.lower()

            candidates = [

                e

                for e in candidates

                if text in e["name"].lower()

            ]

        best = None

        best_score = -1

        print("\n========== CANDIDATES ==========")

        for e in candidates:
            print(
                e["role"],
                " | ",
                e["name"]
            )

        print("===============================\n")

        for element in candidates:

            score = 0

            bounds = element["bounds"]

            states = " ".join(
                element["states"]
            ).lower()

            name = element["name"].lower()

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

            # ----------------------------------
            # Semantic Scoring
            # ----------------------------------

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

            print(
                f"{element['name']} -> {score}"
            )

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
        # Literal visible-text matching
        # ---------------------------------

        for element in elements:

            name = (
                element.get("name")
                or ""
            ).strip()

            if (
                name.lower() == target
                and element.get("bounds")
                and element.get("states")
            ):

                states = " ".join(
                    str(state).lower()
                    for state in element.get("states", [])
                )

                if (
                    "showing" in states
                    and "visible" in states
                    and "enabled" in states
                ):

                    print(
                        "\n========== LITERAL TARGET =========="
                    )

                    print(
                        "Target:",
                        target
                    )

                    print(
                        "Matched:",
                        name
                    )

                    print(
                        "Role:",
                        element.get("role")
                    )

                    print(
                        "====================================\n"
                    )

                    return {
                        "success": True,
                        "element": element,
                        "semantic": "literal_text",
                        "score": 200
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

            if bounds is None:
                continue

            if bounds["width"] <= 0:
                continue

            if bounds["height"] <= 0:
                continue

            if "showing" not in state_text:
                continue

            if "visible" not in state_text:
                continue

            if "enabled" not in state_text:
                continue
            # ---------------------------------
            # Require positive semantic evidence
            # ---------------------------------

            if semantic in {
                "search_button",
                "send_button"
            }:

                semantic_matches = []

                for element in candidates:

                    name = (
                        element.get("name") or ""
                    ).lower()

                    if any(
                        keyword in name
                        for keyword in keywords
                    ):

                        semantic_matches.append(
                            element
                        )

                if not semantic_matches:

                    return {
                        "success": False,
                        "ambiguous": False,
                        "error": (
                            f"No explicit semantic match "
                            f"found for '{target}'"
                        )
                    }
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