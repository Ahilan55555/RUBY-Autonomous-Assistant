import subprocess
import pyatspi

from modules.automation.accessibility import get_desktop


def run_command(*args):
    result = subprocess.run(
        args,
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip()


def inspect_frame(frame):
    try:
        name = frame.name or ""
        role = frame.getRoleName()
    except Exception:
        return

    if role.lower() != "frame":
        return

    try:
        states = sorted(
            str(state).split(".")[-1].lower()
            for state in frame.getState().getStates()
        )
    except Exception:
        states = []

    try:
        attributes = frame.get_attributes() or {}
    except Exception:
        attributes = {}

    try:
        rect = frame.queryComponent().getExtents(
            pyatspi.XY_SCREEN
        )
        bounds = (
            rect.x,
            rect.y,
            rect.width,
            rect.height,
        )
    except Exception:
        bounds = None

    print({
        "frame_name": name,
        "states": states,
        "attributes": attributes,
        "bounds": bounds,
    })


def main():
    print("=== OS WINDOWS ===")
    print(run_command("wmctrl", "-l", "-x"))

    print("\n=== ACTIVE WINDOW ===")
    print("ID:", run_command("xdotool", "getactivewindow"))
    print("Title:", run_command(
        "xdotool", "getactivewindow", "getwindowname"
    ))

    print("\n=== FIREFOX ACCESSIBILITY FRAMES ===")

    desktop = get_desktop()

    for app in desktop:
        if app is None:
            continue

        if "firefox" not in (app.name or "").lower():
            continue

        print("\nApplication:", repr(app.name))

        for child in app:
            inspect_frame(child)


if __name__ == "__main__":
    main()