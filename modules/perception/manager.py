import subprocess

from modules.automation.accessibility import (
    get_desktop,
    get_ui_elements,
    find_application,
    find_active_document,
    find_selected_browser_document,
    find_browser_frame,
    find_selected_browser_document_in_frame,
    get_browser_url_in_frame,
    get_browser_address_bar_value_in_frame,
    get_document_url,
)

from modules.perception.browser_location import BrowserLocationResolver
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

    def observe_active_window(self):
        """Observe only the OS window that is foreground at capture time.

        The active window ID/title are the source of truth. Accessibility
        content is accepted only from one exact-title-matched AT-SPI frame.
        OCR is always captured from that same window ID, never from a guessed
        or remembered application.
        """
        result = {
            "success": False,
            "active_app": None,
            "window": None,
            "elements": [],
            "evidence_counts": {
                "accessibility": 0,
                "ocr": 0,
                "other": 0,
            },
            "uncertainties": [],
        }

        try:
            active_window = get_active_window_info()
        except Exception as exc:
            result["uncertainties"].append(
                f"Active-window lookup failed ({type(exc).__name__})."
            )
            return result

        if not isinstance(active_window, dict) or not active_window.get("success"):
            result["uncertainties"].append(
                (active_window or {}).get(
                    "error",
                    "The foreground desktop window could not be identified.",
                ) if isinstance(active_window, dict)
                else "The foreground desktop window could not be identified."
            )
            return result

        window_id = str(active_window.get("window_id") or "").strip()
        window_title = str(active_window.get("title") or "").strip()
        if not window_id or not window_title:
            result["uncertainties"].append(
                "The foreground window ID or title is missing."
            )
            return result

        result["window"] = {
            "window_id": window_id,
            "title": window_title,
        }

        # Read WM_CLASS for this exact foreground window so we do not walk
        # unrelated application trees. The title/frame match below is still
        # required before accepting accessibility content.
        window_class = None
        class_tokens = set()
        try:
            wmctrl = subprocess.run(
                ["wmctrl", "-lx"],
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
            )
            if wmctrl.returncode == 0:
                for line in wmctrl.stdout.splitlines():
                    parts = line.split(None, 4)
                    if len(parts) < 4:
                        continue
                    if normalize_window_id(parts[0]) != normalize_window_id(window_id):
                        continue
                    window_class = parts[3].strip()
                    class_tokens = {
                        token.strip().casefold()
                        for token in window_class.split(".")
                        if token.strip()
                    }
                    break
        except Exception as exc:
            result["uncertainties"].append(
                f"Foreground window class lookup failed ({type(exc).__name__})."
            )

        if window_class:
            class_label = window_class.split(".")[-1].strip()
            result["active_app"] = class_label or None

        # Map the OS window to an AT-SPI application only through its WM_CLASS
        # candidate(s) and one exact accessible frame-title match. Never use
        # find_application(name), which can select a background application.
        matches = []
        try:
            desktop = list(get_desktop())
            if class_tokens:
                candidate_apps = []
                for application in desktop:
                    if application is None:
                        continue
                    app_name = str(getattr(application, "name", "") or "").strip().casefold()
                    if app_name and any(
                        app_name == token or app_name in token or token in app_name
                        for token in class_tokens
                    ):
                        candidate_apps.append(application)
            else:
                # When WM_CLASS is unavailable, exact frame-title matching is
                # the only allowed fallback; no remembered app name is used.
                candidate_apps = [app for app in desktop if app is not None]

            for application in candidate_apps:
                try:
                    application_elements = get_ui_elements(application)
                except Exception:
                    continue

                for element in application_elements:
                    if not isinstance(element, dict):
                        continue
                    if str(element.get("role") or "").strip().casefold() != "frame":
                        continue
                    if str(element.get("name") or "").strip() != window_title:
                        continue
                    node = element.get("node")
                    if node is not None:
                        matches.append((application, node))
        except Exception as exc:
            result["uncertainties"].append(
                f"Accessibility application lookup failed ({type(exc).__name__})."
            )

        application_name = None
        active_frame = None
        accessibility_elements = []

        if len(matches) == 1:
            application, active_frame = matches[0]
            application_name = str(getattr(application, "name", "") or "").strip() or None
            result["active_app"] = application_name or result.get("active_app")

            try:
                frame_elements = get_ui_elements(active_frame)
            except Exception as exc:
                frame_elements = []
                result["uncertainties"].append(
                    f"Active-window accessibility collection failed ({type(exc).__name__})."
                )

            for element in frame_elements:
                if not isinstance(element, dict):
                    continue
                name = str(element.get("name") or "").strip()
                bounds = element.get("bounds")
                if not name or not isinstance(bounds, dict):
                    continue
                try:
                    if float(bounds.get("width", 0)) <= 0 or float(bounds.get("height", 0)) <= 0:
                        continue
                except (TypeError, ValueError):
                    continue

                accessibility_elements.append(
                    create_ui_element(
                        source="accessibility",
                        name=name,
                        role=str(element.get("role") or "unknown"),
                        bounds=bounds,
                        states=element.get("states") or [],
                        node=element.get("node"),
                        application=application_name,
                        document=active_frame,
                    )
                )
        elif len(matches) == 0:
            result["uncertainties"].append(
                "No AT-SPI frame exactly matched the foreground OS window title; "
                "accessibility content from other applications was not used."
            )
        else:
            result["uncertainties"].append(
                "More than one AT-SPI frame matched the foreground window title; "
                "accessibility application identity is ambiguous."
            )

        # Critical: pass the foreground window ID explicitly. The legacy
        # observe_ocr() call with no window ID returns an empty list.
        try:
            ocr_elements = observe_ocr(
                application=application_name,
                document=active_frame,
                window_id=window_id,
            )
            if not isinstance(ocr_elements, list):
                ocr_elements = []
                result["uncertainties"].append(
                    "OCR returned data in an unexpected format."
                )
        except Exception as exc:
            ocr_elements = []
            result["uncertainties"].append(
                f"Foreground-window OCR failed ({type(exc).__name__})."
            )

        combined = merge(accessibility_elements + ocr_elements)
        counts = {"accessibility": 0, "ocr": 0, "other": 0}
        for element in combined:
            if not isinstance(element, dict):
                continue
            source = str(element.get("source") or "other").strip().lower()
            if source not in counts:
                source = "other"
            counts[source] += 1

        result["elements"] = combined
        result["evidence_counts"] = counts
        result["success"] = bool(combined)
        if not combined:
            result["uncertainties"].append(
                "No named accessibility elements or OCR text were collected "
                "from the foreground window."
            )
        return result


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

        location_value = browser_url
        # Preserve the pre-existing exact allowlist fallback for Firefox start pages.
        if (
            location_value is None
            and is_internal_firefox_navigation_url(document_url)
        ):
            location_value = document_url
            result["browser_url"] = document_url
            result["uncertainties"].append(
                "Address bar value unavailable; internal Firefox "
                "navigation context was derived from the selected document URL."
            )

        # Firefox may display only a search term on Google All results.
        # Read the raw value only for a recognized Google result document.
        if (
            location_value is None
            and BrowserLocationResolver.is_google_search_results_url(document_url)
        ):
            try:
                location_value = get_browser_address_bar_value_in_frame(frame)
            except Exception as exc:
                result["uncertainties"].append(
                    "Raw address-bar value lookup failed: "
                    f"{type(exc).__name__}."
                )

        location_evidence = BrowserLocationResolver.resolve(
            location_value,
            document_url,
            selected_document_verified=(
                selection.get("success") is True
                and document is not None
                and result.get("active_document_found") is True
            ),
        )
        result["location_representation"] = location_evidence["representation"]
        result["location_verification_reason"] = location_evidence["reason"]
        result["navigation_context_verified"] = location_evidence[
            "navigation_context_verified"
        ]
        result["navigation_context_reason"] = location_evidence[
            "navigation_context_reason"
        ]
        result["identity_verified"] = location_evidence["identity_verified"]
        result["identity_verification_reason"] = location_evidence[
            "identity_verification_reason"
        ]

        if (
            location_evidence["representation"] == "search_term"
            and location_evidence["identity_verified"] is True
        ):
            # Downstream BrowserObserver consumers need a canonical location.
            # The displayed search term is not itself a URL, so after its exact
            # q-parameter match, use the selected document URL as browser_url.
            result["browser_url"] = document_url
            result["address_url_source"] = "verified_search_term"
            stale_address_uncertainty = (
                "The active Firefox address-bar URL is unavailable."
            )
            result["uncertainties"] = [
                uncertainty
                for uncertainty in result["uncertainties"]
                if uncertainty != stale_address_uncertainty
            ]
        elif location_evidence["representation"] == "search_term":
            result["address_url_source"] = "unverified_search_term"

        if location_evidence["identity_verified"] is False:
            result["uncertainties"].append(
                location_evidence["identity_verification_reason"]
            )
        elif location_evidence["navigation_context_verified"] is True:
            result["uncertainties"].append(
                location_evidence["navigation_context_reason"]
            )
        else:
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
