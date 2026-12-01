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
    normalize_window_id,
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


_INTERNAL_FIREFOX_NAVIGATION_URLS = {
    "about:blank",
    "about:newtab",
    "about:home",
}


def is_internal_firefox_navigation_url(url):
    """Return True only for Firefox start pages safe for explicit navigation."""
    return (
        isinstance(url, str)
        and url.strip().casefold() in _INTERNAL_FIREFOX_NAVIGATION_URLS
    )


class PerceptionManager:

    @staticmethod
    def _snapshot_search_input_value(element):
        """Capture an immutable value snapshot for the browser Search control only.

        AT-SPI nodes are live proxies. Reading a node retained by an older
        observation can return its newer value after a later action. Snapshot
        only the explicitly labelled Search field; never capture arbitrary
        form fields or password controls.
        """
        if not isinstance(element, dict):
            return None

        role = str(element.get("role", "")).strip().casefold().replace("_", " ")
        name = str(element.get("name", "")).strip().casefold()
        if role not in {"entry", "combo box", "text input", "searchbox", "search box", "textbox", "text box"} or name != "search":
            return None

        node = element.get("node")
        if node is None:
            return None

        interfaces = ["queryEditableText"]
        if role == "combo box":
            interfaces.append("queryText")

        values = []
        for interface_name in interfaces:
            try:
                getter = getattr(node, interface_name, None)
                if not callable(getter):
                    continue
                value = getter().getText(0, -1)
                if isinstance(value, str):
                    values.append(value)
            except Exception:
                continue

        if not values:
            return None

        nonempty = [value for value in values if value.strip()]
        normalized = {" ".join(value.split()).casefold() for value in nonempty}
        if len(normalized) > 1:
            return None
        return nonempty[0] if nonempty else values[0]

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


    def observe_page_detailed(self, app, expected_window_id=None):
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
            "navigation_context_verified": False,
            "navigation_context_reason": None,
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

        # A GUI action is bound to the stable window ID selected by the
        # controller. Never observe whichever Firefox window happens to be
        # foreground if that ID no longer matches.
        if expected_window_id is not None:
            expected_id = normalize_window_id(expected_window_id)
            observed_id = normalize_window_id(active_window_id)
            if expected_id is None or observed_id != expected_id:
                reason = "The active desktop window does not match the expected Firefox window ID."
                result["identity_verified"] = False
                result["identity_verification_reason"] = reason
                result["uncertainties"].append(reason)
                return result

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
        # A recognized Firefox internal page can be identified through
        # its selected document URL even when the URL bar is empty.
        if (
            browser_url is None
            and is_internal_firefox_navigation_url(document_url)
        ):
            browser_url = document_url
            result["browser_url"] = document_url

            result["uncertainties"].append(
                "Address bar value unavailable; internal Firefox "
                "navigation context was derived from the selected "
                "document URL."
            )

        normalized_browser_url = normalize_browser_url(browser_url)
        normalized_document_url = normalize_browser_url(document_url)

        if (
            is_internal_firefox_navigation_url(browser_url)
            and is_internal_firefox_navigation_url(document_url)
            and browser_url.strip().casefold() == document_url.strip().casefold()
        ):
            # This verifies only that the selected Firefox tab/document agrees
            # with its address bar. It authorizes a subsequent explicit URL
            # navigation, not page interaction or claims about website identity.
            result["navigation_context_verified"] = True
            result["navigation_context_reason"] = (
                "The selected Firefox internal start page matches the address bar; "
                "only an explicitly requested navigation is permitted."
            )
            result["identity_verified"] = False
            result["identity_verification_reason"] = (
                "The selected document is an internal Firefox page, not a "
                "verified external website."
            )
            result["uncertainties"].append(
                result["navigation_context_reason"]
            )

        elif not normalized_browser_url or not normalized_document_url:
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

            accessibility_element = create_ui_element(
                source="accessibility",
                name=element.get("name", ""),
                role=element.get("role", ""),
                bounds=bounds,
                states=element.get("states", []),
                node=element.get("node"),
                application=app,
                document=document,
            )
            search_value = self._snapshot_search_input_value(element)
            if search_value is not None:
                accessibility_element["current_value"] = search_value
            accessibility_elements.append(accessibility_element)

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

        if expected_window_id is not None and (
            not current_window.get("success")
            or normalize_window_id(current_window.get("window_id"))
            != normalize_window_id(expected_window_id)
        ):
            reason = "The active Firefox window changed while collecting page evidence."
            result["success"] = False
            result["identity_verified"] = False
            result["identity_verification_reason"] = reason
            result["uncertainties"].append(reason)
            return result

        if (
            current_window.get("success")
            and normalize_window_id(current_window.get("window_id"))
            == normalize_window_id(active_window_id)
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

        # Recheck the stable target after OCR as well: collection can take
        # long enough for focus to move to another desktop window.
        if expected_window_id is not None:
            try:
                final_window = get_active_window_info()
            except Exception:
                final_window = {"success": False}
            if (
                not final_window.get("success")
                or normalize_window_id(final_window.get("window_id"))
                != normalize_window_id(expected_window_id)
            ):
                reason = "The active Firefox window changed before observation completed."
                result["success"] = False
                result["identity_verified"] = False
                result["identity_verification_reason"] = reason
                result["uncertainties"].append(reason)
                return result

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
