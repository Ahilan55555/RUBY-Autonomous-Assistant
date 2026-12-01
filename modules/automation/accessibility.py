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

    def normalize_url(candidate):
        candidate = str(candidate or "").strip()

        if not candidate or " " in candidate:
            return None

        if candidate.startswith(("http://", "https://")):
            return candidate

        # Accept a domain with an optional path.
        first_part = candidate.split("/", 1)[0]

        if "." in first_part and not candidate.startswith("/"):
            return "https://" + candidate

        return None

    # Priority 1: editable text from combo boxes.
    # Inspect all combo boxes before using accessible names.
    for element in elements:
        if element.get("role") != "combo box":
            continue

        node = element.get("node")

        if node is None:
            continue

        try:
            interface = node.queryEditableText()
            value = interface.getText(0, -1)
            url = normalize_url(value)

            if url:
                return url

        except Exception:
            continue

    # Priority 2: text interface from combo boxes.
    for element in elements:
        if element.get("role") != "combo box":
            continue

        node = element.get("node")

        if node is None:
            continue

        try:
            interface = node.queryText()
            value = interface.getText(0, -1)
            url = normalize_url(value)

            if url:
                return url

        except Exception:
            continue

    # Priority 3: accessible names, only if text interfaces yielded nothing.
    for element in elements:
        if element.get("role") != "combo box":
            continue

        url = normalize_url(element.get("name", ""))

        if url:
            return url

    return None


def get_browser_address_bar_value_in_frame(frame):
    """Read the raw value from Firefox's uniquely identified address bar.

    This deliberately does not assume that the displayed value is a URL.
    The caller must classify and verify it against the selected document URL.
    The accessible name is not used because it may be a title or placeholder.
    """
    if frame is None:
        return None

    try:
        elements = get_ui_elements(frame)
    except Exception:
        return None

    address_bars = []
    for element in elements:
        if element.get("role") != "combo box":
            continue
        node = element.get("node")
        if node is None:
            continue
        try:
            attributes = node.get_attributes() or {}
        except Exception:
            continue
        if (
            attributes.get("id") == "urlbar-input"
            and attributes.get("tag") == "input"
            and "urlbar-input" in attributes.get("class", "").split()
        ):
            address_bars.append(node)

    # Fail closed if the address bar is missing or ambiguous.
    if len(address_bars) != 1:
        return None

    node = address_bars[0]
    values = []
    for interface_name in ("queryEditableText", "queryText"):
        try:
            getter = getattr(node, interface_name, None)
            if not callable(getter):
                continue
            raw_value = getter().getText(0, -1)
            if isinstance(raw_value, str) and raw_value.strip():
                values.append(raw_value.strip())
        except Exception:
            continue

    # Conflicting accessibility interfaces are ambiguous; do not guess.
    distinct_values = set(values)
    if len(distinct_values) != 1:
        return None

    value = next(iter(distinct_values))
    if not value or len(value) > 4096 or any(ord(char) < 32 for char in value):
        return None
    return value


def get_browser_url_in_frame(frame):
    """
    Read the URL only from Firefox's identified address-bar element.

    Returns None if the address bar cannot be identified uniquely
    or its current value cannot be read reliably.
    """
    if frame is None:
        return None

    elements = get_ui_elements(frame)
    address_bars = []

    for element in elements:
        if element.get("role") != "combo box":
            continue

        node = element.get("node")
        if node is None:
            continue

        try:
            attributes = node.get_attributes() or {}
        except Exception:
            continue

        # Identify Firefox's actual address bar, not webpage search boxes.
        if (
            attributes.get("id") == "urlbar-input"
            and attributes.get("tag") == "input"
            and "urlbar-input" in attributes.get("class", "").split()
        ):
            address_bars.append((element, node))

    # Fail closed if the address bar is missing or ambiguous.
    if len(address_bars) != 1:
        return None

    element, node = address_bars[0]

    # Prefer the address bar's live editable-text value.
    try:
        value = node.queryEditableText().getText(0, -1)
    except Exception:
        value = None

    # Do not fall back to a placeholder such as
    # "Search with Google or enter address".
    value = str(value or "").strip()

    if not value or any(char.isspace() for char in value):
        return None

    # Firefox's built-in start pages are not web URLs. Expose only this
    # small exact allowlist so Ruby can verify the selected tab context and
    # perform an explicitly requested navigation. They are not treated as
    # ordinary verified websites.
    if value.casefold() in {"about:blank", "about:newtab", "about:home"}:
        return value.casefold()

    # Firefox may omit the scheme from the address-bar text.
    if value.startswith(("http://", "https://")):
        return value

    # Accept a hostname with an optional path, query, or fragment.
    from urllib.parse import urlsplit

    candidate = "https://" + value
    parsed = urlsplit(candidate)

    if not parsed.hostname or "." not in parsed.hostname:
        return None

    if parsed.username or parsed.password:
        return None

    return candidate

def get_document_url(document):
    """
    Read the URL reported by the webpage's accessibility document.

    Returns None if the document URL is missing or ambiguous.
    """
    if document is None:
        return None

    try:
        attributes = document.queryDocument().getAttributes()
    except Exception:
        return None

    urls = []

    for attribute in attributes or []:
        if not isinstance(attribute, str):
            continue

        key, separator, value = attribute.partition(":")

        if separator and key.strip() == "DocURL":
            value = value.strip()
            if value:
                urls.append(value)

    # Fail closed if the URL is missing or reported ambiguously.
    if len(urls) != 1:
        return None

    return urls[0]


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


