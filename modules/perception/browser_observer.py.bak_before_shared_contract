from modules.perception.manager import PerceptionManager
from modules.perception.observation_builder import ObservationBuilder
from modules.automation.accessibility import (
    find_application,
    get_browser_url,
)
from modules.automation.window_controller import list_windows


class BrowserObserver:

    def __init__(self):
        self.perception = PerceptionManager()
        self.builder = ObservationBuilder()

    def observe(self):
        elements = self.perception.observe_page("firefox")

        observation = self.builder.build(elements)

        application = find_application("firefox")

        if application is not None:
            observation.url = get_browser_url(application)

        windows_result = list_windows()

        if windows_result.get("success"):
            for title in windows_result.get("windows", []):
                if "mozilla firefox" in title.lower():
                    observation.window_title = title
                    break

        if observation.window_title:
            observation.page_title = observation.window_title

        print("\n========== BROWSER OBSERVATION DEBUG ==========")
        print("URL:", repr(observation.url))
        print("Window title:", repr(observation.window_title))
        print("Page title:", repr(observation.page_title))
        print("Visible text count:", len(observation.visible_text))
        print("Visible text sample:", observation.visible_text[:25])
        print("Observation success:", observation.success)
        print("================================================\n")

        return observation