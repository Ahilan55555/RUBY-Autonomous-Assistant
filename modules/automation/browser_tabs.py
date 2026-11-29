import gi


from urllib.parse import parse_qs, urlparse

from modules.automation.accessibility import (
    get_browser_url,
    get_browser_url_in_frame,
    get_document_url,
    find_browser_frame,
    find_selected_browser_document_in_frame,
)

from modules.perception.manager import (
    normalize_browser_url,
    is_internal_firefox_navigation_url,
)

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi

from modules.automation.accessibility import (
    find_application,
    get_ui_elements,
)
from modules.automation.window_controller import activate_window

class BrowserTabController:
    """Control Firefox tabs through the existing accessibility interface."""

    def __init__(self):
        self.application = None

    @staticmethod
    def _destination_matches(actual_url, requested_url):
        try:
            actual = urlparse(actual_url or "")
            requested = urlparse(requested_url or "")
            if (
                actual.scheme not in {"http", "https"}
                or requested.scheme not in {"http", "https"}
                or not actual.hostname
                or not requested.hostname
            ):
                return False

            actual_host = actual.hostname.casefold()
            requested_host = requested.hostname.casefold()
            if actual_host.startswith("www."):
                actual_host = actual_host[4:]
            if requested_host.startswith("www."):
                requested_host = requested_host[4:]
            if actual_host != requested_host:
                return False

            if (actual.path.rstrip("/") or "/") != (requested.path.rstrip("/") or "/"):
                return False

            actual_params = parse_qs(actual.query, keep_blank_values=True)
            requested_params = parse_qs(requested.query, keep_blank_values=True)
            for key, values in requested_params.items():
                if actual_params.get(key) != values:
                    return False
            return True
        except (TypeError, ValueError):
            return False

    def _get_application(self):
        """Find Firefox's accessibility application."""
        if self.application is None:
            self.application = find_application("firefox")
        return self.application


    def inspect_window(self, window_title):
        """Inspect the selected webpage in one uniquely matched Firefox window."""
        application = self._get_application()

        if application is None:
            return {
                "success": False,
                "error": "Firefox accessibility application not found.",
            }

        frame_result = find_browser_frame(application, window_title)

        if not frame_result.get("success"):
            return {
                "success": False,
                "error": frame_result.get(
                    "uncertainty",
                    "Could not identify the Firefox window frame.",
                ),
            }

        frame = frame_result["frame"]

        selection = find_selected_browser_document_in_frame(frame)

        if not selection.get("success"):
            return {
                "success": False,
                "error": selection.get(
                    "uncertainty",
                    "Could not identify the selected webpage.",
                ),
                "window_title": window_title,
            }

        address_url = get_browser_url_in_frame(frame)
        document_url = get_document_url(selection.get("document"))

        address_url_source = "address_bar"

        # Firefox can expose an empty URL bar on its internal start pages.
        # Only trust the selected document's URL when it belongs to
        # our explicitly permitted internal-page allowlist.
        if (
            address_url is None
            and selection.get("success") is True
            and is_internal_firefox_navigation_url(document_url)
        ):
            address_url = document_url
            address_url_source = "selected_document_docurl"

        identity_verified = (
            address_url is not None
            and document_url is not None
            and normalize_browser_url(address_url) is not None
            and normalize_browser_url(address_url)
            == normalize_browser_url(document_url)
        )

        navigation_context_verified = (
            selection.get("success") is True
            and is_internal_firefox_navigation_url(address_url)
            and is_internal_firefox_navigation_url(document_url)
            and address_url.strip().casefold()
            == document_url.strip().casefold()
        )

        identity_verified = (
            address_url is not None
            and document_url is not None
            and normalize_browser_url(address_url) is not None
            and normalize_browser_url(address_url)
            == normalize_browser_url(document_url)
        )
        navigation_context_verified = (
            selection.get("success") is True
            and is_internal_firefox_navigation_url(address_url)
            and is_internal_firefox_navigation_url(document_url)
            and address_url.strip().casefold() == document_url.strip().casefold()
        )

        return {
            "success": True,
            "window_title": window_title,
            "selected_tab": selection.get("tab_name"),
            "document_name": selection.get("document_name"),
            "address_url": address_url,
            "document_url": document_url,
            "identity_verified": identity_verified,
            "address_url_source": address_url_source,
            "navigation_context_verified": navigation_context_verified,
            "navigation_context_reason": (
                "The selected Firefox internal page matches the address bar; "
                "only an explicitly requested navigation is permitted."
                if navigation_context_verified else None
            ),
        }


    def list_tabs(self, window_title=None):
        """
        Return Firefox's visible browser tabs.

        If window_title is supplied, inspect only the uniquely identified
        Firefox accessibility frame for that window. Otherwise, preserve
        the existing application-wide behavior.

        Sidebar tabs are excluded using their position. This follows the
        layout verified on the current desktop and may need adjustment if
        Firefox's toolbar layout changes.
        """
        application = self._get_application()
        if application is None:
            return {
                "success": False,
                "error": "Firefox accessibility application not found.",
                "tabs": [],
            }

        root = application

        if window_title is not None:
            frame_result = find_browser_frame(application, window_title)

            if not frame_result.get("success"):
                return {
                    "success": False,
                    "error": frame_result.get(
                        "uncertainty",
                        "Could not identify the requested Firefox window.",
                    ),
                    "tabs": [],
                }

            root = frame_result["frame"]

        tabs = []

        for element in get_ui_elements(root):
            if element.get("role") != "page tab":
                continue

            node = element.get("node")
            if node is None:
                continue

            try:
                parent = node.get_parent()
                if not parent or parent.get_role_name() != "page tab list":
                    continue

                bounds = element.get("bounds") or {}

                # Exclude Firefox sidebar tabs.
                if bounds.get("y", 9999) > 100:
                    continue

                state = node.getState()
                selected = state.contains(Atspi.StateType.SELECTED)

                tabs.append({
                    "name": str(element.get("name", "")),
                    "selected": selected,
                    "node": node,
                    "bounds": bounds,
                })

            except Exception:
                continue

        return {
            "success": True,
            "tabs": tabs,
        }

    def select_tab(self, window_title, tab_name):
        """
        Select a uniquely named tab in one explicitly identified Firefox
        window and verify that Firefox reports it as selected.

        Tab names must be unique within the target window. This deliberately
        refuses ambiguous matches instead of guessing.
        """
        if not isinstance(window_title, str) or not window_title.strip():
            return {
                "success": False,
                "verified": False,
                "error": "An explicit Firefox window title is required.",
            }

        if not isinstance(tab_name, str) or not tab_name.strip():
            return {
                "success": False,
                "verified": False,
                "error": "A non-empty tab name is required.",
            }

        window_title = window_title.strip()
        tab_name = tab_name.strip()

        try:
            tabs_result = self.list_tabs(window_title=window_title)
            if not tabs_result.get("success"):
                return {
                    "success": False,
                    "verified": False,
                    "error": "Could not inspect tabs in the target window.",
                    "details": tabs_result,
                }

            matches = [
                tab for tab in tabs_result.get("tabs", [])
                if tab.get("name", "").strip() == tab_name
            ]

            if len(matches) != 1:
                return {
                    "success": False,
                    "verified": False,
                    "error": (
                        "The requested tab name must match exactly one tab "
                        "in the target Firefox window."
                    ),
                    "match_count": len(matches),
                    "available_tabs": [
                        tab.get("name", "")
                        for tab in tabs_result.get("tabs", [])
                    ],
                }

            target = matches[0]
            if target.get("selected"):
                return {
                    "success": True,
                    "verified": True,
                    "already_selected": True,
                    "window_title": window_title,
                    "tab": tab_name,
                }

            node = target.get("node")
            if node is None:
                return {
                    "success": False,
                    "verified": False,
                    "error": "The target tab has no accessibility node.",
                }

            action_interface = node.queryAction()
            action_count = action_interface.nActions
            switch_indexes = [
                index
                for index in range(action_count)
                if action_interface.getName(index) == "switch"
            ]

            if len(switch_indexes) != 1:
                return {
                    "success": False,
                    "verified": False,
                    "error": "The target tab does not expose one unique switch action.",
                    "available_actions": [
                        action_interface.getName(index)
                        for index in range(action_count)
                    ],
                }

            if not action_interface.doAction(switch_indexes[0]):
                return {
                    "success": False,
                    "verified": False,
                    "error": "Firefox rejected the tab-switch accessibility action.",
                }

            import time
            deadline = time.monotonic() + 3

            while time.monotonic() < deadline:
                time.sleep(0.1)
                updated = self.list_tabs(window_title=window_title)
                if not updated.get("success"):
                    continue

                selected = [
                    tab for tab in updated.get("tabs", [])
                    if tab.get("selected")
                ]

                if len(selected) == 1 and selected[0].get("name", "").strip() == tab_name:
                    return {
                        "success": True,
                        "verified": True,
                        "already_selected": False,
                        "window_title": window_title,
                        "tab": tab_name,
                    }

            return {
                "success": False,
                "verified": False,
                "error": "The target tab was not confirmed as selected.",
                "window_title": window_title,
                "requested_tab": tab_name,
            }

        except Exception as error:
            return {
                "success": False,
                "verified": False,
                "error": f"{type(error).__name__}: {error}",
            }

    def select_tab_by_window_id(self, window_id, tab_name):
        """Select and verify a uniquely named tab using a stable window ID."""
        import time

        if window_id is None or not str(window_id).strip():
            return {
                "success": False,
                "verified": False,
                "error": "A window ID is required.",
            }

        if not isinstance(tab_name, str) or not tab_name.strip():
            return {
                "success": False,
                "verified": False,
                "error": "A non-empty tab name is required.",
            }

        tab_name = tab_name.strip()

        try:
            title_result = self._get_window_title_for_id(window_id)
            if not title_result.get("success"):
                return {
                    "success": False,
                    "verified": False,
                    "error": "Could not resolve the target window.",
                    "details": title_result,
                }

            tabs_result = self.list_tabs(
                window_title=title_result["window_title"]
            )
            if not tabs_result.get("success"):
                return {
                    "success": False,
                    "verified": False,
                    "error": "Could not inspect tabs in the target window.",
                    "details": tabs_result,
                }

            matches = [
                tab for tab in tabs_result.get("tabs", [])
                if tab.get("name", "").strip() == tab_name
            ]

            if len(matches) != 1:
                return {
                    "success": False,
                    "verified": False,
                    "error": "The requested tab name must match exactly one tab.",
                    "match_count": len(matches),
                    "available_tabs": [
                        tab.get("name", "")
                        for tab in tabs_result.get("tabs", [])
                    ],
                }

            target = matches[0]

            if target.get("selected"):
                return {
                    "success": True,
                    "verified": True,
                    "already_selected": True,
                    "window_id": str(window_id),
                    "tab": tab_name,
                }

            node = target.get("node")
            if node is None:
                return {
                    "success": False,
                    "verified": False,
                    "error": "The target tab has no accessibility node.",
                }

            action_interface = node.queryAction()
            switch_indexes = [
                index
                for index in range(action_interface.nActions)
                if action_interface.getName(index) == "switch"
            ]

            if len(switch_indexes) != 1:
                return {
                    "success": False,
                    "verified": False,
                    "error": "The target tab does not expose one unique switch action.",
                    "available_actions": [
                        action_interface.getName(index)
                        for index in range(action_interface.nActions)
                    ],
                }

            if not action_interface.doAction(switch_indexes[0]):
                return {
                    "success": False,
                    "verified": False,
                    "error": "Firefox rejected the tab-switch accessibility action.",
                }

            deadline = time.monotonic() + 3

            while time.monotonic() < deadline:
                time.sleep(0.1)

                # Refresh the title after each switch; Firefox may change it.
                title_result = self._get_window_title_for_id(window_id)
                if not title_result.get("success"):
                    continue

                updated = self.list_tabs(
                    window_title=title_result["window_title"]
                )
                if not updated.get("success"):
                    continue

                selected = [
                    tab for tab in updated.get("tabs", [])
                    if tab.get("selected")
                ]

                if (
                    len(selected) == 1
                    and selected[0].get("name", "").strip() == tab_name
                ):
                    return {
                        "success": True,
                        "verified": True,
                        "already_selected": False,
                        "window_id": str(window_id),
                        "tab": tab_name,
                        "window_title": title_result["window_title"],
                    }

            return {
                "success": False,
                "verified": False,
                "error": "The target tab was not confirmed as selected.",
                "window_id": str(window_id),
                "requested_tab": tab_name,
            }

        except Exception as error:
            return {
                "success": False,
                "verified": False,
                "error": f"{type(error).__name__}: {error}",
            }

    def get_active_tab(self):
        """Return the currently selected Firefox browser tab."""
        result = self.list_tabs()

        if not result["success"]:
            return result

        active = [
            {
                "name": tab["name"],
                "bounds": tab["bounds"],
            }
            for tab in result["tabs"]
            if tab["selected"]
        ]

        if not active:
            return {
                "success": False,
                "error": "Could not identify the selected Firefox tab.",
            }

        return {
            "success": True,
            "tab": active[0],
        }

    def find_tabs_by_title(self, title):
        """Find existing Firefox tabs by title without switching tabs."""
        if not isinstance(title, str) or not title.strip():
            return {
                "success": False,
                "error": "A non-empty tab title is required.",
                "matches": [],
            }

        result = self.list_tabs()

        if not result["success"]:
            return result

        wanted = title.strip().casefold()

        matches = [
            {
                "name": tab["name"],
                "selected": tab["selected"],
            }
            for tab in result["tabs"]
            if wanted in tab["name"].casefold()
        ]

        return {
            "success": True,
            "matches": matches,
            "count": len(matches),
        }

    def get_tab_urls(self):
        """Read the active tab URL without switching between Firefox tabs."""
        application = self._get_application()

        if application is None:
            return {
                "success": False,
                "error": "Firefox accessibility application not found.",
                "tabs": [],
                "errors": [],
            }

        tab_result = self.list_tabs()

        if not tab_result["success"]:
            return {
                "success": False,
                "error": "Could not inspect Firefox tabs.",
                "tabs": [],
                "errors": [],
            }

        active_tab = next(
            (
                tab for tab in tab_result["tabs"]
                if tab["selected"]
            ),
            None,
        )

        if active_tab is None:
            return {
                "success": False,
                "error": "Could not identify the active Firefox tab.",
                "tabs": [],
                "errors": [],
            }

        try:
            url = get_browser_url(application)

            return {
                "success": True,
                "tabs": [
                    {
                        "name": active_tab["name"],
                        "url": url,
                        "selected": True,
                    }
                ],
                "errors": [],
                "active_only": True,
            }

        except Exception as error:
            return {
                "success": False,
                "error": f"{type(error).__name__}: {error}",
                "tabs": [],
                "errors": [],
            }

    

    def find_by_url(self, url):
        """
        Find a tab by URL.

        A URL with a meaningful path must match the same hostname and path.
        A hostname-only URL matches by hostname, but ambiguity is reported.
        """
        if not isinstance(url, str) or not url.strip():
            return {
                "success": False,
                "error": "A non-empty URL or hostname is required.",
                "matches": [],
            }

        requested = url.strip()
        parsed = urlparse(
            requested if "://" in requested else f"https://{requested}"
        )

        wanted_host = (parsed.hostname or "").lower()
        wanted_path = parsed.path.rstrip("/") or "/"
        has_specific_path = wanted_path != "/"

        if not wanted_host:
            return {
                "success": False,
                "error": f"Invalid URL or hostname: {url!r}",
                "matches": [],
            }

        result = self.get_tab_urls()

        if not result["success"]:
            return {
                "success": False,
                "error": "Could not reliably inspect all browser tabs.",
                "details": result,
                "matches": [],
            }

        candidates = []

        for tab in result["tabs"]:
            candidate = tab.get("url")
            if not candidate:
                continue

            candidate_parsed = urlparse(candidate)
            candidate_host = (candidate_parsed.hostname or "").lower()
            candidate_path = candidate_parsed.path.rstrip("/") or "/"

            if candidate_host != wanted_host:
                continue

            candidates.append({
                "name": tab["name"],
                "url": candidate,
                "path": candidate_path,
            })

        if has_specific_path:
            matches = [
                tab for tab in candidates
                if tab["path"] == wanted_path
            ]
        else:
            matches = candidates

        if len(matches) > 1:
            return {
                "success": False,
                "error": (
                    f"Multiple tabs match the requested "
                    f"{'URL' if has_specific_path else 'hostname'}."
                ),
                "matches": matches,
            }

        match = matches[0] if matches else None

        if match is not None:
            match = {
                "name": match["name"],
                "url": match["url"],
            }

        return {
            "success": True,
            "match": match,
            "matches": [match] if match else [],
        }

    def switch_to_url(self, url):
        """Switch to the unique existing tab matching a URL's hostname."""
        result = self.find_by_url(url)

        if not result["success"]:
            return result

        match = result["match"]

        if match is None:
            return {
                "success": False,
                "error": f"No existing tab found for {url!r}.",
            }

        return self.switch_to_tab(match["name"])

    def switch_to_tab(self, title):
        """Switch to an existing browser tab whose title contains title."""
        if not title or not title.strip():
            return {
                "success": False,
                "error": "A tab title or title fragment is required.",
            }

        result = self.list_tabs()
        if not result["success"]:
            return result

        wanted = title.strip().casefold()

        matches = [
            tab for tab in result["tabs"]
            if wanted in tab["name"].casefold()
        ]

        if not matches:
            return {
                "success": False,
                "error": f"No Firefox tab matched {title!r}.",
            }

        if len(matches) > 1:
            return {
                "success": False,
                "error": (
                    f"Multiple Firefox tabs matched {title!r}; "
                    "provide a more specific title."
                ),
                "matches": [tab["name"] for tab in matches],
            }

        target = matches[0]

        if target["selected"]:
            return {
                "success": True,
                "tab": target["name"],
                "already_selected": True,
            }

        try:
            action = target["node"].queryAction()

            action_index = next(
                (
                    index
                    for index in range(action.nActions)
                    if action.getName(index).lower() == "switch"
                ),
                None,
            )

            if action_index is None:
                return {
                    "success": False,
                    "error": "The tab does not expose a switch action.",
                }

            if not action.doAction(action_index):
                return {
                    "success": False,
                    "error": "Firefox rejected the tab switch action.",
                }

            updated = self.list_tabs()
            if not updated["success"]:
                return updated

            selected = [
                tab for tab in updated["tabs"]
                if tab["selected"]
            ]

            if len(selected) == 1 and selected[0]["name"] == target["name"]:
                return {
                    "success": True,
                    "tab": target["name"],
                    "already_selected": False,
                }

            return {
                "success": False,
                "error": "Tab switch was not verified.",
                "selected_tabs": [tab["name"] for tab in selected],
            }

        except Exception as error:
            return {
                "success": False,
                "error": f"{type(error).__name__}: {error}",
            }

    def navigate_current_tab(self, url, window_title=None):
        """
        Navigate a selected tab in one explicitly identified Firefox window.

        Navigation is refused when the target window cannot be uniquely
        identified or its current webpage identity cannot be verified.
        """
        import subprocess
        import time

        if not isinstance(url, str) or not url.strip():
            return {
                "success": False,
                "error": "A non-empty URL is required.",
            }

        url = url.strip()

        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        requested = urlparse(url)

        if not requested.hostname:
            return {
                "success": False,
                "error": "The requested URL has no valid hostname.",
            }

        # Do not guess which Firefox window should receive navigation.
        if not isinstance(window_title, str) or not window_title.strip():
            return {
                "success": False,
                "error": (
                    "A specific Firefox window title is required "
                    "for safe navigation."
                ),
            }

        window_title = window_title.strip()

        try:
            # Resolve the exact window title to one unique desktop window ID.
            from modules.automation.window_controller import (
                find_window_by_exact_title,
            )

            window_result = find_window_by_exact_title(window_title)

            if not window_result.get("success"):
                return {
                    "success": False,
                    "error": "Could not uniquely identify the target window.",
                    "details": window_result,
                }

            window_id = window_result["window_id"]

            # Verify the currently selected document in this exact window.
            before = self.inspect_window(window_title)

            if not before.get("success"):
                return {
                    "success": False,
                    "error": "Could not inspect the target Firefox window.",
                    "details": before,
                }

            before_context_verified = (
                before.get("identity_verified") is True
                or before.get("navigation_context_verified") is True
            )
            if not before_context_verified:
                return {
                    "success": False,
                    "error": (
                        "The target window's selected webpage identity or "
                        "internal navigation context could not be verified."
                    ),
                    "observation": before,
                }

            # Activate the specific window and verify activation.
            activation = activate_window(
                window_id,
                expected_title_fragment="Mozilla Firefox",
            )

            if not activation.get("success"):
                return {
                    "success": False,
                    "error": "Could not activate the target Firefox window.",
                    "details": activation,
                }

            time.sleep(0.3)

            # Reinspect after activation. Refuse to type if the selected
            # document is no longer verifiable.
            before = self.inspect_window(window_title)

            before_context_verified = (
                before.get("identity_verified") is True
                or before.get("navigation_context_verified") is True
            )
            if not before.get("success") or not before_context_verified:
                return {
                    "success": False,
                    "error": (
                        "The target webpage identity or internal navigation "
                        "context could not be verified after window activation."
                    ),
                    "observation": before,
                }

            subprocess.run(
                ["xdotool", "key", "--clearmodifiers", "ctrl+l"],
                check=True,
                capture_output=True,
                text=True,
                timeout=3,
            )

            subprocess.run(
                [
                    "xdotool",
                    "type",
                    "--clearmodifiers",
                    "--delay",
                    "30",
                    "--",
                    url,
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=10,
            )

            subprocess.run(
                ["xdotool", "key", "--clearmodifiers", "Return"],
                check=True,
                capture_output=True,
                text=True,
                timeout=3,
            )

            # Verify the destination using the same window's accessibility
            # frame, not the application-wide selected-tab listing.
            deadline = time.monotonic() + 10

            last_observation = None

            while time.monotonic() < deadline:
                time.sleep(0.5)

                # The title can change after navigation, so find the window
                # by its stable ID and read its current title.
                windows_result = subprocess.run(
                    ["wmctrl", "-l"],
                    capture_output=True,
                    text=True,
                    timeout=3,
                    check=True,
                )

                current_titles = []

                for line in windows_result.stdout.splitlines():
                    parts = line.split(None, 3)

                    if len(parts) != 4:
                        continue

                    if parts[0].lower() == window_id.lower():
                        current_titles.append(parts[3])

                if len(current_titles) != 1:
                    continue

                current_title = current_titles[0]
                last_observation = self.inspect_window(current_title)

                if not last_observation.get("success"):
                    continue

                if last_observation.get("identity_verified") is not True:
                    continue

                actual_url = last_observation.get("document_url")

                if not actual_url:
                    continue

                if self._destination_matches(actual_url, url):
                    return {
                        "success": True,
                        "window_id": window_id,
                        "window_title": current_title,
                        "url": actual_url,
                        "requested_url": url,
                        "tab": last_observation.get("selected_tab"),
                        "request_submitted": True,
                        "verified": True,
                        "identity_verified": True,
                    }

            return {
                "success": False,
                "error": (
                    "Navigation was submitted, but the destination "
                    "could not be verified in the target window."
                ),
                "window_id": window_id,
                "requested_url": url,
                "request_submitted": True,
                "verified": False,
                "last_observation": last_observation,
            }

        except (OSError, subprocess.SubprocessError, ValueError) as error:
            return {
                "success": False,
                "error": f"{type(error).__name__}: {error}",
            }
          

        
    def _get_window_title_for_id(self, window_id):
        """Resolve the current desktop title for one stable window ID."""
        import subprocess

        if window_id is None or not str(window_id).strip():
            return {
                "success": False,
                "error": "A window ID is required.",
            }

        try:
            result = subprocess.run(
                ["wmctrl", "-l"],
                capture_output=True,
                text=True,
                timeout=3,
                check=True,
            )

            matches = []

            for line in result.stdout.splitlines():
                parts = line.split(None, 3)
                if len(parts) != 4:
                    continue

                try:
                    same_window = (
                        int(parts[0], 16) == int(str(window_id), 16)
                    )
                except ValueError:
                    same_window = (
                        parts[0].strip().lower()
                        == str(window_id).strip().lower()
                    )

                if same_window:
                    matches.append(parts[3])

            if len(matches) != 1:
                return {
                    "success": False,
                    "error": (
                        "The window ID did not resolve to exactly one "
                        "visible desktop window."
                    ),
                    "match_count": len(matches),
                    "window_id": str(window_id),
                }

            return {
                "success": True,
                "window_id": str(window_id),
                "window_title": matches[0],
            }

        except (OSError, subprocess.SubprocessError) as error:
            return {
                "success": False,
                "error": f"{type(error).__name__}: {error}",
                "window_id": str(window_id),
            }

    def open_new_tab(self, url, window_title=None):
        """
        Open a URL in a new tab of one explicitly identified Firefox window.

        Success requires evidence that:
        - the target window was uniquely identified;
        - the original selected webpage was verified;
        - a new tab appeared in the same window;
        - the new tab is selected and its destination URL is verified.

        A submitted keyboard request alone is never considered success.
        """
        import subprocess
        import time

        from modules.automation.window_controller import (
            find_window_by_exact_title,
        )

        if not isinstance(url, str) or not url.strip():
            return {
                "success": False,
                "verified": False,
                "error": "A non-empty URL is required.",
            }

        if not isinstance(window_title, str) or not window_title.strip():
            return {
                "success": False,
                "verified": False,
                "error": "An explicit Firefox window title is required.",
            }

        url = url.strip()
        if not url.startswith(("https://", "http://")):
            url = "https://" + url

        requested = urlparse(url)
        if not requested.hostname:
            return {
                "success": False,
                "verified": False,
                "error": "The requested URL has no valid hostname.",
            }

        window_title = window_title.strip()

        try:
            window_result = find_window_by_exact_title(window_title)
            if not window_result.get("success"):
                return {
                    "success": False,
                    "verified": False,
                    "error": "Could not uniquely identify the target window.",
                    "details": window_result,
                }

            window_id = window_result["window_id"]

            before = self.inspect_window(window_title)
            if (
                not before.get("success")
                or (
                    before.get("identity_verified") is not True
                    and before.get("navigation_context_verified") is not True
                )
                or not before.get("selected_tab")
                or not before.get("document_url")
            ):
                return {
                    "success": False,
                    "verified": False,
                    "error": "The original selected webpage could not be verified.",
                    "observation": before,
                }

            tabs_before = self.list_tabs(window_title=window_title)
            if not tabs_before.get("success"):
                return {
                    "success": False,
                    "verified": False,
                    "error": "Could not enumerate tabs in the target window.",
                    "details": tabs_before,
                }

            original_tab = before["selected_tab"]
            original_url = before["document_url"]
            original_count = len(tabs_before.get("tabs", []))
            selected_before = [
                tab for tab in tabs_before["tabs"] if tab.get("selected")
            ]

            if (
                len(selected_before) != 1
                or selected_before[0].get("name") != original_tab
                or original_count < 1
            ):
                return {
                    "success": False,
                    "verified": False,
                    "error": "The original selected tab is ambiguous.",
                    "tabs": tabs_before.get("tabs", []),
                }

            activation = activate_window(
                window_id,
                expected_title_fragment="Mozilla Firefox",
            )
            if not activation.get("success"):
                return {
                    "success": False,
                    "verified": False,
                    "error": "Could not activate the target Firefox window.",
                    "details": activation,
                }

            time.sleep(0.3)

            # Recheck the selected webpage after activating the window.
            before_active = self.inspect_window(window_title)
            if (
                not before_active.get("success")
                or (
                    before_active.get("identity_verified") is not True
                    and before_active.get("navigation_context_verified") is not True
                )
                or before_active.get("selected_tab") != original_tab
                or before_active.get("document_url") != original_url
            ):
                return {
                    "success": False,
                    "verified": False,
                    "error": (
                        "The original tab changed or became unverifiable "
                        "during window activation."
                    ),
                    "observation": before_active,
                }

            # Firefox's address-bar Alt+Enter opens the entered URL in a
            # new tab in the currently active Firefox window.
            subprocess.run(
                ["xdotool", "key", "--clearmodifiers", "ctrl+l"],
                check=True,
                capture_output=True,
                text=True,
                timeout=3,
            )
            subprocess.run(
                [
                    "xdotool", "type", "--clearmodifiers",
                    "--delay", "25", "--", url,
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=10,
            )
            subprocess.run(
                ["xdotool", "key", "--clearmodifiers", "alt+Return"],
                check=True,
                capture_output=True,
                text=True,
                timeout=3,
            )

            expected_host = (requested.hostname or "").lower()
            expected_path = requested.path.rstrip("/") or "/"
            deadline = time.monotonic() + 12
            last_observation = None

            while time.monotonic() < deadline:
                time.sleep(0.5)

                windows_result = subprocess.run(
                    ["wmctrl", "-l"],
                    capture_output=True,
                    text=True,
                    timeout=3,
                    check=True,
                )

                matching_titles = []
                for line in windows_result.stdout.splitlines():
                    parts = line.split(None, 3)
                    if len(parts) != 4:
                        continue
                    try:
                        same_window = int(parts[0], 16) == int(window_id, 16)
                    except ValueError:
                        same_window = parts[0].lower() == window_id.lower()

                    if same_window:
                        matching_titles.append(parts[3])

                if len(matching_titles) != 1:
                    continue

                current_title = matching_titles[0]
                last_observation = self.inspect_window(current_title)

                if (
                    not last_observation.get("success")
                    or last_observation.get("identity_verified") is not True
                ):
                    continue

                actual_url = last_observation.get("document_url")
                if not actual_url:
                    continue

                actual = urlparse(actual_url)
                actual_host = (actual.hostname or "").lower()
                actual_path = actual.path.rstrip("/") or "/"

                host_matches = (
                    actual_host == expected_host
                    or actual_host.removeprefix("www.")
                    == expected_host.removeprefix("www.")
                )
                if not host_matches or actual_path != expected_path:
                    continue

                tabs_after = self.list_tabs(window_title=current_title)
                if not tabs_after.get("success"):
                    continue

                after_tabs = tabs_after.get("tabs", [])
                selected_after = [
                    tab for tab in after_tabs if tab.get("selected")
                ]

                original_still_present = any(
                    tab.get("name") == original_tab
                    for tab in after_tabs
                )

                destination_tab = last_observation.get("selected_tab")

                if (
                    len(after_tabs) <= original_count
                    or len(selected_after) != 1
                    or selected_after[0].get("name") != destination_tab
                    or not original_still_present
                    or not destination_tab
                    or destination_tab == original_tab
                ):
                    continue

                # Verify that the original tab remains present without
                # switching away from the destination tab.
                if not original_still_present:
                    return {
                        "success": False,
                        "verified": False,
                        "request_submitted": True,
                        "error": (
                            "The destination opened, but the original tab "
                            "could not be confirmed as present."
                        ),
                        "window_id": window_id,
                        "original_tab": original_tab,
                        "original_url_before": original_url,
                        "requested_url": url,
                    }

                # Verify that the destination is still the selected tab
                # and that its document URL matches the requested URL.
                destination_after = self.inspect_window(current_title)

                if (
                    not destination_after.get("success")
                    or destination_after.get("identity_verified") is not True
                    or destination_after.get("selected_tab") != destination_tab
                    or not destination_after.get("document_url")
                    or normalize_browser_url(
                        destination_after["document_url"]
                    ) != normalize_browser_url(actual_url)
                ):
                    return {
                        "success": False,
                        "verified": False,
                        "request_submitted": True,
                        "error": (
                            "The destination tab could not be verified "
                            "without switching tabs."
                        ),
                        "destination_observation_after": destination_after,
                        "window_id": window_id,
                        "requested_url": url,
                    }

                last_observation = destination_after
                actual_url = destination_after["document_url"]
                return {
                    "success": True,
                    "verified": True,
                    "identity_verified": True,
                    "request_submitted": True,
                    "window_id": window_id,
                    "window_title": current_title,
                    "original_tab": original_tab,
                    "original_url_before": original_url,
                    "original_tab_still_present": True,
                    "tab_count_before": original_count,
                    "tab_count_after": len(after_tabs),
                    "tab": last_observation.get("selected_tab"),
                    "url": actual_url,
                    "requested_url": url,
                }

            return {
                "success": False,
                "verified": False,
                "request_submitted": True,
                "error": (
                    "The new tab and its destination could not be verified "
                    "in the target Firefox window."
                ),
                "window_id": window_id,
                "requested_url": url,
                "last_observation": last_observation,
            }

        except (OSError, subprocess.SubprocessError, ValueError) as error:
            return {
                "success": False,
                "verified": False,
                "error": f"{type(error).__name__}: {error}",
            }
