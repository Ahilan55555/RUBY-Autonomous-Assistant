import pyatspi


def get_desktop():

    return pyatspi.Registry.getDesktop(0)

def list_applications():

    desktop = get_desktop()

    apps = []

    for app in desktop:

        if app:

            apps.append(
                app.name
            )

    return apps

def list_children(accessible):

    children = []

    for child in accessible:

        if child:

            children.append(child)

    return children


def find_application(name):

    desktop = get_desktop()

    name = name.lower()

    print("\n===== APPLICATIONS =====")

    for app in desktop:

        if app is None:
            continue

        print(app.name)

    print("========================")

    for app in desktop:

        if app is None:
            continue

        print("Checking:", app.name)

        if name in app.name.lower():

            print("SELECTED:", app.name)

            return app

    return None

    
def get_browser_url(application):
    if application is None:
        return None

    elements = get_ui_elements(application)

    for element in elements:
        if element.get("role") != "combo box":
            continue

        node = element.get("node")
        if node is None:
            continue

        candidates = []

        for interface_name in ("queryEditableText", "queryText"):
            try:
                interface = getattr(node, interface_name)()
                text = interface.getText(0, -1).strip()

                if text:
                    candidates.append(text)

            except Exception:
                pass

        name = str(element.get("name", "")).strip()

        if name:
            candidates.append(name)

        for candidate in candidates:
            if candidate.startswith(("http://", "https://")):
                return candidate

            # Accept a domain even when Firefox omits the scheme.
            if (
                "." in candidate
                and " " not in candidate
                and "/" not in candidate
            ):
                return "https://" + candidate

            # Accept a domain followed by a path.
            if (
                "/" in candidate
                and " " not in candidate
                and "." in candidate.split("/")[0]
            ):
                return "https://" + candidate

    return None

def print_tree(
    node,
    depth=0
):

    if node is None:
        return

    indent = "    " * depth

    try:
        print(
            f"{indent}{node.name} | {node.getRoleName()}"
        )
    except Exception:
        pass

    try:
        for child in node:
            print_tree(
                child,
                depth + 1
            )
    except Exception:
        pass


def get_ui_elements(
    node,
    elements=None
):

    if elements is None:
        elements = []

    if node is None:
        return elements

    try:

        # ---------- States ----------

        try:

            state_set = node.getState()

            states = [
                str(state)
                for state in state_set.getStates()
            ]

        except Exception:

            states = []

        # ---------- Bounds ----------

        try:

            component = node.queryComponent()

            rect = component.getExtents(
                pyatspi.XY_SCREEN
            )

            bounds = {
                "x": rect.x,
                "y": rect.y,
                "width": rect.width,
                "height": rect.height
            }

        except Exception:

            bounds = None

        # ---------- Store Element ----------

        elements.append(
            {
                "node": node,
                "name": node.name,
                "role": node.getRoleName(),
                "states": states,
                "bounds": bounds
            }
        )

    except Exception:
        pass

    try:

        for child in node:

            get_ui_elements(
                child,
                elements
            )

    except Exception:
        pass

    return elements


def find_elements_by_role(
    elements,
    role
):

    return [

        element

        for element in elements

        if element["role"] == role

    ]


def find_elements_by_name(
    elements,
    text
):

    text = text.lower()

    return [

        element

        for element in elements

        if text in element["name"].lower()

    ]


def find_first_role(
    elements,
    role
):

    for element in elements:

        if element["role"] == role:

            return element

    return None


def find_first_name(
    elements,
    text
):

    text = text.lower()

    for element in elements:

        if text in element["name"].lower():

            return element

    return None

def find_all_role(
    elements,
    role
):

    matches = []

    for element in elements:

        if element["role"] == role:

            matches.append(element)

    return matches


def find_by_role(
    application_name,
    role
):

    app = find_application(
        application_name
    )

    if app is None:
        return []

    elements = get_ui_elements(
        app
    )

    return [

        element

        for element in elements

        if element["role"] == role

    ]


def find_first_editable_entry(
    application_name
):

    entries = find_by_role(
        application_name,
        "entry"
    )

    for entry in entries:

        states = " ".join(
            entry["states"]
        ).lower()

        if (
            "editable" in states
            and
            "enabled" in states
            and
            "visible" in states
            and
            "showing" in states
        ):

            return entry

    return None


def find_all_buttons(
    application_name
):

    return find_by_role(
        application_name,
        "push button"
    )


def find_all_links(
    application_name
):

    return find_by_role(
        application_name,
        "link"
    )


def find_by_name(
    application_name,
    text
):

    app = find_application(
        application_name
    )

    if app is None:
        return []

    elements = get_ui_elements(app)

    return find_elements_by_name(
        elements,
        text
    )

def find_active_document(
    application
):

    elements = get_ui_elements(
        application
    )

    candidates = []

    for element in elements:

        if element["role"] != "document web":
            continue

        score = 0

        state_text = " ".join(
            element["states"]
        ).lower()

        # Visible documents are preferred
        if "showing" in state_text:
            score += 20

        # Focused documents are preferred
        if "focused" in state_text:
            score += 30

        # Large documents are usually the main browser page
        bounds = element["bounds"]

        if bounds is not None:

            score += bounds["width"] // 100

            score += bounds["height"] // 100

        candidates.append(

            (
                score,
                element
            )

        )

    if not candidates:

        return application

    candidates.sort(
        reverse=True,
        key=lambda x: x[0]
    )

    print("\n========== DOCUMENT SCORES ==========")

    for score, element in candidates:

        print(
            score,
            "|",
            element["name"]
        )

    print("=====================================\n")

    return candidates[0][1]["node"]


def inspect_point(
    application,
    x,
    y
):

    print(
        "\n========== POINT INSPECTION =========="
    )

    print(
        f"Requested point: {x}, {y}"
    )

    try:

        component = application.queryComponent()

        print(
            "Component:",
            component
        )

        node = component.getAccessibleAtPoint(
            x,
            y,
            pyatspi.XY_SCREEN
        )

        print(
            "Returned node:",
            node
        )

        if node is None:

            print(
                "[Accessibility] "
                "No element found."
            )

            return None

        print(
            "Name:",
            repr(node.name)
        )

        print(
            "Role:",
            node.getRoleName()
        )

        return node

    except Exception as e:

        print(
            "[Accessibility] "
            "Point inspection failed."
        )

        print(
            "Exception type:",
            type(e).__name__
        )

        print(
            "Exception repr:",
            repr(e)
        )

        print(
            "Exception string:",
            str(e)
        )

        return None

    finally:

        print(
            "=====================================\n"
        )

def debug_find_text(
    application,
    text
):

    text = text.lower().strip()

    print(
        "\n========== TEXT DEBUG =========="
    )

    elements = get_ui_elements(
        application
    )

    for index, element in enumerate(elements):

        name = (
            element["name"]
            or ""
        )

        if text not in name.lower():
            continue

        print(
            f"\nCandidate {index}"
        )

        print(
            "Name:",
            repr(name)
        )

        print(
            "Role:",
            element["role"]
        )

        print(
            "Bounds:",
            element["bounds"]
        )

        print(
            "States:",
            element["states"]
        )

    print(
        "\n================================\n"
    )