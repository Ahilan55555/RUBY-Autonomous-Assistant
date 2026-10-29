from core.observation import Observation


class ObservationBuilder:

    def build(
        self,
        elements,
        accessibility_elements=None,
        ocr_elements=None,
    ):
        observation = Observation()

        # Preserve the original interface when separate evidence is omitted.
        if accessibility_elements is None:
            accessibility_elements = [
                element for element in elements
                if element.get("source") == "accessibility"
            ]

            # Compatibility with older callers that provide elements
            # without source metadata.
            if not accessibility_elements:
                accessibility_elements = [
                    element for element in elements
                    if not element.get("source")
                ]

        if ocr_elements is None:
            ocr_elements = [
                element for element in elements
                if element.get("source") == "ocr"
            ]

        observation.accessibility_tree = accessibility_elements
        observation.ocr_text = list(dict.fromkeys(
            element.get("name", "").strip()
            for element in ocr_elements
            if element.get("name", "").strip()
        ))

        # Only accessibility evidence populates semantic webpage fields.
        for element in accessibility_elements:
            name = element.get("name", "")
            role = element.get("role", "").lower()

            if not name:
                continue

            observation.visible_text.append(name)

            if role in (
                "push button",
                "toggle button",
                "check box",
                "radio button",
                "menu item",
            ):
                observation.buttons.append(name)
            elif role == "link":
                observation.links.append(name)
            elif role == "heading":
                observation.headings.append(name)
            elif role in (
                "entry",
                "password text",
                "combo box",
            ):
                observation.inputs.append(name)
            else:
                observation.page_text.append(name)

        observation.buttons = list(dict.fromkeys(observation.buttons))
        observation.links = list(dict.fromkeys(observation.links))
        observation.headings = list(dict.fromkeys(observation.headings))
        observation.inputs = list(dict.fromkeys(observation.inputs))
        observation.page_text = list(dict.fromkeys(observation.page_text))
        observation.visible_text = list(dict.fromkeys(observation.visible_text))

        return observation
