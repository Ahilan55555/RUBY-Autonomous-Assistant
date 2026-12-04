class ResponseAgent:

    def respond(self, result):

        if not result:
            return "I could not complete the task."

        status = result.get("status")
        verified = result.get("verified")

        # Explicit failures must take precedence over verification state.
        if status == "failed" or result.get("success") is False:
            return result.get("error", "Task failed.")

        # Never describe an unverified result as completed.
        if status == "unverified" or verified is False:
            return (
                "I attempted the task, but I couldn't verify "
                "that the requested outcome was achieved."
            )

        if result.get("success"):

            if "output" in result:
                return result["output"]

            if "query" in result:
                return f"Search completed for {result['query']}"

            return "Task completed successfully."

        return result.get(
            "error",
            "Task failed."
        )