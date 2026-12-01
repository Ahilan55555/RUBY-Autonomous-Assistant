import webbrowser


def open_url(url):
    """Open a URL using the system's configured web browser."""
    if not isinstance(url, str) or not url.strip():
        return {
            "success": False,
            "error": "A non-empty URL is required.",
        }

    url = url.strip()

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    try:
        opened = webbrowser.open(url)

        if not opened:
            return {
                "success": False,
                "error": "The system browser did not confirm opening the URL.",
            }

        return {
            "success": True,
            "url": url,
            "method": "webbrowser",
            "verified": False,
        }

    except Exception as error:
        return {
            "success": False,
            "error": f"{type(error).__name__}: {error}",
        }