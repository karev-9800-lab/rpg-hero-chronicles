import os, time, logging, datetime
from dotenv import load_dotenv
from zoneinfo import ZoneInfo
load_dotenv()
logging.basicConfig(level=logging.INFO, format='%(asctime)s|%(levelname)s|%(message)s')
log = logging.getLogger("scheduler")
TZ = ZoneInfo(os.getenv("RPG_TZ", "Asia/Manila"))

JOBS = [  # (hour, minute, weekday_or_None, module)
    (8, 0, None, "scripts.analyze_morning"),
    (21, 30, None, "scripts.analyze_evening"),
    (18, 0, 6, "scripts.generate_weekly_tasks"),
]

def run(module):
    import importlib
    mod = importlib.import_module(module)
    mod.main()

def main():
    log.info("🕐 Scheduler запущен")
    fired = {}
    while True:
        now = datetime.datetime.now(TZ)
        key = now.strftime("%Y-%m-%d")
        for h, m, wd, module in JOBS:
            if wd is not None and now.weekday() != wd: continue
            if (now.hour, now.minute) == (h, m) and fired.get(module) != key:
                fired[module] = key
                try: run(module)
                except Exception as e: log.error(f"❌ {module}: {e}")
        time.sleep(30)

if __name__ == "__main__":
    main()
