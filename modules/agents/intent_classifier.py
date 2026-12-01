from modules.llm.classifier_client import classify


class IntentClassifier:
    """Compatibility wrapper around Ruby's single request classifier."""

    def classify(self, text):
        return classify(text)
