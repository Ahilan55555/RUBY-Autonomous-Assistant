from modules.automation.browser_tabs import BrowserTabController
from modules.automation.accessibility import get_browser_url


controller = BrowserTabController()
application = controller._get_application()

if application is None:
    raise SystemExit("FAIL: Firefox not found")

before = controller.list_tabs()

if not before["success"]:
    raise SystemExit(f"FAIL: {before.get('error')}")

selected_before = [
    tab["name"] for tab in before["tabs"] if tab["selected"]
]

url = get_browser_url(application)

after = controller.list_tabs()

if not after["success"]:
    raise SystemExit(f"FAIL: {after.get('error')}")

selected_after = [
    tab["name"] for tab in after["tabs"] if tab["selected"]
]

print("Selected before URL read:", selected_before)
print("URL read:", url)
print("Selected after URL read:", selected_after)

stable = (
    len(selected_before) == 1
    and len(selected_after) == 1
    and selected_before == selected_after
)

print("Selection stable across read:", stable)

if not stable:
    print("WARNING: Tab selection was missing, ambiguous, or changed.")
else:
    print(
        "LIMITATION: Stable selection does not independently prove "
        "the URL belongs to the selected tab's document."
    )