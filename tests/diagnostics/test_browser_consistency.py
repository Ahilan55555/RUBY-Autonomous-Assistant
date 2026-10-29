from modules.automation.accessibility import (
    find_application,
    find_active_document,
    get_ui_elements,
    get_browser_url,
)

app = find_application("firefox")

if app is None:
    print("FAIL: Firefox not found.")
else:
    url = get_browser_url(app)
    doc = find_active_document(app)
    elements = get_ui_elements(doc)

    print("\n========== BROWSER CONSISTENCY ==========")
    print("URL:", repr(url))
    print("Document:", repr(getattr(doc, "name", "")))
    print("Elements:", len(elements))

    for element in elements:
        role = element.get("role", "")
        name = str(element.get("name", "")).strip()

        if name and role in {"document web", "heading"}:
            print(f"[{role}] {name[:120]}")

    print("=========================================")
