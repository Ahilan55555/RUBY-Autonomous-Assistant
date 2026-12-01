from modules.automation.mouse_controller import (
    move_mouse,
    left_click,
    right_click,
    double_click
)

from modules.automation.keyboard_controller import (
    type_text
)

from modules.vision.screen_capture import (
    capture_screen
)

from modules.vision.ocr import (
    read_screen_boxes
)

import time

from modules.vision.window_capture import (
    capture_window_by_id
)

from modules.automation.window_controller import (
    get_active_window_id,
    get_active_window_info,
    get_application_window_id,
    activate_window,
    normalize_window_id,
)


def normalize_ocr_text(text):

    return (
        text
        .strip()
        .strip('"')
        .strip("'")
        .strip()
        .lower()
    )


def find_all_text(text, image_path):

    boxes = read_screen_boxes(
        image_path
    )

    print("\n========== OCR BOXES ==========")

    for box in boxes:
        print(
            repr(box["text"]),
            "x=", box["x"],
            "y=", box["y"],
            "w=", box["w"],
            "h=", box["h"]
        )

    print("================================\n")

    target = normalize_ocr_text(
        text
    )

    matches = []

    for box in boxes:

        candidate = normalize_ocr_text(
            box["text"]
        )

        if candidate == target:

            matches.append(
                {
                    "text": box["text"],
                    "x": box["x"] + box["w"] // 2,
                    "y": box["y"] + box["h"] // 2
                }
            )

    return matches

def find_accessibility_text(
    text,
    app="Firefox",
    window_id=None,
):
    """
    Find a matching, showing accessibility element.

    Uses page-specific accessibility evidence rather than merged OCR
    and accessibility results. Bounds must intersect the captured screen.
    This does not guarantee that the target is unobstructed or clickable.
    """
    from PIL import Image

    from modules.perception.manager import PerceptionManager

    target = (text or "").strip().casefold()

    if not target:
        return {
            "success": False,
            "error": "Target text is empty.",
        }

    if window_id is not None:
        active = get_active_window_info()
        if (
            not active.get("success")
            or normalize_window_id(active.get("window_id"))
            != normalize_window_id(window_id)
        ):
            return {
                "success": False,
                "error": "Active window does not match the requested window ID.",
            }

    perception = PerceptionManager()
    observation = perception.observe_page_detailed(app)

    if not observation.get("success"):
        return {
            "success": False,
            "error": "Detailed page observation failed.",
        }

    # Do not select targets when the selected browser document
    # could not be identified.
    if not observation.get("active_document_found"):
        return {
            "success": False,
            "error": "Selected browser document was not verified.",
        }

    elements = observation.get("accessibility_elements", [])

    # Use the current captured screen dimensions as a conservative
    # boundary check. This does not establish webpage-viewport visibility.
    try:
        screen = Image.open("temp/fullscreen.png")
        screen_width, screen_height = screen.size
    except Exception as exc:
        return {
            "success": False,
            "error": (
                "Could not read screen dimensions: "
                f"{type(exc).__name__}."
            ),
        }

    interactive_roles = {
        "entry",
        "push button",
        "link",
        "combo box",
        "check box",
        "toggle button",
        "slider",
        "radio button",
        "menu item",
        "list item",
        "table cell",
    }

    exact_matches = []
    partial_matches = []

    for element in elements:
        name = (element.get("name") or "").strip()

        if not name:
            continue

        name_normalized = name.casefold()
        role = (element.get("role") or "").casefold()

        if role not in interactive_roles:
            continue

        bounds = element.get("bounds")

        if not isinstance(bounds, dict):
            continue

        x = bounds.get("x")
        y = bounds.get("y")
        width = bounds.get("width")
        height = bounds.get("height")

        if any(
            value is None
            for value in (x, y, width, height)
        ):
            continue

        if width <= 0 or height <= 0:
            continue

        # Reject elements whose bounds do not intersect the screen.

        if (
            x >= screen_width
            or y >= screen_height
            or x + width <= 0
            or y + height <= 0
        ):
            continue

        # The click point must itself lie within the screen.
        center_x = x + width // 2
        center_y = y + height // 2

        if not (
            0 <= center_x < screen_width
            and 0 <= center_y < screen_height
        ):
            continue

        states = element.get("states") or []
        state_text = " ".join(
            str(state).casefold()
            for state in states
        )

        if "showing" not in state_text:
            continue

        if "visible" not in state_text:
            continue

        if "enabled" not in state_text:
            continue

        candidate = {
            "text": name,
            "x": center_x,
            "y": center_y,
            "source": "accessibility",
            "role": role,
            "bounds": bounds,
            "states": states,
        }

        if name_normalized == target:
            exact_matches.append(candidate)
        elif target in name_normalized:
            partial_matches.append(candidate)

    matches = exact_matches if exact_matches else partial_matches

    if not matches:
        return {
            "success": False,
            "error": "No matching eligible accessibility target.",
        }

    role_priority = {
        "entry": 110,
        "push button": 100,
        "button": 95,
        "combo box": 90,
        "check box": 85,
        "toggle button": 85,
        "radio button": 85,
        "slider": 80,
        "link": 75,
        "menu item": 70,
        "list item": 60,
        "table cell": 10,
    }

    matches.sort(
        key=lambda item: role_priority.get(item["role"], 0),
        reverse=True,
    )

    print(
        f"[Accessibility] Found {len(matches)} eligible candidates."
    )

    for index, candidate in enumerate(matches):
        print(
            f"[Accessibility] Candidate {index}: "
            f"{candidate['text']} | role={candidate['role']} | "
            f"position={candidate['x']},{candidate['y']}"
        )

    selected = matches[0]

    print(
        f"[Accessibility] Selected: {selected['text']}"
    )

    return {
        "success": True,
        **selected,
    }

