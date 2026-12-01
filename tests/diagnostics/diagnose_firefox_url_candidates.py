from modules.automation.accessibility import (
    find_application,
    get_ui_elements,
)


application = find_application("firefox")

if application is None:
    raise SystemExit("FAIL: Firefox accessibility application not found")

elements = get_ui_elements(application)

print("\n=== FIREFOX URL CANDIDATES ===")

count = 0

for element in elements:
    if element.get("role") != "combo box":
        continue

    count += 1
    node = element.get("node")

    print(f"\nCandidate #{count}")
    print("Accessible name:", repr(element.get("name")))

    if node is None:
        print("Node: unavailable")
        continue

    try:
        editable = node.queryEditableText()
        print("Editable text:", repr(editable.getText(0, -1)))
    except Exception as exc:
        print("Editable text unavailable:", type(exc).__name__)

    try:
        text = node.queryText()
        print("Text interface:", repr(text.getText(0, -1)))
    except Exception as exc:
        print("Text interface unavailable:", type(exc).__name__)

print("\nTotal combo boxes:", count)