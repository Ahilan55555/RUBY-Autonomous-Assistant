from modules.automation.apps import (
    open_firefox
)

from core.world_state import (
    update_state,

)

from modules.automation.browser_tabs import BrowserTabController

from modules.perception.browser_observer import BrowserObserver
from urllib.parse import urlparse


import subprocess

import pyautogui

import time


class BrowserNavigationAgent:

    def __init__(self):
        self.tabs = BrowserTabController()

    def _open_destination(
        self,
        url,
        expected_domain,
        website_name,
        policy="default",
    ):
        """Navigate using the requested browser-tab policy."""
        print(
            f"[Browser Navigation] Navigating to {website_name}: {url}"
        )

        if policy not in {"default", "current", "new"}:
            print(
                f"[Browser Navigation] Unsupported navigation policy: {policy}"
            )
            return False

        if policy == "new":
            print("[Browser Navigation] Opening a new tab.")

            open_result = self.tabs.open_new_tab(url)

            if not open_result.get("success"):
                print(
                    "[Browser Navigation] Failed to open tab:",
                    open_result.get("error"),
                )
                return False

        elif policy == "current":
            print(
                "[Browser Navigation] Navigating in the current tab."
            )

            navigation_result = self.tabs.navigate_current_tab(url)

            if not navigation_result.get("success"):
                print(
                    "[Browser Navigation] Current-tab navigation failed:",
                    navigation_result.get("error"),
                )
                return False

        else:
            title_result = self.tabs.find_tabs_by_title(website_name)

            if not title_result.get("success"):
                print(
                    "[Browser Navigation] Could not inspect browser tabs:",
                    title_result.get("error"),
                )
                return False

            matches = title_result.get("matches", [])

            if len(matches) == 1:
                print(
                    "[Browser Navigation] Existing tab found:",
                    matches[0]["name"],
                )

                switch_result = self.tabs.switch_to_tab(
                    matches[0]["name"]
                )

                if not switch_result.get("success"):
                    print(
                        "[Browser Navigation] Could not switch tabs:",
                        switch_result.get("error"),
                    )
                    return False

            elif len(matches) > 1:
                print(
                    "[Browser Navigation] Multiple tabs match "
                    f"{website_name!r}; refusing to guess."
                )
                return False

            else:
                print(
                    "[Browser Navigation] No matching tab found; "
                    "opening a new tab."
                )

                open_result = self.tabs.open_new_tab(url)

                if not open_result.get("success"):
                    print(
                        "[Browser Navigation] Failed to open tab:",
                        open_result.get("error"),
                    )
                    return False

        deadline = time.time() + 10

        while time.time() < deadline:
            observation = BrowserObserver().observe()
            current_url = observation.url or ""

            if current_url:
                parsed = urlparse(current_url)
                hostname = (parsed.hostname or "").lower()

                if (
                    hostname == expected_domain
                    or hostname.endswith("." + expected_domain)
                ):
                    update_state("active_app", "firefox")
                    update_state("current_website", website_name)

                    print(
                        "[Browser Navigation] Navigation verified:",
                        current_url,
                    )
                    return True

            time.sleep(1)

        print(
            "[Browser Navigation] Could not verify destination:",
            website_name,
        )
        return False

    def _prepare_browser(self):

        print(
            "[Browser Navigation] "
            "Opening/focusing Firefox."
        )

        open_firefox()

        time.sleep(1)

        result = subprocess.run(
            [
                "wmctrl",
                "-l",
                "-x"
            ],
            capture_output=True,
            text=True
        )

        print(
            "\n========== WINDOWS AFTER FOCUS =========="
        )

        print(
            result.stdout
        )

        print(
            "=========================================\n"
        )

        time.sleep(1)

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
        
    def open_google(self, policy="default"):
        return self._open_destination(
            "https://www.google.com",
            "google.com",
            "google",
            policy=policy,
        )

    def open_youtube(self, policy="default"):
        return self._open_destination(
            "https://www.youtube.com",
            "youtube.com",
            "youtube",
            policy=policy,
        )

    def open_chatgpt(self, policy="default"):
        return self._open_destination(
            "https://chatgpt.com",
            "chatgpt.com",
            "chatgpt",
            policy=policy,
        )

