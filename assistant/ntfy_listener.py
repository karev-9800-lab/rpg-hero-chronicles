import os, logging, requests, json
logger = logging.getLogger(__name__)

class NtfyListener:
    def __init__(self, url=None, topic=None, on_message=None):
        self.base = (url or os.getenv("NTFY_URL", "http://ntfy:2586")).rstrip("/")
        self.topic = topic or os.getenv("NTFY_TOPIC", "rpg_hero")
        self.on_message = on_message
        self.token = os.getenv("NTFY_TOKEN")

    def listen(self):
        headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        url = f"{self.base}/{self.topic}/sse"
        logger.info(f"📡 SSE-стрим к {url}")
        while True:
            try:
                with requests.get(url, headers=headers, stream=True, timeout=None, verify=False) as r:
                    for line in r.iter_lines():
                        if not line: continue
                        s = line.decode("utf-8", "ignore")
                        if s.startswith("data:"):
                            self._handle(s[5:].strip())
            except Exception as e:
                logger.error(f"SSE error: {e}, reconnect in 5s"); import time; time.sleep(5)

    def _handle(self, raw):
        try: data = json.loads(raw)
        except Exception: return
        if data.get("event") != "message": return
        tags = data.get("tags") or []
        if "bot" in tags: return          # игнорируем собственные сообщения
        msg = (data.get("message") or "").strip()
        if not msg: return
        logger.info(f"📥 Команда: {msg[:80]}")
        if self.on_message:
            try: self.on_message(msg)
            except Exception as e: logger.error(f"worker error: {e}")
