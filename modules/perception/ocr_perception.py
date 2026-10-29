from modules.vision.window_capture import (
    capture_window_by_id
)

from modules.automation.window_controller import (
    get_application_window_id
)

from modules.vision.ocr import (
    read_screen_boxes
)

from modules.perception.ui_element import (
    create_ui_element
)


def observe(
    application=None,
    document=None,
    window_id=None
):
    """
    Capture OCR from an explicitly supplied window when available.

    If window_id is omitted, preserve the existing application-window
    resolution behavior for backward compatibility.
    """

    if window_id is None:
        if not application:
            return []

        window = get_application_window_id(application)

        if not window.get("success"):
            return []

        window_id = window.get("window_id")

    if window_id is None:
        return []

    result = capture_window_by_id(window_id)

    if not result or not result.get("success"):
        return []

    boxes = read_screen_boxes(result["path"])

    elements = []

    for box in boxes:
        text = box.get("text", "").strip()

        if not text:
            continue

        elements.append(
            create_ui_element(
                source="ocr",
                name=text,
                role="text",
                bounds={
                    "x": box["x"],
                    "y": box["y"],
                    "width": box["w"],
                    "height": box["h"]
                },
                states=[],
                node=None,
                application=application,
                document=document
            )
        )

    return elements