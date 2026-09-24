class PendingClarification:

    def __init__(
        self,
        original_command,
        question,
        resolution="",
        context=None,
        clarification_type="confirmation"
    ):

        self.original_command = original_command
        self.question = question
        self.resolution = resolution
        self.context = context or {}
        self.clarification_type = clarification_type


class ConversationManager:

    def __init__(self):
        self.pending = None

    def has_pending(self):
        return self.pending is not None

    def set_clarification(
        self,
        original_command,
        question,
        resolution="",
        context=None,
        clarification_type="confirmation"
    ):

        self.pending = PendingClarification(
            original_command=original_command,
            question=question,
            resolution=resolution,
            context=context,
            clarification_type=clarification_type
        )

    def clear(self):
        self.pending = None

    def get_pending(self):
        return self.pending

    def resolve(self, answer):

        if self.pending is None:
            return None

        pending = self.pending

        answer = (
            answer
            .strip()
            .lower()
        )

        # --------------------------------
        # CONFIRMATION
        # --------------------------------

        if pending.clarification_type == "confirmation":

            if answer in {
                "yes",
                "y",
                "yeah",
                "yep",
                "correct",
                "sure",
                "do it"
            }:

                command = (
                    pending.resolution
                    or pending.original_command
                )

                self.clear()

                return {
                    "type": "continue",
                    "command": command,
                    "context": pending.context
                }

            if answer in {
                "no",
                "n",
                "nope",
                "cancel",
                "stop"
            }:

                self.clear()

                return {
                    "type": "cancel"
                }

            # The answer does not answer
            # a yes/no confirmation.

            return {
                "type": "invalid_answer",
                "answer": answer,
                "question": pending.question
            }

        # --------------------------------
        # GENERAL ANSWER
        # --------------------------------

        if pending.clarification_type == "answer":

            context = dict(
                pending.context
            )

            context["follow_up_answer"] = answer

            return {
                "type": "answer",
                "answer": answer,
                "command": pending.original_command,
                "context": context
            }

        # --------------------------------
        # CHOICE
        # --------------------------------

        if pending.clarification_type == "choice":

            context = dict(
                pending.context
            )

            context["follow_up_answer"] = answer

            return {
                "type": "answer",
                "answer": answer,
                "command": pending.original_command,
                "context": context
            }

        return {
            "type": "answer",
            "answer": answer,
            "command": (
                pending.resolution
                or pending.original_command
            ),
            "context": pending.context
        }