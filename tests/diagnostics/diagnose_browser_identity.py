from modules.perception.browser_observer import BrowserObserver

observation = BrowserObserver().observe()

print("\n=== BROWSER IDENTITY DIAGNOSTIC ===")
print("Observation success:", observation.success)
print("Selected tab:", getattr(observation, "selected_tab", None))
print("Document name:", getattr(observation, "document_name", None))
print("URL:", observation.url)
print("Page title:", observation.page_title)
print("Window title:", observation.window_title)
print("Accessibility tree entries:", len(observation.accessibility_tree or []))
print("Visible text entries:", len(observation.visible_text or []))
print("OCR attempted:", getattr(observation, "ocr_attempted", False))
print("OCR succeeded:", getattr(observation, "ocr_succeeded", False))
print("Uncertainties:", observation.uncertainties)
print("Identity verified:", observation.identity_verified)
print("Identity verification reason:", observation.identity_verification_reason)