def find_browser_frame(application, window_title):
    """
    Find exactly one Firefox accessibility frame matching an OS window title.

    A title match is a mapping heuristic, not proof of webpage identity.
    """
    if application is None or not isinstance(window_title, str):
        return {
            "success": False,
            "frame": None,
            "uncertainty": "Firefox application or window title is unavailable.",
        }

    wanted = window_title.strip()
    if not wanted:
        return {
            "success": False,
            "frame": None,
            "uncertainty": "Firefox window title is empty.",
        }

    frames = [
        element
        for element in get_ui_elements(application)
        if element.get("role") == "frame"
        and element.get("node") is not None
        and (element.get("name") or "").strip() == wanted
    ]

    if len(frames) != 1:
        return {
            "success": False,
            "frame": None,
            "uncertainty": (
                "Could not map the OS window title to exactly one "
                "Firefox accessibility frame."
            ),
        }

    return {
        "success": True,
        "frame": frames[0]["node"],
        "frame_name": wanted,
        "uncertainty": (
            "Frame association is based on an exact title match."
        ),
    }


def find_selected_browser_document_in_frame(frame):
    """
    Find the selected Firefox tab and matching webpage document
    within one accessibility frame.
    """
    if frame is None:
        return {
            "success": False,
            "document": None,
            "tab_name": None,
            "document_name": None,
            "uncertainty": "Firefox accessibility frame is unavailable.",
        }

    # Reuse the existing selection logic, but restrict its search scope.
    return find_selected_browser_document(frame)


def find_selected_browser_document(application):
    """
    Find the webpage document structurally associated with Firefox's
    selected browser tab.

    The selected tab's accessibility relationship is followed to its
    browser container. The document must have that container's internal
    browser frame as its parent.

    This establishes a structural association, not independent
    verification of the document's URL or identity.
    """

    if application is None:
        return {
            "success": False,
            "document": None,
            "tab_name": None,
            "document_name": None,
            "uncertainty": "Firefox accessibility application is unavailable.",
        }

    elements = get_ui_elements(application)
    selected_tabs = []

    # Find exactly one selected Firefox browser tab.
    for element in elements:
        if element.get("role") != "page tab":
            continue

        node = element.get("node")
        if node is None:
            continue

        try:
            attributes = node.get_attributes() or {}
            parent = node.get_parent()
            parent_attributes = (
                parent.get_attributes() or {}
                if parent is not None
                else {}
            )
            states = " ".join(element.get("states", [])).lower()
        except Exception:
            continue

        if attributes.get("tag") != "tab":
            continue

        if "tabbrowser-tab" not in attributes.get("class", "").split():
            continue

        if parent_attributes.get("id") != "tabbrowser-tabs":
            continue

        if "selected" in states:
            selected_tabs.append(node)

    if len(selected_tabs) != 1:
        return {
            "success": False,
            "document": None,
            "tab_name": None,
            "document_name": None,
            "uncertainty": (
                "Could not identify exactly one selected Firefox browser tab."
            ),
        }

    selected_tab = selected_tabs[0]
    tab_name = (selected_tab.name or "").strip()

    if not tab_name:
        return {
            "success": False,
            "document": None,
            "tab_name": None,
            "document_name": None,
            "uncertainty": "The selected browser tab has no accessible name.",
        }

    # Follow the selected tab's accessibility relationships to the
    # browser container containing its internal browser frame.
    browser_frames = []

    try:
        relations = selected_tab.getRelationSet()

        for relation in relations:
            for index in range(relation.getNTargets()):
                target = relation.getTarget(index)

                try:
                    target_attributes = target.get_attributes() or {}
                except Exception:
                    continue

                # Use the observed Firefox browser-container structure.
                if target_attributes.get("tag") != "hbox":
                    continue

                if (
                    "browserSidebarContainer"
                    not in target_attributes.get("class", "").split()
                ):
                    continue

                try:
                    for child_index in range(target.childCount):
                        child = target.getChildAtIndex(child_index)

                        try:
                            child_attributes = child.get_attributes() or {}
                            child_role = child.getRoleName()
                        except Exception:
                            continue

                        if (
                            child_role == "internal frame"
                            and child_attributes.get("tag") == "browser"
                        ):
                            browser_frames.append(child)
                except Exception:
                    continue

    except Exception:
        pass

    # Multiple frames mean that the structural association is ambiguous.
    if len(browser_frames) != 1:
        return {
            "success": False,
            "document": None,
            "tab_name": tab_name,
            "document_name": None,
            "uncertainty": (
                "Could not identify exactly one browser frame through "
                "the selected tab's accessibility relationships."
            ),
        }

    browser_frame = browser_frames[0]

    # Match the webpage document by its actual accessibility parent,
    # rather than by comparing document and tab names.
    matching_documents = []

    for element in elements:
        if element.get("role") != "document web":
            continue

        document = element.get("node")
        if document is None:
            continue

        try:
            parent = document.get_parent()
            same_parent = parent == browser_frame
        except Exception:
            same_parent = False

        if same_parent:
            matching_documents.append(element)

    if len(matching_documents) != 1:
        return {
            "success": False,
            "document": None,
            "tab_name": tab_name,
            "document_name": None,
            "uncertainty": (
                "The selected tab's browser frame did not identify "
                "exactly one webpage document."
            ),
        }

    chosen = matching_documents[0]

    return {
        "success": True,
        "document": chosen.get("node"),
        "tab_name": tab_name,
        "document_name": (chosen.get("name") or "").strip(),
        "uncertainty": (
            "The document is structurally associated with the selected "
            "tab through Firefox's accessibility tree. URL-to-document "
            "identity has not been independently verified."
        ),
    }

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