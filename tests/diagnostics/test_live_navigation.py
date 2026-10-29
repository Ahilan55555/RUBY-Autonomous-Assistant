from modules.agents.browser_navigation_agent import BrowserNavigationAgent
from modules.perception.browser_observer import BrowserObserver
from urllib.parse import urlparse

agent = BrowserNavigationAgent()

print("\n=== BEFORE NAVIGATION ===")
before = BrowserObserver().observe()
print("Success:", before.success)
print("URL:", before.url)
print("Selected tab:", getattr(before, "selected_tab", None))
print("Document:", getattr(before, "document_name", None))

print("\n=== OPEN GOOGLE IN A NEW TAB ===")
result = agent.open_google(policy="new")
print("Navigation result:", result)

print("\n=== FRESH OBSERVATION ===")
after = BrowserObserver().observe()
print("Success:", after.success)
print("URL:", after.url)
print("Selected tab:", getattr(after, "selected_tab", None))
print("Document:", getattr(after, "document_name", None))
print("Uncertainties:", after.uncertainties)


url = after.url or ""
parsed = urlparse(url)
hostname = (parsed.hostname or "").lower()

verified_domain = (
    parsed.scheme == "https"
    and (
        hostname == "google.com"
        or hostname.endswith(".google.com")
    )
)

print("\n=== TEST RESULT ===")
print("Agent reported success:", result)
print("Fresh observation confirms Google domain:", verified_domain)

if result and verified_domain and after.success:
    print("PASS: navigation and subsequent observation agree on the domain.")
else:
    print("INCONCLUSIVE/FAIL: inspect the observations before trusting the action.")
