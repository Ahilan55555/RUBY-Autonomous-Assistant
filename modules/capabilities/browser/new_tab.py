"""Verified browser operations that explicitly open a new Firefox tab."""

import shutil
import subprocess
from urllib.parse import quote_plus, urlparse

from core.plan import Plan
from core.task import Task
from modules.agents.browser_navigation_agent import BrowserNavigationAgent
from modules.capabilities.base import Capability


class BrowserNewTabCapability(Capability):
    """Shared verified execution for new-tab browser operations."""

    capability_name = "browser.open_url_new_tab"

    def __init__(self):
        self.navigator = BrowserNavigationAgent()

    def prepare(self, step, mission):
        if mission is not None:
            mission.context.set("browser_new_tab_query", step.query)

    def _build_task(self, url, name):
        task = Task(
            name=name,
            capability=self.capability_name,
            parameters={
                "url": url,
                "website_name": name,
            },
        )

        plan = Plan(goal=name)
        plan.add_task(task)
        return plan

    def build_plan(self, step, mission):
        query = str(getattr(step, "query", "") or "").strip()

        if not query:
            return None

        # Support common spoken names as well as literal website URLs.
        if query.casefold() in {
            "youtube",
            "youtube.com",
            "www.youtube.com",
        }:
            url = "https://www.youtube.com"
        else:
            url = (
                query
                if query.startswith(("http://", "https://"))
                else "https://" + query
            )

        parsed = urlparse(url)

        if not parsed.hostname:
            return None

        return self._build_task(
            url,
            f"Open {parsed.hostname} in a new tab",
        )

    def _unique_verified_firefox_title(self):
        """Return a verified Firefox title only when the choice is unambiguous."""

        if shutil.which("wmctrl") is None:
            return None

        try:
            result = subprocess.run(
                ["wmctrl", "-l"],
                capture_output=True,
                text=True,
                timeout=3,
                check=True,
            )
        except (OSError, subprocess.SubprocessError):
            return None

        titles = []

        for line in result.stdout.splitlines():
            parts = line.split(None, 3)

            if (
                len(parts) == 4
                and "mozilla firefox" in parts[3].casefold()
            ):
                titles.append(parts[3].strip())

        # Do not guess which Firefox window the user intended.
        if len(titles) != 1:
            return None

        title = titles[0]

        resolved = self.navigator._resolve_verified_window(title)

        if (
            not isinstance(resolved, dict)
            or resolved.get("success") is not True
        ):
            return None

        return title

    def execute(self, task, mission):
        parameters = (
            task.parameters
            if isinstance(task.parameters, dict)
            else {}
        )

        url = parameters.get("url")

        if not isinstance(url, str) or not url.strip():
            return {
                "success": False,
                "verified": False,
                "error": "No URL provided.",
            }

        url = url.strip()
        parsed = urlparse(url)

        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
        ):
            return {
                "success": False,
                "verified": False,
                "error": "Invalid website URL.",
            }

        title = self._unique_verified_firefox_title()

        if title is None:
            return {
                "success": False,
                "verified": False,
                "error": (
                    "Could not uniquely identify and verify "
                    "a Firefox window."
                ),
            }

        website_name = (
            parameters.get("website_name")
            or parsed.hostname
        )

        success = self.navigator._open_destination(
            url,
            parsed.hostname.lower().removeprefix("www."),
            website_name,
            policy="new",
            window_title=title,
        )

        verified = success is True

        result = {
            "success": verified,
            "verified": verified,
            "action": self.capability_name,
            "url": url,
            "window_title": title,
        }

        if not verified:
            result["error"] = (
                "New-tab navigation failed or was not verified."
            )

        return result

    def observe(self):
        return None

    def interpret(self, observation):
        return observation

    def decide(self, interpretation, mission):
        return None

    def apply_result(self, mission, interpretation):
        return interpretation

    def cleanup(self, mission):
        pass


class BrowserOpenURLNewTabCapability(BrowserNewTabCapability):
    capability_name = "browser.open_url_new_tab"


class BrowserSearchYouTubeNewTabCapability(BrowserNewTabCapability):
    capability_name = "browser.search_youtube_new_tab"

    def build_plan(self, step, mission):
        query = str(getattr(step, "query", "") or "").strip()

        if not query:
            return None

        url = (
            "https://www.youtube.com/results?search_query="
            + quote_plus(query)
        )

        return self._build_task(
            url,
            f"Search YouTube for {query} in a new tab",
        )
