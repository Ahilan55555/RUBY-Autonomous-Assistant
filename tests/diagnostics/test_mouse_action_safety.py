
from unittest.mock import patch

from modules.automation import screen_actions as actions


def test_double_click_success():
    with (
        patch.object(
            actions, "screenshot",
            return_value={"success": True, "path": "fake.png"}
        ),
        patch.object(
            actions, "find_text",
            return_value={
                "success": True,
                "text": "Submit",
                "x": 100,
                "y": 200,
                "source": "ocr",
            }
        ) as find_text,
        patch.object(actions, "move_mouse") as move_mouse,
        patch.object(actions, "double_click") as double_click,
    ):
        result = actions.double_click_text("Submit")

        assert result["success"] is True
        assert result["verified"] is False
        find_text.assert_called_once_with("Submit", "fake.png")
        move_mouse.assert_called_once_with(100, 200)
        double_click.assert_called_once_with()

    print("PASS: double-click uses screenshot path and target coordinates")


def test_right_click_success():
    with (
        patch.object(
            actions, "screenshot",
            return_value={"success": True, "path": "fake.png"}
        ),
        patch.object(
            actions, "find_text",
            return_value={
                "success": True,
                "text": "Options",
                "x": 300,
                "y": 400,
                "source": "accessibility",
            }
        ) as find_text,
        patch.object(actions, "move_mouse") as move_mouse,
        patch.object(actions, "right_click") as right_click,
    ):
        result = actions.right_click_text("Options")

        assert result["success"] is True
        assert result["verified"] is False
        find_text.assert_called_once_with("Options", "fake.png")
        move_mouse.assert_called_once_with(300, 400)
        right_click.assert_called_once_with()

    print("PASS: right-click uses screenshot path and target coordinates")


def test_capture_failure_prevents_mouse_action():
    for function_name in ("double_click_text", "right_click_text"):
        with (
            patch.object(actions, "screenshot", return_value=None),
            patch.object(actions, "move_mouse") as move_mouse,
            patch.object(actions, "double_click") as double_click,
            patch.object(actions, "right_click") as right_click,
        ):
            function = getattr(actions, function_name)
            result = function("Submit")

            assert result["success"] is False
            move_mouse.assert_not_called()
            double_click.assert_not_called()
            right_click.assert_not_called()

    print("PASS: capture failure prevents mouse actions")


def test_missing_target_prevents_mouse_action():
    for function_name in ("double_click_text", "right_click_text"):
        with (
            patch.object(
                actions, "screenshot",
                return_value={"success": True, "path": "fake.png"}
            ),
            patch.object(
                actions, "find_text",
                return_value={
                    "success": False,
                    "error": "Target not found",
                }
            ),
            patch.object(actions, "move_mouse") as move_mouse,
            patch.object(actions, "double_click") as double_click,
            patch.object(actions, "right_click") as right_click,
        ):
            function = getattr(actions, function_name)
            result = function("Missing")

            assert result["success"] is False
            move_mouse.assert_not_called()
            double_click.assert_not_called()
            right_click.assert_not_called()

    print("PASS: missing target prevents mouse actions")


def test_invalid_coordinates_prevent_mouse_action():
    invalid_coordinates = [
        (None, 20),
        (20, None),
        ("20", 30),
        (20, "30"),
    ]

    for function_name in ("double_click_text", "right_click_text"):
        for x, y in invalid_coordinates:
            with (
                patch.object(
                    actions, "screenshot",
                    return_value={"success": True, "path": "fake.png"}
                ),
                patch.object(
                    actions, "find_text",
                    return_value={
                        "success": True,
                        "text": "Target",
                        "x": x,
                        "y": y,
                        "source": "ocr",
                    }
                ),
                patch.object(actions, "move_mouse") as move_mouse,
                patch.object(actions, "double_click") as double_click,
                patch.object(actions, "right_click") as right_click,
            ):
                function = getattr(actions, function_name)
                result = function("Target")

                assert result["success"] is False
                move_mouse.assert_not_called()
                double_click.assert_not_called()
                right_click.assert_not_called()

    print("PASS: invalid coordinates prevent mouse actions")


if __name__ == "__main__":
    test_double_click_success()
    test_right_click_success()
    test_capture_failure_prevents_mouse_action()
    test_missing_target_prevents_mouse_action()
    test_invalid_coordinates_prevent_mouse_action()

    print("\nAll mocked mouse-action tests passed.")