def find_text(
    text,
    image_path,
    app="Firefox",
    window_id=None,
):

    accessibility_result = (
        find_accessibility_text(
            text,
            app=app,
            window_id=window_id,
        )
    )

    if accessibility_result["success"]:

        print(
            "[Screen Actions] "
            "Found through accessibility."
        )

        return accessibility_result

    print(
        "[Screen Actions] "
        "Accessibility failed. "
        "Using OCR fallback."
    )

    matches = find_all_text(
        text,
        image_path
    )

    if not matches:

        return {
            "success": False
        }

    print(matches)

    best = matches[0]

    return {
        "success": True,
        **best,
        "source": "ocr"
    }


def click_text(
    text,
    window_id=None,
    app="firefox",
    delay=0.5
):

    print("CLICK START")

    # -----------------------------------------
    # Resolve application window
    # -----------------------------------------

    if window_id is None:

        window = get_application_window_id(
            app
        )

        if not window["success"]:

            return window

        window_id = window["window_id"]

    print(
        "[Screen Actions] "
        f"Using window: {window_id}"
    )

    activation = activate_window(
        window_id,
        expected_title_fragment="Firefox" if "firefox" in str(app).casefold() else None,
    )
    if not activation.get("success"):
        return {
            "success": False,
            "error": "Could not activate the explicitly selected window.",
            "details": activation,
        }

    active = get_active_window_info()
    if (
        not active.get("success")
        or normalize_window_id(active.get("window_id"))
        != normalize_window_id(window_id)
    ):
        return {
            "success": False,
            "error": "Requested window is not active; click aborted.",
        }

    # -----------------------------------------
    # Try accessibility in the same window
    # -----------------------------------------

    accessibility_result = find_accessibility_text(
        text,
        app=app,
        window_id=window_id,
    )

    if accessibility_result.get("success"):

        print(
            "[Screen Actions] "
            "Using accessibility result."
        )

        x = accessibility_result["x"]
        y = accessibility_result["y"]

        move_mouse(
            x,
            y
        )

        time.sleep(delay)

        left_click()

        return {
            "success": True,
            "method": "accessibility",
            "text": text,
            "x": x,
            "y": y
        }

    # -----------------------------------------
    # Capture window
    # -----------------------------------------

    shot = screenshot(
        window_id
    )

    if shot is None:
        return {
            "success": False,
            "error": (
                f"Could not capture window {window_id}; refusing to "
                "reacquire and click in a different window."
            ),
        }

    # -----------------------------------------
    # Find target
    # -----------------------------------------

    image_path = shot["path"]

    result = find_text(
        text,
        image_path,
        app=app,
        window_id=window_id,
    )

    print("OCR DONE")

    if not result["success"]:

        return {
            "success": False,
            "error": (
                f"Could not find '{text}'"
            )
        }

    # -----------------------------------------
    # Calculate click position
    # -----------------------------------------

    screen_x = result["x"]
    screen_y = result["y"]

    # Accessibility coordinates are already
    # global screen coordinates.
    #
    # OCR coordinates are relative to the
    # captured window.

    if (
        result.get("source") != "accessibility"
    ):

        screen_x += shot["x"]
        screen_y += shot["y"]

    print(
        "[Screen Actions] "
        f"Target: {result['text']}"
    )

    print(
        "[Screen Actions] "
        f"Click position: {screen_x}, {screen_y}"
    )

    # -----------------------------------------
    # Perform ONE click
    # -----------------------------------------

    print("MOVE")

    move_mouse(
        screen_x,
        screen_y
    )

    time.sleep(0.1)

    print("CLICK")

    left_click()

    print("CLICK FINISHED")

    time.sleep(delay)

    # -----------------------------------------
    # Action completed
    #
    # Verification should happen outside
    # this low-level click function.
    # -----------------------------------------

    return {
        "success": True,
        "x": screen_x,
        "y": screen_y,
        "source": result.get("source"),
        "verified": False
    }




def screenshot(window_id=None):

    if window_id is None:

        result = capture_screen(
            "temp/screenshot.png"
        )

    else:

        result = capture_window_by_id(
            window_id,
            "temp/window_screenshot.png"
        )

    if not result["success"]:
        return None

    return result

def double_click_text(text):
    shot = screenshot()

    if not shot or not shot.get("success") or not shot.get("path"):
        return {
            "success": False,
            "error": "Could not capture the screen."
        }

    result = find_text(text, shot["path"])

    if not result.get("success"):
        return result

    x = result.get("x")
    y = result.get("y")

    if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
        return {
            "success": False,
            "error": "Target has invalid coordinates."
        }

    move_mouse(x, y)
    double_click()

    return {
        "success": True,
        "x": x,
        "y": y,
        "source": result.get("source"),
        "verified": False
    }


def right_click_text(text):
    shot = screenshot()

    if not shot or not shot.get("success") or not shot.get("path"):
        return {
            "success": False,
            "error": "Could not capture the screen."
        }

    result = find_text(text, shot["path"])

    if not result.get("success"):
        return result

    x = result.get("x")
    y = result.get("y")

    if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
        return {
            "success": False,
            "error": "Target has invalid coordinates."
        }

    move_mouse(x, y)
    right_click()

    return {
        "success": True,
        "x": x,
        "y": y,
        "source": result.get("source"),
        "verified": False
    }

def type_at_text(
    text_to_find,
    text_to_type,
    window_id=None
):

    print("A", get_active_window_id())

    result = click_text(
        text_to_find,
        window_id
    )

    print("B", get_active_window_id())

    if not result["success"]:
        return result

    time.sleep(0.4)

    print("C", get_active_window_id())

    type_text(
        text_to_type
    )

    print("D", get_active_window_id())

    return {
        "success": True
    }