import logging, requests, json
from datetime import datetime, timedelta
logger = logging.getLogger(__name__)

class AIAnalyst:
    def __init__(self, ollama_url="http://ollama:11434", model="qwen2.5:3b"):
        self.url = ollama_url
        self.model = model
        self.endpoint = f"{ollama_url}/api/chat"

    def _call_ollama(self, system_prompt, user_prompt, temperature=0.7, max_tokens=1024):
        payload = {"model": self.model,
            "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
            "stream": False,
            "options": {"temperature": temperature, "top_p": 0.9, "num_predict": max_tokens, "stop": ["</s>", "English:"]}}
        try:
            logger.info(f"🤖 Запрос к Ollama ({self.model})")
            r = requests.post(self.endpoint, json=payload, timeout=1000)
            r.raise_for_status()
            content = r.json().get("message", {}).get("content", "")
            if self._looks_english(content):
                logger.warning("⚠️ Ответ на английском, перезапуск...")
                return self._retry(system_prompt, user_prompt)
            return content
        except requests.exceptions.Timeout: logger.error("⏱ Ollama timeout")
        except requests.exceptions.ConnectionError: logger.error("❌ Нет связи с Ollama")
        except Exception as e: logger.error(f"❌ Ollama: {e}")
        return None

    def _retry(self, sp, up):
        strict = sp + "\n\nВАЖНО: ОТВЕЧАЙ ТОЛЬКО НА РУССКОМ."
        try:
            r = requests.post(self.endpoint, json={"model": self.model,
                "messages": [{"role": "system", "content": strict}, {"role": "user", "content": up}],
                "stream": False, "options": {"temperature": 0.3, "num_predict": 1024}}, timeout=1000)
            return r.json().get("message", {}).get("content", "")
        except Exception: return None

    def _looks_english(self, text):
        if not text or len(text.split()) < 5: return False
        w = text.split()
        return sum(1 for x in w if all(ord(c) < 128 for c in x) and len(x) > 2) / len(w) > 0.3

    def collect_daily_stats(self, conn):
        cur = conn.cursor()
        ago = datetime.now() - timedelta(hours=24)
        cur.execute("""SELECT category, calendar_name, COUNT(*),
            SUM(CASE WHEN status='completed' THEN 1 ELSE 0 END),
            SUM(CASE WHEN status='failed' THEN 1 ELSE 0 END)
            FROM tasks_history WHERE (completed_at>=%s OR created_date>=CURRENT_DATE)
            GROUP BY category, calendar_name ORDER BY COUNT(*) DESC""", (ago,))
        cats = [{'category': r[0], 'calendar': r[1], 'total': r[2], 'completed': r[3], 'failed': r[4],
                 'rate': round(100 * r[3] / r[2], 1) if r[2] > 0 else 0} for r in cur.fetchall()]
        cur.execute("""SELECT title, xp_reward, calendar_name FROM tasks_history
            WHERE status='completed' AND completed_at>=%s ORDER BY xp_reward DESC LIMIT 5""", (ago,))
        top = [{'title': r[0], 'xp': r[1], 'calendar': r[2]} for r in cur.fetchall()]
        cur.execute("SELECT title, calendar_name FROM tasks_history WHERE status='failed' AND completed_at>=%s", (ago,))
        fails = [{'title': r[0], 'calendar': r[1]} for r in cur.fetchall()]
        cur.execute("SELECT COALESCE(SUM(xp_reward),0) FROM tasks_history WHERE status='completed' AND completed_at>=%s", (ago,))
        xp = cur.fetchone()[0]
        cur.execute("SELECT current_streak, best_streak FROM hero_wallet WHERE id=1")
        st = cur.fetchone() or (0, 0)
        cur.close()
        return {'period': ago.strftime('%d.%m %H:%M') + ' — ' + datetime.now().strftime('%d.%m %H:%M'),
                'categories': cats, 'top_completed': top, 'failed_tasks': fails,
                'total_xp': xp, 'current_streak': st[0], 'best_streak': st[1],
                'total_tasks': sum(c['total'] for c in cats),
                'total_completed': sum(c['completed'] for c in cats)}

    def _fmt(self, s):
        lines = [f"Период: {s['period']}",
                 f"Всего: {s['total_tasks']}, Выполнено: {s['total_completed']}, XP: {s['total_xp']}\n"]
        if s['categories']:
            lines.append("По категориям:")
            for c in s['categories'][:5]: lines.append(f"  • {c['calendar']}: {c['completed']}/{c['total']} ({c['rate']}%)")
        if s['top_completed']:
            lines.append("\nТоп выполненных:")
            for t in s['top_completed'][:3]: lines.append(f"  • «{t['title']}» (+{t['xp']} XP)")
        if s['failed_tasks']:
            lines.append(f"\nПровалено ({len(s['failed_tasks'])}):")
            for f in s['failed_tasks'][:5]: lines.append(f"  • «{f['title']}» из {f['calendar']}")
        return "\n".join(lines)

    def morning_brief(self, conn):
        from .ai_prompts import SYSTEM_PROMPT, MORNING_BRIEF_PROMPT
        s = self.collect_daily_stats(conn)
        return self._call_ollama(SYSTEM_PROMPT, MORNING_BRIEF_PROMPT.format(
            stats=self._fmt(s), current_streak=s['current_streak'], best_streak=s['best_streak']), 0.6)

    def evening_recap(self, conn):
        from .ai_prompts import SYSTEM_PROMPT, EVENING_RECAP_PROMPT
        s = self.collect_daily_stats(conn)
        return self._call_ollama(SYSTEM_PROMPT, EVENING_RECAP_PROMPT.format(
            stats=self._fmt(s), current_streak=s['current_streak'], best_streak=s['best_streak']), 0.7)

    def save_insight(self, conn, itype, content, stats):
        cur = conn.cursor()
        cur.execute("INSERT INTO ai_insights (insight_type, content, stats_snapshot) VALUES (%s,%s,%s)",
                    (itype, content, json.dumps(stats, default=str)))
        conn.commit(); cur.close()
