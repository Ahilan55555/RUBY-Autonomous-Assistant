# Browser URLs
YOUTUBE_URL = "https://youtube.com"

GITHUB_URL = "https://github.com"


# Log file
LOG_FILE = "logs/assistant.log"


# Applications
FIREFOX_COMMAND = "firefox"

SUBLIME_COMMAND = "subl"

OLLAMA_NUM_CTX = 12000

# Local Ollama model selection
OLLAMA_MODEL = "qwen3.5:9b-q4_K_M"
OLLAMA_CLASSIFIER_MODEL = "llama3.2:3b"
OLLAMA_PLANNER_THINK = True
OLLAMA_CHAT_THINK = False
OLLAMA_WARMUP_MODELS = (OLLAMA_MODEL, OLLAMA_CLASSIFIER_MODEL)
