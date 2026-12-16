#!/usr/bin/env python3
import logging, os
from dotenv import load_dotenv
load_dotenv()
logging.basicConfig(level=logging.INFO, format='%(asctime)s|%(levelname)s|%(message)s')

def main():
    from rpg_system.db_manager import DBManager
    from rpg_system.ai_analyst import AIAnalyst
    from rpg_system.notifier import Notifier
    db = DBManager(os.getenv('DB_HOST', 'postgres'), os.getenv('DB_NAME', 'rpg_stats'),
                   os.getenv('DB_USER'), os.getenv('DB_PASS', ''), int(os.getenv('DB_PORT', '5432')))
    with db.get_connection() as conn:
        ai = AIAnalyst(ollama_url=os.getenv('OLLAMA_URL', 'http://ollama:11434'))
        brief = ai.morning_brief(conn)
        if brief:
            Notifier().send("🌅 Утренний брифинг", brief, 3, ['sunrise', 'brain', 'coffee'])
            ai.save_insight(conn, 'morning_brief', brief, ai.collect_daily_stats(conn))
            logging.info("✅ Утренний брифинг отправлен")

if __name__ == "__main__": main()
