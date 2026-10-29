from modules.automation.accessibility import (
    get_ui_elements,
    find_application,
    find_active_document,
    find_selected_browser_document,
    find_browser_frame,
    find_selected_browser_document_in_frame,
    get_browser_url_in_frame,
    get_document_url,
)
from modules.automation.window_controller import (
    get_active_window_info,
    list_windows,
)
from modules.perception.ui_element import (
    create_ui_element
)

from modules.perception.ocr_perception import (
    observe as observe_ocr
)

from modules.perception.fusion import (
    merge
)


INTERACTIVE_ROLES = {

    "entry",

    "push button",

    "link",

    "combo box",

    "check box",

    "toggle button",

    "slider",

    "radio button",

    "menu item",

    "list item",

    "table cell"
}

def normalize_browser_url(url):
    """Normalize a URL for comparison without ignoring meaningful differences."""
    from urllib.parse import urlsplit

    if not isinstance(url, str) or not url.strip():
        return None

    try:
        parsed = urlsplit(url.strip())

        if parsed.scheme.lower() not in ("http", "https"):
            return None

        if not parsed.hostname:
            return None

        if parsed.username or parsed.password:
            return None

        scheme = parsed.scheme.lower()
        hostname = parsed.hostname.lower()

        try:
            port = parsed.port
        except ValueError:
            return None

        # Treat default HTTP/HTTPS ports as equivalent to omitted ports.
        if port == 80 and scheme == "http":
            port = None
        elif port == 443 and scheme == "https":
            port = None

        netloc = hostname
        if ":" in hostname and not hostname.startswith("["):
            netloc = f"[{hostname}]"

        if port is not None:
            netloc = f"{netloc}:{port}"

        path = parsed.path or "/"
        if path != "/":
            path = path.rstrip("/") or "/"

        return (
            scheme,
            netloc,
            path,
            parsed.query,
            parsed.fragment,
        )

    except (TypeError, ValueError):
        return None


