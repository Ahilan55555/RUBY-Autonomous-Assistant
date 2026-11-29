from datetime import datetime, timezone
from typing import Any, Optional


class Observation:
    """
    A snapshot of evidence collected from the environment.

    Existing browser-oriented attributes are preserved for compatibility.
    Metadata describes where the evidence came from and whether collection
    was successful. It does not claim that the evidence proves an action
    succeeded.
    """

    def __init__(
        self,
        source: str = "unknown",
        success: bool = True,
        uncertainties: Optional[list[str]] = None,
        confidence: Optional[float] = None,
    ):
        # Collection metadata
        self.source = source
        self.success = success
        self.timestamp = datetime.now(timezone.utc).isoformat()
        self.uncertainties = list(uncertainties or [])

        if confidence is not None and not 0.0 <= confidence <= 1.0:
            raise ValueError("confidence must be between 0.0 and 1.0")

        self.confidence = confidence

        # Application and window evidence
        self.window_title = None
        self.window_id = None

        # Browser evidence
        # Browser evidence
        self.url = None
        self.page_title = None

        # Identity verification is separate from collection success.
        self.identity_verified = False
        self.identity_verification_reason = (
            "Browser identity has not been independently verified."
        )
        # A verified internal Firefox start page permits only explicit URL
        # navigation; it does not grant permission to click/type on that page.
        self.navigation_context_verified = False
        self.navigation_context_reason = None
        self.selected_tab = None
        self.document_name = None
        self.page_text = []
        self.buttons = []
        self.links = []
        self.headings = []
        self.inputs = []

        # Screen and accessibility evidence
        self.visible_text = []
        self.ocr_text = None
        self.accessibility_tree = None

    def add_uncertainty(self, message: str) -> None:
        """Record a limitation of this observation without duplicating it."""
        if message and message not in self.uncertainties:
            self.uncertainties.append(message)

    def __repr__(self):
        return (
            "Observation("
            f"source={self.source!r}, "
            f"success={self.success}, "
            f"url={self.url!r}, "
            f"title={self.page_title!r}, "
            f"timestamp={self.timestamp!r}"
            ")"
        )