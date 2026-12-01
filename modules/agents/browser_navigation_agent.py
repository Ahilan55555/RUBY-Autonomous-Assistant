from modules.automation.apps import (
    open_firefox
)

from core.world_state import (
    update_state,

)

from modules.automation.browser_tabs import BrowserTabController

from modules.automation.window_controller import (
    activate_window,
    find_window_by_exact_title,
    normalize_window_id,
)

from modules.perception.browser_observer import BrowserObserver
from urllib.parse import urlparse


import subprocess

import pyautogui

import time


class BrowserNavigationAgent:

    def __init__(self):
        self.tabs = BrowserTabController()

    def _resolve_verified_window(self, window_title):
        """
        Resolve one exact Firefox window title and verify its webpage.

        Returns a window ID only if the title uniquely identifies a
        desktop window and its selected document URL matches its address bar.
        """
        window_result = find_window_by_exact_title(window_title)

        if not window_result.get("success"):
            return {
                "success": False,
                "error": "Could not uniquely identify the Firefox window.",
                "details": window_result,
            }

        window_id = window_result["window_id"]

        inspection = self.tabs.inspect_window(window_title)

        if not inspection.get("success"):
            return {
                "success": False,
                "error": "Could not inspect the requested Firefox window.",
                "details": inspection,
            }

        identity_verified = inspection.get("identity_verified") is True
        navigation_context_verified = (
            inspection.get("navigation_context_verified") is True
        )
        if not identity_verified and not navigation_context_verified:
            return {
                "success": False,
                "error": "The selected webpage identity or internal navigation context is unverified.",
                "details": inspection,
            }

        return {
            "success": True,
            "window_id": window_id,
            "window_title": window_title,
            "inspection": inspection,
            "identity_verified": identity_verified,
            "navigation_context_verified": navigation_context_verified,
        }

    def _open_destination(
        self,
        url,
        expected_domain,
        website_name,
        policy="default",
        window_title=None,
    ):
        """
        Navigate only in an explicitly identified and verified Firefox window.

        Until safe window-scoped tab selection is implemented, only the
        current-tab policy is supported.
        """
        print(
            f"[Browser Navigation] Navigating to {website_name}: {url}"
        )

        if policy not in {"default", "current", "new"}:
            print(
                f"[Browser Navigation] Unsupported navigation policy: {policy}"
            )
            return False

        if policy not in {"current", "new"}:
            print(
                "[Browser Navigation] Refusing unsupported navigation "
                f"policy: {policy}"
            )
            return False

        if not isinstance(window_title, str) or not window_title.strip():
            print(
                "[Browser Navigation] Refusing navigation: an explicit "
                "Firefox window title is required."
            )
            return False

        window_title = window_title.strip()

        try:
            # New-tab navigation uses the controller's verified workflow.
            # Do not fall through to the current-tab navigation path.
            if policy == "new":
                result = self.tabs.open_new_tab(
                    url,
                    window_title=window_title,
                )

                if (
                    not isinstance(result, dict)
                    or result.get("success") is not True
                    or result.get("verified") is not True
                ):
                    print(
                        "[Browser Navigation] New-tab navigation "
                        "failed or could not be verified:",
                        result,
                    )
                    return False

                update_state("active_app", "firefox")
                update_state("current_website", website_name)

                print(
                    "[Browser Navigation] New tab verified:",
                    result.get("actual_url", url),
                )
                return True

            resolved = self._resolve_verified_window(window_title)

            if not resolved.get("success"):
                print(
                    "[Browser Navigation] Window resolution failed:",
                    resolved.get("error"),
                    resolved.get("details"),
                )
                return False

            window_id = resolved["window_id"]

            activation = activate_window(
                window_id,
                expected_title_fragment="Mozilla Firefox",
            )

            if not activation.get("success"):
                print(
                    "[Browser Navigation] Window activation failed:",
                    activation.get("error"),
                )
                return False

            # Inspect the same window after activation.
            before = self.tabs.inspect_window(window_title)

            before_context_verified = (
                before.get("identity_verified") is True
                or before.get("navigation_context_verified") is True
            )
            if not before.get("success") or not before_context_verified:
                print(
                    "[Browser Navigation] Refusing navigation: webpage "
                    "identity could not be verified after activation.",
                    before,
                )
                return False

            navigation_result = self.tabs.navigate_current_tab(
                url,
                window_title=window_title,
            )

            if not navigation_result.get("success"):
                print(
                    "[Browser Navigation] Navigation failed:",
                    navigation_result.get("error"),
                )
                return False

            # Verify the destination in the same desktop window.
            # Its title may change after navigation, so look up the
            # current title using the original stable window ID.
            deadline = time.monotonic() + 10
            last_observation = None

            while time.monotonic() < deadline:
                time.sleep(0.5)

                windows = subprocess.run(
                    ["wmctrl", "-l"],
                    capture_output=True,
                    text=True,
                    timeout=3,
                    check=True,
                )

                matching_titles = []

                for line in windows.stdout.splitlines():
                    parts = line.split(None, 3)

                    if len(parts) == 4:
                        listed_id = normalize_window_id(parts[0])
                        expected_id = normalize_window_id(window_id)

                        if (
                            listed_id is not None
                            and expected_id is not None
                            and listed_id == expected_id
                        ):
                            matching_titles.append(parts[3])

                if len(matching_titles) != 1:
                    continue

                current_title = matching_titles[0]
                last_observation = self.tabs.inspect_window(current_title)

                if not last_observation.get("success"):
                    continue

                if last_observation.get("identity_verified") is not True:
                    continue

                actual_url = last_observation.get("document_url") or ""
                parsed = urlparse(actual_url)
                hostname = (parsed.hostname or "").lower()

                domain_matches = (
                    hostname == expected_domain.lower()
                    or hostname.endswith("." + expected_domain.lower())
                )

                if domain_matches:
                    selected_tab = last_observation.get("selected_tab")
                    document_name = last_observation.get("document_name")

                    if not selected_tab or not document_name:
                        continue

                    update_state("active_app", "firefox")
                    update_state("current_website", website_name)

                    print(
                        "[Browser Navigation] Navigation verified:",
                        actual_url,
                    )
                    return True

            print(
                "[Browser Navigation] Destination verification failed.",
                "Expected domain:",
                expected_domain,
                "| Last observation:",
                last_observation,
            )
            return False

        except Exception as exc:
            print(
                "[Browser Navigation] Unexpected navigation error:",
                f"{type(exc).__name__}: {exc}",
            )
            return False

    def _prepare_browser(self, window_id=None):
        """
        Open Firefox and optionally activate a specific, known window.

        When no window ID is supplied, this method does not guess which
        Firefox window should receive navigation.
        """
        print("[Browser Navigation] Opening/focusing Firefox.")

        open_firefox()
        time.sleep(1)

        if window_id is None:
            print(
                "[Browser Navigation] No specific Firefox window ID "
                "was supplied; refusing to guess."
            )
            return {
                "success": False,
                "error": "A specific Firefox window ID is required.",
            }

        activation = activate_window(
            window_id,
            expected_title_fragment="Mozilla Firefox",
        )

        if not activation.get("success"):
            print(
                "[Browser Navigation] Could not activate Firefox:",
                activation.get("error"),
            )
            return activation

        print(
            "[Browser Navigation] Firefox activated:",
            activation.get("title"),
        )

        return activation

    def _verify_navigation(self, expected_domain, timeout=10):
        
        observer = BrowserObserver()
        deadline = time.time() + timeout

        while time.time() < deadline:
            observation = observer.observe()
            url = observation.url

            if url:
                normalized_url = url.strip()

                if not normalized_url.startswith(("http://", "https://")):
                    normalized_url = "https://" + normalized_url

                hostname = (urlparse(normalized_url).hostname or "").lower()

                if (
                    hostname == expected_domain
                    or hostname.endswith("." + expected_domain)
                ):
                    print(
                        "[Browser Navigation] Navigation verified:",
                        url
                    )
                    return True

            time.sleep(1)

        print(
            "[Browser Navigation] Navigation verification failed.",
            "Expected domain:",
            expected_domain
        )
        return False
        
    def open_google(self, policy="current", window_title=None):
        return self._open_destination(
            "https://www.google.com",
            "google.com",
            "google",
            policy=policy,
            window_title=window_title,
        )

    def open_youtube(self, policy="current", window_title=None):
        return self._open_destination(
            "https://www.youtube.com",
            "youtube.com",
            "youtube",
            policy=policy,
            window_title=window_title,
        )

    def open_chatgpt(self, policy="current", window_title=None):
        return self._open_destination(
            "https://chatgpt.com",
            "chatgpt.com",
            "chatgpt",
            policy=policy,
            window_title=window_title,
        )

