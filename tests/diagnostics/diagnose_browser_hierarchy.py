from modules.automation.accessibility import (
    find_application,
    get_ui_elements,
)


def describe_ancestors(node, limit=8):
    """Print the accessible node and its ancestors."""
    current = node

    for depth in range(limit):
        if current is None:
            break

        try:
            info = {
                "depth": depth,
                "role": current.get_role_name(),
                "name": current.get_name(),
                "attributes": current.get_attributes() or {},
            }
            print(info)
            current = current.get_parent()
        except Exception as exc:
            print({
                "depth": depth,
                "error": type(exc).__name__,
            })
            break


application = find_application("firefox")

if application is None:
    raise SystemExit("FAIL: Firefox accessibility application not found")

elements = get_ui_elements(application)

selected_tab = None
matching_document = None

for element in elements:
    node = element.get("node")

    if node is None:
        continue

    if element.get("role") == "page tab":
        try:
            attrs = node.get_attributes() or {}
            parent = node.get_parent()
            parent_attrs = parent.get_attributes() or {} if parent else {}
            states = element.get("states", [])

            is_real_tab = (
                attrs.get("tag") == "tab"
                and "tabbrowser-tab" in attrs.get("class", "").split()
                and parent_attrs.get("id") == "tabbrowser-tabs"
            )

            is_selected = any(
                "selected" in state.lower()
                for state in states
            )

            if is_real_tab and is_selected:
                selected_tab = element
        except Exception:
            pass

if selected_tab is not None:
    for element in elements:
        if (
            element.get("role") == "document web"
            and element.get("name") == selected_tab.get("name")
            and any(
                "showing" in state.lower()
                for state in element.get("states", [])
            )
        ):
            matching_document = element
            break

print("\n=== SELECTED TAB ANCESTORS ===")

if selected_tab:
    describe_ancestors(selected_tab.get("node"))
else:
    print("Selected Firefox tab not found")

print("\n=== MATCHING DOCUMENT ANCESTORS ===")

if matching_document:
    describe_ancestors(matching_document.get("node"))
else:
    print("Matching showing document not found")
print("\n=== TAB AND BROWSER PANEL IDENTIFIERS ===")

for element in elements:
    if element.get("role") != "page tab":
        continue

    node = element.get("node")
    if node is None:
        continue

    try:
        attrs = node.get_attributes() or {}
        parent = node.get_parent()
        parent_attrs = parent.get_attributes() or {} if parent else {}
        states = element.get("states", [])

        is_real_tab = (
            attrs.get("tag") == "tab"
            and "tabbrowser-tab" in attrs.get("class", "").split()
            and parent_attrs.get("id") == "tabbrowser-tabs"
        )

        is_selected = any(
            "selected" in state.lower()
            for state in states
        )

        if is_real_tab and is_selected:
            print("SELECTED TAB:")
            print("  name:", element.get("name"))
            print("  attributes:", attrs)

    except Exception as exc:
        print("TAB ERROR:", type(exc).__name__)

for element in elements:
    node = element.get("node")
    if node is None:
        continue

    try:
        attrs = node.get_attributes() or {}

        if (
            attrs.get("id") == "tabbrowser-tabpanels"
            or "deck-selected" in attrs.get("class", "").split()
            or attrs.get("tag") == "browser"
        ):
            print("BROWSER PANEL:")
            print("  role:", element.get("role"))
            print("  name:", element.get("name"))
            print("  attributes:", attrs)

    except Exception as exc:
        print("PANEL ERROR:", type(exc).__name__)