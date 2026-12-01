from modules.automation.accessibility import find_application, get_ui_elements

application = find_application("firefox")
if application is None:
    raise SystemExit("FAIL: Firefox accessibility application not found")

elements = get_ui_elements(application)
print("\n=== SELECTED FIREFOX TABS ===")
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
        if (attrs.get("tag") == "tab" and "tabbrowser-tab" in attrs.get("class", "").split() and parent_attrs.get("id") == "tabbrowser-tabs" and any("selected" in state.lower() for state in states)):
            print({"tab_name": element.get("name"), "tab_attributes": attrs, "parent_attributes": parent_attrs})
    except Exception as exc:
        print("TAB ERROR:", type(exc).__name__)

print("\n=== WEB DOCUMENTS ===")
for element in elements:
    if element.get("role") != "document web":
        continue
    node = element.get("node")
    try:
        attrs = node.get_attributes() or {} if node else {}
        parent = node.get_parent() if node else None
        parent_attrs = parent.get_attributes() or {} if parent else {}
        print({"document_name": element.get("name"), "states": element.get("states"), "attributes": attrs, "parent_role": parent.get_role_name() if parent else None, "parent_attributes": parent_attrs})
    except Exception as exc:
        print({"document_name": element.get("name"), "error": type(exc).__name__})
