import os, logging, requests
logger = logging.getLogger(__name__)

class AIEngine:
    def __init__(self, ollama_url=None, fast_model=None, model=None):
        self.url = (ollama_url or os.getenv("OLLAMA_URL", "http://ollama:11434")).rstrip("/")
        self.endpoint = f"{self.url}/api/chat"
        self.fast_model = fast_model or os.getenv("OLLAMA_FAST_MODEL", "qwen2.5:3b")
        self.model = model or os.getenv("OLLAMA_MODEL", "qwen2.5:7b")

    def chat(self, system, user, temperature=0.7, max_tokens=1024, model=None):
        payload = {"model": model or self.fast_model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "stream": False, "options": {"temperature": temperature, "num_predict": max_tokens}}
        try:
            r = requests.post(self.endpoint, json=payload, timeout=600)
            r.raise_for_status()
            return r.json().get("message", {}).get("content", "")
        except Exception as e:
            logger.error(f"Ollama error: {e}")
            return None
