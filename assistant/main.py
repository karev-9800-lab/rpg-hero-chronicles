import os, logging, queue, threading
from dotenv import load_dotenv
load_dotenv()
logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)s | %(name)s | %(message)s')
logger = logging.getLogger("assistant")

from ai_engine import AIEngine
from task_manager import TaskManager
from command_parser import CommandParser
from ntfy_listener import NtfyListener
from rpg_system.notifier import Notifier

def main():
    logger.info("=" * 60)
    logger.info("🤖 ИИ-АССИСТЕНТ (SSE + Worker Thread)")
    logger.info("=" * 60)
    ai = AIEngine()
    tm = TaskManager()
    notifier = Notifier()
    q = queue.Queue()

    def notify(text):
        q.put(text)

    parser = CommandParser(ai, tm, None, notify)

    def worker():
        while True:
            try:
                msg = q.get()
                parser.process(msg)
            except Exception as e:
                logger.error(f"worker error: {e}")

    def on_message(msg):
        q.put(msg)

    threading.Thread(target=worker, daemon=True).start()
    logger.info("🔧 Worker запущен")
    NtfyListener(on_message=on_message).listen()

if __name__ == "__main__":
    main()
