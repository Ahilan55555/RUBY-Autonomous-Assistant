"""Resolve browser location representations against the selected document."""
from __future__ import annotations

import unicodedata
from urllib.parse import parse_qs, urlsplit

_INTERNAL_FIREFOX_URLS = {"about:blank", "about:newtab", "about:home"}
_GOOGLE_BASE_DOMAINS = {"google.com", "google.co.in"}


class BrowserLocationResolver:
    """Classify and verify the representation shown in Firefox's address bar."""

    @staticmethod
    def _normalize_text(value: str) -> str:
        normalized = unicodedata.normalize("NFC", value)
        return " ".join(normalized.split()).casefold()

    @staticmethod
    def _normalize_http_url(value: str):
        if not isinstance(value, str):
            return None
        candidate = value.strip()
        if not candidate or any(char.isspace() for char in candidate):
            return None
        if candidate.startswith(("http://", "https://")):
            url = candidate
        else:
            if "." not in candidate.split("/", 1)[0]:
                return None
            url = "https://" + candidate
        try:
            parsed = urlsplit(url)
            scheme = parsed.scheme.lower()
            if scheme not in {"http", "https"}:
                return None
            if not parsed.hostname or parsed.username or parsed.password:
                return None
            port = parsed.port
            hostname = parsed.hostname.casefold()
        except (TypeError, ValueError):
            return None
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
        return (scheme, netloc, path, parsed.query, parsed.fragment)

    @classmethod
    def _google_search_query(cls, document_url):
        if not isinstance(document_url, str):
            return None
        try:
            parsed = urlsplit(document_url)
            hostname = (parsed.hostname or "").casefold()
            port = parsed.port
        except ValueError:
            return None
        if parsed.scheme.lower() != "https" or port not in (None, 443):
            return None
        if parsed.path.rstrip("/") != "/search":
            return None
        approved_host = any(
            hostname == domain or hostname.endswith("." + domain)
            for domain in _GOOGLE_BASE_DOMAINS
        )
        if not approved_host:
            return None
        values = parse_qs(parsed.query, keep_blank_values=True).get("q")
        if not isinstance(values, list) or len(values) != 1:
            return None
        query = values[0]
        return query if isinstance(query, str) and query.strip() else None

    @classmethod
    def is_google_search_results_url(cls, document_url) -> bool:
        return cls._google_search_query(document_url) is not None

    @classmethod
    def resolve(cls, address_value, document_url, *, selected_document_verified: bool) -> dict:
        failure = {
            "identity_verified": False,
            "navigation_context_verified": False,
            "representation": "unknown",
            "reason": "The address-bar representation could not be verified.",
            "navigation_context_reason": None,
            "identity_verification_reason": (
                "The address-bar representation or selected document is unverified."
            ),
        }
        if selected_document_verified is not True:
            failure["identity_verification_reason"] = (
                "The selected browser document has not been independently identified."
            )
            return failure
        if not isinstance(document_url, str) or not document_url.strip():
            failure["identity_verification_reason"] = "The selected document URL is missing."
            return failure
        if not isinstance(address_value, str):
            failure["identity_verification_reason"] = "The address-bar value is unavailable."
            return failure
        if any(ord(char) < 32 for char in address_value):
            failure["identity_verification_reason"] = (
                "The address-bar value contains control characters."
            )
            return failure
        value = address_value.strip()
        if not value or len(value) > 4096:
            failure["identity_verification_reason"] = (
                "The address-bar value is empty or too long."
            )
            return failure

        if value.casefold() in _INTERNAL_FIREFOX_URLS:
            if value.casefold() == document_url.strip().casefold():
                return {
                    "identity_verified": False,
                    "navigation_context_verified": True,
                    "representation": "internal_page",
                    "reason": "The selected Firefox internal page matches the address-bar value.",
                    "navigation_context_reason": (
                        "Only an explicitly requested navigation is permitted "
                        "from this verified internal Firefox page."
                    ),
                    "identity_verification_reason": (
                        "The selected document is an internal Firefox page, not an external website."
                    ),
                }
            failure["identity_verification_reason"] = (
                "The internal Firefox address-bar value does not match the selected document."
            )
            return failure

        google_query = cls._google_search_query(document_url)
        # Check an exact Google q match before URL parsing. Some genuine search
        # terms (for example, "math.com") look like hostnames when displayed.
        if (
            google_query is not None
            and cls._normalize_text(value) == cls._normalize_text(google_query)
        ):
            return {
                "identity_verified": True,
                "navigation_context_verified": False,
                "representation": "search_term",
                "reason": (
                    "The address bar displays a search term that matches the single q "
                    "parameter of the selected Google search-results document."
                ),
                "navigation_context_reason": None,
                "identity_verification_reason": (
                    "The selected Google search-results document is verified by its "
                    "selected-tab association, approved search route, and matching search term."
                ),
            }

        normalized_address = cls._normalize_http_url(value)
        normalized_document = cls._normalize_http_url(document_url)
        if normalized_address is not None:
            if normalized_document is not None and normalized_address == normalized_document:
                return {
                    "identity_verified": True,
                    "navigation_context_verified": False,
                    "representation": "url",
                    "reason": "The normalized address-bar URL matches the selected document URL.",
                    "navigation_context_reason": None,
                    "identity_verification_reason": (
                        "The selected tab/document and address-bar URL agree. "
                        "This verifies URL agreement within the accessibility tree, not page authenticity."
                    ),
                }
            failure["representation"] = "url"
            failure["identity_verification_reason"] = (
                "The address-bar URL does not match the selected document URL."
            )
            return failure

        if google_query is not None:
            failure["representation"] = "search_term"
            failure["identity_verification_reason"] = (
                "The displayed search term does not match the selected Google "
                "search-results document's q parameter."
            )
            return failure

        failure["identity_verification_reason"] = (
            "The address-bar value is neither a matching URL, an allowlisted internal "
            "Firefox page, nor a verified Google search term."
        )
        return failure