class PerceptionManager:

    def observe(
        self,
        app
    ):

        application = find_application(
            app
        )

        if application is None:
            return []

        active_document = find_active_document(
            application
        )

        elements = get_ui_elements(
            active_document
        )

        print("\n========== RAW UI ELEMENTS ==========")

        for e in elements:
            print(
                e["role"],
                "|",
                e["name"]
            )

        print("====================================\n")

        clean = []

        for element in elements:

            if element["role"] not in INTERACTIVE_ROLES:
                continue

            bounds = element["bounds"]

            if bounds is None:
                continue

            if bounds["width"] <= 0:
                continue

            if bounds["height"] <= 0:
                continue

            clean.append(

                create_ui_element(
                    source="accessibility",
                    name=element["name"],
                    role=element["role"],
                    bounds=element["bounds"],
                    states=element["states"],
                    node=element["node"],
                    application=app,
                    document=active_document
                )

            )

        ocr = observe_ocr()

        clean.extend(
            ocr
        )

        return merge(
            clean
        )


    def observe_page_detailed(self, app):
        """Observe a selected browser document with separated evidence sources."""
        result = {
            "success": False,
            "elements": [],
            "accessibility_elements": [],
            "ocr_elements": [],
            "ocr_attempted": False,
            "ocr_succeeded": False,
            "application_found": False,
            "active_document_found": False,
            "used_application_fallback": False,
            "window_title": None,
            "frame_found": False,
            "browser_url": None,
            "selected_tab": None,
            "document_name": None,
            "uncertainties": [],
            "document_url": None,
            "identity_verified": False,
            "identity_verification_reason": (
                "Browser identity has not been independently verified."
            ),
        }

        application = find_application(app)
        if application is None:
            result["uncertainties"].append(
                f"Application '{app}' could not be found."
            )
            return result

        result["application_found"] = True
        # Identify the active OS window once and use its ID consistently.
        try:
            active_window = get_active_window_info()
        except Exception as exc:
            result["uncertainties"].append(
                "Active-window lookup failed: "
                f"{type(exc).__name__}."
            )
            return result

        if not active_window.get("success"):
            result["uncertainties"].append(
                active_window.get(
                    "error",
                    "Could not determine the active desktop window."
                )
            )
            return result

        active_window_id = active_window.get("window_id")
        window_title = active_window.get("title", "").strip()

        if not active_window_id or not window_title:
            result["uncertainties"].append(
                "Active window ID or title was unavailable."
            )
            return result

        result["window_id"] = active_window_id

        # Do not silently switch to a different Firefox window.
        if "mozilla firefox" not in window_title.lower():
            result["uncertainties"].append(
                "The active desktop window is not Firefox. "
                "Browser-specific observation was skipped."
            )
            return result

        result["window_title"] = window_title

        # Step 2: Match the active window to its accessibility frame.
        try:
            frame_result = find_browser_frame(
                application,
                window_title,
            )
        except Exception as exc:
            result["uncertainties"].append(
                "Firefox frame lookup failed: "
                f"{type(exc).__name__}."
            )
            return result

        if not frame_result.get("success"):
            result["uncertainties"].append(
                frame_result.get(
                    "uncertainty",
                    "Could not identify the active Firefox frame.",
                )
            )
            return result

        frame = frame_result["frame"]
        result["frame_found"] = True

        # Step 3: Read the URL from this Firefox frame's address bar.
        try:
            result["browser_url"] = get_browser_url_in_frame(frame)
        except Exception as exc:
            result["uncertainties"].append(
                "Address-bar URL lookup failed: "
                f"{type(exc).__name__}."
            )

        if not result["browser_url"]:
            result["uncertainties"].append(
                "The active Firefox address-bar URL is unavailable."
            )

        # Step 4: Identify the selected tab and document inside this frame.
        try:
            selection = find_selected_browser_document_in_frame(frame)
        except Exception as exc:
            result["uncertainties"].append(
                "Selected-document detection failed: "
                f"{type(exc).__name__}."
            )
            return result

        result["selected_tab"] = selection.get("tab_name")
        result["document_name"] = selection.get("document_name")

        selection_uncertainty = selection.get("uncertainty")

        if selection_uncertainty:
            result["uncertainties"].append(selection_uncertainty)

        document = selection.get("document")
        if not selection.get("success") or document is None:
            result["uncertainties"].append(
                "Page-specific accessibility collection was skipped "
                "because the selected document could not be identified."
            )
            return result

        result["active_document_found"] = True

        # Step 5: Read the URL reported by the selected webpage document.
        try:
            result["document_url"] = get_document_url(document)
        except Exception as exc:
            result["document_url"] = None
            result["uncertainties"].append(
                "Document URL lookup failed: "
                f"{type(exc).__name__}."
            )

        browser_url = result.get("browser_url")
        document_url = result.get("document_url")

        normalized_browser_url = normalize_browser_url(browser_url)
        normalized_document_url = normalize_browser_url(document_url)

        if not normalized_browser_url or not normalized_document_url:
            result["identity_verified"] = False
            result["identity_verification_reason"] = (
                "Verification failed because the address-bar URL or "
                "selected document URL is missing or invalid."
            )
            result["uncertainties"].append(
                result["identity_verification_reason"]
            )

        elif normalized_browser_url != normalized_document_url:
            result["identity_verified"] = False
            result["identity_verification_reason"] = (
                "Verification failed because the address-bar URL and "
                "selected document URL do not match."
            )
            result["uncertainties"].append(
                result["identity_verification_reason"]
            )

        else:
            result["identity_verified"] = True
            result["identity_verification_reason"] = (
                "The selected tab is structurally associated with the "
                "webpage document, and the normalized address-bar URL "
                "matches the document URL. This verifies URL agreement "
                "within the observed accessibility tree, not page authenticity."
            )

            stale_uncertainty = (
                "The document is structurally associated with the selected "
                "tab through Firefox's accessibility tree. URL-to-document "
                "identity has not been independently verified."
            )

            result["uncertainties"] = [
                uncertainty
                for uncertainty in result["uncertainties"]
                if uncertainty != stale_uncertainty
            ]

        try:
            elements = get_ui_elements(document)
        except Exception as exc:
            result["uncertainties"].append(
                "Could not collect document accessibility elements: "
                f"{type(exc).__name__}."
            )
            return result

        accessibility_elements = []

        for element in elements:
            bounds = element.get("bounds")
            if not bounds:
                continue
            if bounds.get("width", 0) <= 0 or bounds.get("height", 0) <= 0:
                continue

            accessibility_elements.append(
                create_ui_element(
                    source="accessibility",
                    name=element.get("name", ""),
                    role=element.get("role", ""),
                    bounds=bounds,
                    states=element.get("states", []),
                    node=element.get("node"),
                    application=app,
                    document=document,
                )
            )

        result["accessibility_elements"] = accessibility_elements

        # OCR captures the application window, not just the selected document.
        result["ocr_attempted"] = True

        # Confirm that the original window is still active before OCR.
        try:
            current_window = get_active_window_info()
        except Exception as exc:
            result["uncertainties"].append(
                "Could not recheck the active window before OCR: "
                f"{type(exc).__name__}."
            )
            current_window = {"success": False}

        if (
            current_window.get("success")
            and str(current_window.get("window_id")) == str(active_window_id)
        ):
            try:
                ocr = observe_ocr(
                    application=app,
                    document=document,
                    window_id=active_window_id
                )
                result["ocr_succeeded"] = True
                result["ocr_elements"] = list(ocr or [])
            except Exception as exc:
                result["uncertainties"].append(
                    f"OCR collection failed: {type(exc).__name__}."
                )
        else:
            result["ocr_attempted"] = True
            result["ocr_succeeded"] = False
            result["uncertainties"].append(
                "OCR skipped because the original window could not be "
                "confirmed as active."
            )



        # Preserve the existing merged-list interface for current consumers.
        result["elements"] = merge(
            result["accessibility_elements"] + result["ocr_elements"]
        )

        # Accessibility collection succeeded. OCR may fail independently.
        result["success"] = True
        return result

    def observe_page(self, app):
        """
        Backward-compatible interface for existing consumers.
        """
        result = self.observe_page_detailed(app)
        return result["elements"]


    def find(
        self,
        app,
        role=None,
        text=None
    ):

        elements = self.observe(
            app
        )

        if role is not None:

            elements = [

                element

                for element in elements

                if element["role"] == role

            ]

        if text is not None:

            text = text.lower()

            elements = [

                element

                for element in elements

                if text in element["name"].lower()

            ]

        return elements