import gi


from urllib.parse import urlparse

from modules.automation.accessibility import get_browser_url

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi

from modules.automation.accessibility import (
    find_application,
    get_ui_elements,
)


class BrowserTabController:
    """Control Firefox tabs through the existing accessibility interface."""

    def __init__(self):
        self.application = None

    def _get_application(self):
        """Find Firefox's accessibility application."""
        if self.application is None:
            self.application = find_application("firefox")
        return self.application

    def list_tabs(self):
        """
        Return Firefox's visible browser tabs.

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

        tabs = []

        for element in get_ui_elements(application):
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

    def navigate_current_tab(self, url):
        """Navigate the active Firefox tab using X11 keyboard control."""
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

        active_result = self.get_active_tab()

        if not active_result.get("success"):
            return {
                "success": False,
                "error": "Could not identify the active Firefox tab.",
                "details": active_result,
            }

        try:
            # Find the Firefox window.
            result = subprocess.run(
                ["wmctrl", "-l", "-x"],
                capture_output=True,
                text=True,
                check=True,
            )

            firefox_windows = [
                line.split(None, 3)
                for line in result.stdout.splitlines()
                if "firefox" in line.lower()
            ]

            if not firefox_windows:
                return {
                    "success": False,
                    "error": "No Firefox window found.",
                }

            # Activate Firefox.
            window_id = firefox_windows[0][0]

            subprocess.run(
                ["wmctrl", "-ia", window_id],
                check=True,
                capture_output=True,
                text=True,
            )

            time.sleep(0.5)

            # Focus the address bar, enter the URL, and navigate.
            subprocess.run(
                ["xdotool", "key", "--clearmodifiers", "ctrl+l"],
                check=True,
                capture_output=True,
                text=True,
            )

            time.sleep(0.3)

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
            )

            subprocess.run(
                ["xdotool", "key", "--clearmodifiers", "Return"],
                check=True,
                capture_output=True,
                text=True,
            )

            # Verify that Firefox reached the requested destination.
            requested = urlparse(url)
            expected_host = (requested.hostname or "").lower()
            expected_path = requested.path.rstrip("/") or "/"

            for _ in range(10):
                time.sleep(0.5)
                observed = self.get_tab_urls()

                if not observed.get("success"):
                    continue

                tabs = observed.get("tabs", [])
                if not tabs or not tabs[0].get("url"):
                    continue

                actual_url = tabs[0]["url"]
                actual = urlparse(actual_url)
                actual_host = (actual.hostname or "").lower()
                actual_path = actual.path.rstrip("/") or "/"

                if (
                    actual_host == expected_host
                    and actual_path == expected_path
                ):
                    return {
                        "success": True,
                        "url": actual_url,
                        "requested_url": url,
                        "tab": tabs[0]["name"],
                        "request_submitted": True,
                        "verified": True,
                    }

            return {
                "success": True,
                "url": url,
                "tab": active_result["tab"]["name"],
                "request_submitted": True,
                "verified": False,
                "warning": (
                    "Navigation was submitted, but the destination "
                    "could not be verified within 5 seconds."
                ),
            }

        except Exception as error:
            return {
                "success": False,
                "error": f"{type(error).__name__}: {error}",
            }
          

        
    def open_new_tab(self, url):
        """Open a URL in a new Firefox tab and report the request result."""
        import subprocess

        if not isinstance(url, str) or not url.strip():
            return {
                "success": False,
                "error": "A non-empty URL is required.",
            }

        url = url.strip()

        try:
            result = subprocess.run(
                ["firefox", "--new-tab", url],
                capture_output=True,
                text=True,
                timeout=10,
            )

            if result.returncode != 0:
                return {
                    "success": False,
                    "error": result.stderr.strip()
                    or "Firefox rejected the new-tab request.",
                }

            return {
                "success": True,
                "url": url,
                "request_submitted": True,
                "verified": False,
            }

        except Exception as error:
            return {
                "success": False,
                "error": f"{type(error).__name__}: {error}",
            }
