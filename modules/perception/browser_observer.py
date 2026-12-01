from modules.perception.manager import PerceptionManager
from modules.perception.observation_builder import ObservationBuilder


class BrowserObserver:

    def __init__(self):
        self.perception = PerceptionManager()
        self.builder = ObservationBuilder()

    def observe(self, expected_window_id=None):
        # Build the observation using the existing accessibility pipeline.
        observation = self.builder.build([])

        # Identify the source even when collection fails.
        observation.source = "browser"

        try:
            if expected_window_id is None:
                detailed = self.perception.observe_page_detailed("firefox")
            else:
                detailed = self.perception.observe_page_detailed(
                    "firefox",
                    expected_window_id=expected_window_id,
                )

            if not isinstance(detailed, dict):
                raise TypeError(
                    "Detailed browser perception must return a dictionary."
                )

            elements = detailed.get("elements") or []
            accessibility_elements = (
                detailed.get("accessibility_elements") or []
            )
            ocr_elements = detailed.get("ocr_elements") or []

            observation = self.builder.build(
                elements,
                accessibility_elements=accessibility_elements,
                ocr_elements=ocr_elements,
            )
            observation.source = "browser"

            # Carry perception limitations into the final observation.
            for uncertainty in detailed.get("uncertainties", []):
                observation.add_uncertainty(uncertainty)

            observation.selected_tab = detailed.get("selected_tab")
            observation.document_name = detailed.get("document_name")

            # Use the document name as a provisional title only.
            # It has not been independently verified as the webpage title.
            if observation.document_name:
                observation.page_title = observation.document_name
                observation.add_uncertainty(
                    "Page title is inferred from the accessible document name; "
                    "it has not been independently verified."
                )

            observation.ocr_attempted = detailed.get("ocr_attempted", False)
            observation.ocr_succeeded = detailed.get("ocr_succeeded", False)

            # Preserve the identity verification result from PerceptionManager.
            # Default to unverified if the result is absent or malformed.
            observation.identity_verified = (
                detailed.get("identity_verified") is True
            )

            observation.identity_verification_reason = (
                detailed.get("identity_verification_reason")
                or "Browser identity has not been independently verified."
            )
            observation.navigation_context_verified = (
                detailed.get("navigation_context_verified") is True
            )
            observation.navigation_context_reason = detailed.get(
                "navigation_context_reason"
            )

            # A failed observation must never report verified identity or
            # navigation context.
            if not detailed.get("success"):
                observation.identity_verified = False
                observation.navigation_context_verified = False
                observation.identity_verification_reason = (
                    "Browser identity is unverified because detailed "
                    "perception did not complete successfully."
                )
                observation.add_uncertainty(
                    "Detailed browser perception did not complete successfully."
                )

            # Use browser context supplied by the detailed perception result.
            # Do not independently select a URL or Firefox window.
            observation.url = detailed.get("browser_url")
            observation.window_title = detailed.get("window_title")
            observation.window_id = detailed.get("window_id")

            if not observation.url:
                observation.add_uncertainty(
                    "Browser URL is unavailable from the selected Firefox frame."
                )

            if not observation.window_title:
                observation.add_uncertainty(
                    "Active Firefox window title is unavailable."
                )


            if not observation.page_title:
                observation.add_uncertainty(
                    "Selected webpage title was not independently verified."
                )

            # Collection is useful if accessibility evidence was obtained,
            # even when URL or window-title evidence is missing.
            has_accessibility_evidence = bool(
                observation.visible_text
                or observation.accessibility_tree
            )

            has_navigation_context = (
                observation.navigation_context_verified is True
            )

            observation.success = (
                has_accessibility_evidence
                or has_navigation_context
            )

            if not has_accessibility_evidence:
                if has_navigation_context:
                    observation.add_uncertainty(
                        "No interactive webpage content was collected. "
                        "Only explicit navigation is permitted."
                    )
                else:
                    observation.add_uncertainty(
                        "No accessibility evidence was collected."
                    )

        except Exception as exc:
            observation.success = False
            observation.add_uncertainty(
                f"Browser observation failed: {type(exc).__name__}."
            )

        print("\n========== BROWSER OBSERVATION DEBUG ==========")
        print("Source:", repr(observation.source))
        print("URL:", repr(observation.url))
        print("Window title:", repr(observation.window_title))
        print("Page title:", repr(observation.page_title))
        print("Visible text count:", len(observation.visible_text))
        print("Visible text sample:", observation.visible_text[:25])
        print("Observation success:", observation.success)
        print("Identity verified:", observation.identity_verified)
        print(
            "Identity verification reason:",
            observation.identity_verification_reason,
        )
        print("Uncertainties:", observation.uncertainties)
        print("================================================\n")

        return observation
