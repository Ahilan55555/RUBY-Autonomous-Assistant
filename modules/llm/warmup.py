import requests
from configs.settings import OLLAMA_NUM_CTX, OLLAMA_WARMUP_MODELS
OLLAMA_URL = "http://localhost:11434/api/generate"

def warmup_models():

    for model in OLLAMA_WARMUP_MODELS:

        requests.post(
            OLLAMA_URL,
            json={
                "model": model,
                "prompt": "hi",
                "keep_alive": "30m",
                "stream": False,
                "options": {
                    "num_ctx": OLLAMA_NUM_CTX,
                },
            }
        )