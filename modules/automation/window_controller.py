import subprocess

def normalize_window_id(window_id):
    """Normalize hexadecimal and decimal window IDs to an integer."""

    value = str(window_id).strip()

    if not value:
        return None

    try:
        return int(value, 0)
    except ValueError:
        try:
            return int(value, 10)
        except ValueError:
            return None


def list_windows():

    result = subprocess.run(
        ["wmctrl", "-l"],
        capture_output=True,
        text=True
    )

    windows = []

    for line in result.stdout.splitlines():

        parts = line.split(None, 3)

        if len(parts) >= 4:

            windows.append(
                parts[3]
            )

    return {
        "success": True,
        "windows": windows
    }

def get_active_window():

    result = subprocess.run(
        [
            "xdotool",
            "getactivewindow",
            "getwindowname"
        ],
        capture_output=True,
        text=True
    )

    return {
        "success": True,
        "title": result.stdout.strip()
    }

def get_active_window_info():
    """
    Retrieve the active desktop window ID and title.

    Both values are obtained using the same xdotool window ID,
    avoiding separate active-window lookups.
    """
    try:
        active = subprocess.run(
            ["xdotool", "getactivewindow"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )

        if active.returncode != 0:
            return {
                "success": False,
                "error": active.stderr.strip()
                or "Could not determine the active window ID.",
            }

        window_id = active.stdout.strip()

        if not window_id:
            return {
                "success": False,
                "error": "Active window ID was empty.",
            }

        title_result = subprocess.run(
            ["xdotool", "getwindowname", window_id],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )

        if title_result.returncode != 0:
            return {
                "success": False,
                "error": title_result.stderr.strip()
                or "Could not determine the active window title.",
            }

        return {
            "success": True,
            "window_id": window_id,
            "title": title_result.stdout.strip(),
        }

    except (OSError, subprocess.SubprocessError) as exc:
        return {
            "success": False,
            "error": f"{type(exc).__name__}: {exc}",
        }

def activate_window(window_id, expected_title_fragment=None, timeout=2.0):
    """
    Activate a specific desktop window and verify that it became active.

    If expected_title_fragment is supplied, the active window title must
    contain that fragment. This does not establish webpage identity.
    """
    import time

    if window_id is None:
        return {
            "success": False,
            "error": "A window ID is required.",
        }

    window_id = str(window_id).strip()

    if not window_id:
        return {
            "success": False,
            "error": "The window ID is empty.",
        }

    try:
        result = subprocess.run(
            ["wmctrl", "-ia", window_id],
            capture_output=True,
            text=True,
            timeout=timeout,
        )

        if result.returncode != 0:
            return {
                "success": False,
                "error": (
                    result.stderr.strip()
                    or "Window activation command failed."
                ),
            }

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:
            active = subprocess.run(
                ["xdotool", "getactivewindow"],
                capture_output=True,
                text=True,
                timeout=timeout,
            )

            if active.returncode == 0:
                active_id = active.stdout.strip()

                if normalize_window_id(active_id) == normalize_window_id(window_id):
                    title_result = subprocess.run(
                        ["xdotool", "getwindowname", active_id],
                        capture_output=True,
                        text=True,
                        timeout=timeout,
                    )

                    title = title_result.stdout.strip()

                    if (
                        expected_title_fragment
                        and expected_title_fragment.casefold()
                        not in title.casefold()
                    ):
                        return {
                            "success": False,
                            "error": (
                                "The activated window title does not "
                                "match the expected application."
                            ),
                            "window_id": active_id,
                            "title": title,
                        }

                    return {
                        "success": True,
                        "window_id": active_id,
                        "title": title,
                    }

            time.sleep(0.1)

        return {
            "success": False,
            "error": "The requested window did not become active.",
        }

    except (OSError, subprocess.SubprocessError) as exc:
        return {
            "success": False,
            "error": f"{type(exc).__name__}: {exc}",
        }
def get_application_window_id(
    application
):

    result = subprocess.run(
        [
            "xdotool",
            "search",
            "--onlyvisible",
            "--class",
            application
        ],
        capture_output=True,
        text=True
    )

    windows = [
        line.strip()
        for line in result.stdout.splitlines()
        if line.strip()
    ]

    valid_windows = []

    for window_id in windows:

        geometry = get_window_rect_by_id(
            window_id
        )

        if not geometry.get(
            "success",
            False
        ):
            continue

        width = geometry.get(
            "width",
            0
        )

        height = geometry.get(
            "height",
            0
        )

        if width <= 1 or height <= 1:
            continue

        valid_windows.append(
            window_id
        )

    if not valid_windows:

        return {
            "success": False,
            "error": (
                f"No usable visible "
                f"{application} window found"
            )
        }

    active = get_active_window_info()
    if active.get("success"):
        active_id = normalize_window_id(active.get("window_id"))
        for candidate_id in valid_windows:
            if normalize_window_id(candidate_id) == active_id:
                return {
                    "success": True,
                    "window_id": candidate_id,
                }

    if len(valid_windows) == 1:
        return {
            "success": True,
            "window_id": valid_windows[0],
        }

    return {
        "success": False,
        "error": (
            f"Multiple visible {application} windows are available and "
            "none is the verified active window; refusing to guess."
        ),
        "candidate_count": len(valid_windows),
    }


def find_window_by_exact_title(title):
    """
    Find exactly one visible desktop window whose title matches exactly.

    Returns a window ID only when there is one unambiguous match.
    """
    if not isinstance(title, str) or not title.strip():
        return {
            "success": False,
            "error": "A non-empty window title is required.",
        }

    try:
        result = subprocess.run(
            ["wmctrl", "-l"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return {
            "success": False,
            "error": f"{type(exc).__name__}: {exc}",
        }

    if result.returncode != 0:
        return {
            "success": False,
            "error": result.stderr.strip() or "Could not list windows.",
        }

    matches = []

    for line in result.stdout.splitlines():
        parts = line.split(None, 3)

        if len(parts) < 4:
            continue

        window_id, window_title = parts[0], parts[3]

        if window_title.strip() == title.strip():
            matches.append(window_id)

    if len(matches) != 1:
        return {
            "success": False,
            "error": (
                "Expected exactly one window with the requested title; "
                f"found {len(matches)}."
            ),
        }

    return {
        "success": True,
        "window_id": matches[0],
        "title": title.strip(),
    }

def focus_window(title):

    subprocess.run(
        [
            "wmctrl",
            "-a",
            title
        ]
    )

    return {
        "success": True
    }

def close_window(title):

    subprocess.run(
        [
            "wmctrl",
            "-c",
            title
        ]
    )

    return {
        "success": True
    }

def _find_window_id(title):

    result = subprocess.run(
        ["wmctrl", "-l"],
        capture_output=True,
        text=True
    )

    for line in result.stdout.splitlines():

        if title.lower() in line.lower():

            return line.split()[0]

    return None


def minimize_window(title):

    window_id = _find_window_id(
        title
    )

    if not window_id:

        return {
            "success": False
        }

    subprocess.run(
        [
            "xdotool",
            "windowminimize",
            window_id
        ]
    )

    return {
        "success": True
    }

def maximize_window(title):

    window_id = _find_window_id(
        title
    )

    if not window_id:

        return {
            "success": False
        }

    subprocess.run(
        [
            "wmctrl",
            "-i",
            "-r",
            window_id,
            "-b",
            "add,maximized_vert,maximized_horz"
        ]
    )

    return {
        "success": True
    }

def get_window_rect(title):

    window_id = _find_window_id(
        title
    )

    if not window_id:

        return {
            "success": False
        }

    result = subprocess.run(
        [
            "xwininfo",
            "-id",
            window_id
        ],
        capture_output=True,
        text=True
    )

    output = result.stdout

    x = None
    y = None
    width = None
    height = None

    for line in output.splitlines():

        line = line.strip()

        if line.startswith(
            "Absolute upper-left X:"
        ):
            x = int(
                line.split(":")[1]
            )

        elif line.startswith(
            "Absolute upper-left Y:"
        ):
            y = int(
                line.split(":")[1]
            )

        elif line.startswith(
            "Width:"
        ):
            width = int(
                line.split(":")[1]
            )

        elif line.startswith(
            "Height:"
        ):
            height = int(
                line.split(":")[1]
            )

    return {
        "success": True,
        "x": x,
        "y": y,
        "width": width,
        "height": height
    }

def get_active_window_id():

    result = subprocess.run(
        [
            "xdotool",
            "getactivewindow"
        ],
        capture_output=True,
        text=True
    )

    window_id = result.stdout.strip()

    if not window_id:

        return {
            "success": False
        }

    return {
        "success": True,
        "window_id": window_id
    }

def get_window_rect_by_id(
    window_id
):

    result = subprocess.run(
        [
            "xdotool",
            "getwindowgeometry",
            str(window_id)
        ],
        capture_output=True,
        text=True
    )

    output = result.stdout

    try:

        x = y = width = height = 0

        for line in output.splitlines():

            if "Position:" in line:

                position = (
                    line.split(":")[1]
                    .strip()
                )

                coords = (
                    position.split(" ")[0]
                    .split(",")
                )

                x = int(coords[0])
                y = int(coords[1])

            elif "Geometry:" in line:

                geo = (
                    line.split(":")[1]
                    .strip()
                    .split("x")
                )

                width = int(geo[0])
                height = int(geo[1])

        return {
            "success": True,
            "x": x,
            "y": y,
            "width": width,
            "height": height
        }

    except Exception as e:

        return {
            "success": False,
            "error": str(e)
        }