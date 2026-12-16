import os, re, logging, requests
from tenacity import retry, stop_after_attempt, wait_exponential
logger = logging.getLogger(__name__)

class Notifier:
    def __init__(self, ntfy_url=None):
        self.url = ntfy_url or os.getenv('NTFY_URL', 'http://ntfy:2586/rpg_hero')

    @staticmethod
    def _clean(text):
        return re.sub(r'[^\x00-\x7F]+', '', str(text)).strip() or "RPG"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def send(self, title, message, priority=3, tags=None):
        headers = {'Title': self._clean(title), 'Priority': str(priority)}
        headers['Tags'] = ','.join(self._clean(t) for t in (tags or []) + ['bot'])
        r = requests.post(self.url, data=message.encode('utf-8'), headers=headers, timeout=10, verify=False)
        r.raise_for_status()
        logger.info(f"📢 Отправлено: {title[:50]}")
        return True
