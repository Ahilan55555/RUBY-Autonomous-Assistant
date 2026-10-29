from modules.automation.browser_tabs import BrowserTabController
from modules.automation.accessibility import find_application, get_browser_url

controller = BrowserTabController()
application = find_application("firefox")

print("\n=== FIREFOX TAB/URL ASSOCIATION DIAGNOSTIC ===")

if application is None:
    print("FAIL: Firefox accessibility application not found.")
    raise SystemExit(1)

result = controller.list_tabs()

if not result.get("success"):
    print("FAIL: Could not list Firefox tabs:", result.get("error"))
    raise SystemExit(1)

tabs = result.get("tabs", [])
selected = [tab for tab in tabs if tab.get("selected")]

print("Tab count:", len(tabs))
print("Selected-tab count:", len(selected))

for index, tab in enumerate(tabs):
    node = tab.get("node")
    details = {
        "name": tab.get("name"),
        "selected": tab.get("selected"),
        "bounds": tab.get("bounds"),
    }

    if node is not None:
        try:
            details["role"] = node.get_role_name()
        except Exception:
            details["role"] = None

        try:
            details["attributes"] = node.get_attributes()
        except Exception:
            details["attributes"] = None

        try:
            parent = node.get_parent()
            details["parent_name"] = parent.get_name() if parent else None
            details["parent_role"] = parent.get_role_name() if parent else None
        except Exception:
            details["parent_name"] = None
            details["parent_role"] = None

    print(f"TAB {index}: {details}")

print("\n=== ADDRESS BAR URL ===")
print("URL:", get_browser_url(application))

print("\n=== CURRENT CONTROLLER RESULT ===")
print(controller.get_tab_urls())

print("\n=== DIAGNOSTIC LIMITATION ===")
print(
    "This script inspects accessible tab metadata and the address-bar URL. "
    "It does not assume that matching names proves tab-to-URL identity."
)
