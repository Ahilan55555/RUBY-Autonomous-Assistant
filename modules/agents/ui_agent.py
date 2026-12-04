from modules.automation.mouse_controller import (
    move_mouse,
    left_click,
    right_click,
    double_click,
    scroll
)

from modules.automation.keyboard_controller import (
    type_text,
    press_key,
    hotkey as keyboard_hotkey
)

import time


from modules.perception.manager import (
    PerceptionManager
)

from modules.agents.reasoning_agent import (
    ReasoningAgent
)

class UIAgent:

    def __init__(self):

        self.perception = PerceptionManager()

        self.reasoner = ReasoningAgent()

    def _get_valid_element_center(self, element):
        """Return a safe screen-coordinate center or None."""

        if not isinstance(element, dict):
            return None

        bounds = element.get("bounds")

        if not isinstance(bounds, dict):
            return None

        required = ("x", "y", "width", "height")

        if any(key not in bounds for key in required):
            return None

        values = [bounds[key] for key in required]

        # Reject booleans and non-numeric values.
        if any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            for value in values
        ):
            return None

        x, y, width, height = values

        if width <= 0 or height <= 0:
            return None

        # Use the same screen image source as screen_actions.py.
        try:
            from PIL import Image

            with Image.open("temp/fullscreen.png") as screen:
                screen_width, screen_height = screen.size
        except Exception:
            return None

        center_x = x + width // 2
        center_y = y + height // 2

        if not (
            0 <= center_x < screen_width
            and 0 <= center_y < screen_height
        ):
            return None

        return center_x, center_y

    def find_textbox(
        self,
        app
    ):

        elements = self.perception.observe(
            app
        )

        return self.reasoner.find_best_textbox(
            elements
        )


    def find_buttons(
        self,
        app
    ):

        return self.perception.find(
            app,
            role="push button"
        )

    def find_links(
        self,
        app
    ):

        return self.perception.find(
            app,
            role="link"
        )

    def click(self, element):
        if element is None:
            return {"success": False, "error": "Element not found"}

        center = self._get_valid_element_center(element)
        if center is None:
            return {
                "success": False,
                "error": "Element bounds are invalid or outside the screen",
            }

        x, y = center
        move_mouse(x, y)
        left_click()

        # The event was issued, but its resulting UI state has not been verified.
        return {
            "success": True,
            "x": x,
            "y": y,
            "verified": None,
        }


    def find(
        self,
        app,
        role=None,
        text=None
    ):

        return self.perception.find(
            app,
            role,
            text
        )



    def find_best(
        self,
        app,
        role=None,
        text=None
    ):

        elements = self.perception.observe(
            app
        )

        return self.reasoner.find_best_element(
            elements,
            role,
            text
        )

    def find_best_in_verified_browser_page(
        self,
        app,
        role=None,
        text=None,
        exact=False,
        expected_window_id=None,
    ):
        """
        Select an element only from a browser document whose URL identity
        has been verified by PerceptionManager.
        """
        if expected_window_id is None:
            detailed = self.perception.observe_page_detailed(app)
        else:
            detailed = self.perception.observe_page_detailed(
                app,
                expected_window_id=expected_window_id,
            )

        if not isinstance(detailed, dict):
            print("[UIAgent] Browser observation returned an invalid result.")
            return None

        if detailed.get("success") is not True:
            print("[UIAgent] Browser observation failed.")
            return None

        if detailed.get("identity_verified") is not True:
            print(
                "[UIAgent] Browser identity is unverified; "
                "refusing to select an element."
            )
            return None

        if expected_window_id is not None:
            from modules.automation.window_controller import normalize_window_id
        if expected_window_id is not None and (
            normalize_window_id(detailed.get("window_id"))
            != normalize_window_id(expected_window_id)
        ):
            print("[UIAgent] Observed Firefox window does not match the requested window ID.")
            return None

        elements = detailed.get("accessibility_elements")

        if not isinstance(elements, list) or not elements:
            print("[UIAgent] No page-specific accessibility elements found.")
            return None

        # Select only from the verified selected document.
        # Do not mix OCR or elements from other Firefox windows.
        return self.reasoner.find_best_element(
            elements,
            role=role,
            text=text,
            exact=exact,
            require_unique=exact,
        )
    def click_and_type(
        self,
        element,
        text
    ):

        result = self.click(
            element
        )

        if not result["success"]:

            return result

        type_text(
            text
        )

        return {
            "success": True
        }


    def type(
        self,
        text
    ):

        type_text(
            text
        )

        return {
            "success": True
        }


    def press(
        self,
        key
    ):

        press_key(
            key
        )

        return {
            "success": True
        }

    def scroll(
        self,
        amount
    ):

        scroll(
            amount
        )

        return {
            "success": True
        }

    def hotkey(
        self,
        keys
    ):

        keyboard_hotkey(
            *keys
        )

        return {
            "success": True
        }


    def wait(
        self,
        seconds
    ):

        time.sleep(
            seconds
        )

        return {
            "success": True
        }


    def double_click(
        self,
        element
    ):
        center = self._get_valid_element_center(element)
        if center is None:
            return {
                "success": False,
                "error": "Element bounds are invalid or outside the screen",
            }

        x, y = center
        move_mouse(x, y)
        double_click()
        return {
            "success": True,
            "x": x,
            "y": y,
            "verified": False,
        }


    def right_click(
        self,
        element
    ):
        center = self._get_valid_element_center(element)
        if center is None:
            return {
                "success": False,
                "error": "Element bounds are invalid or outside the screen",
            }

        x, y = center
        move_mouse(x, y)
        right_click()
        return {
            "success": True,
            "x": x,
            "y": y,
            "verified": False,
        }


    def hover(self, element):

        if element is None:
            return {
                "success": False,
                "error": "Element not found",
            }

        center = self._get_valid_element_center(element)

        if center is None:
            return {
                "success": False,
                "error": "Element bounds are invalid or outside the screen",
            }

        x, y = center

        move_mouse(x, y)

        return {
            "success": True,
            "x": x,
            "y": y,
            "verified": False,
        }
