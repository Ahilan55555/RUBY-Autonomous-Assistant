from modules.agents.screen_response_synthesizer import ScreenResponseSynthesizer


class ResponseAgent:

    def __init__(self, screen_summarizer=None):
        self.screen_summarizer = screen_summarizer or ScreenResponseSynthesizer()

    def respond(self, result, user_request=None):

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

        # An environment observation has two separate representations:
        # - observation/output: complete internal evidence for reasoning/actions
        # - spoken_response: concise response intended for the user and Piper
        observation = result.get("observation")
        if isinstance(observation, dict) and observation.get("source") in {"screen", "browser"}:
            spoken = self.screen_summarizer.summarize(
                observation,
                user_request=user_request,
            )
            result["spoken_response"] = spoken
            return spoken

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
