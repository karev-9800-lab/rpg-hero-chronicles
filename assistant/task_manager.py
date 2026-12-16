import os, uuid, logging, vobject, caldav
from datetime import datetime
logger = logging.getLogger(__name__)

class TaskManager:
    def __init__(self):
        self.url = os.getenv("NEXTCLOUD_URL") or os.getenv("NEXTCLOUD_URL_ASSIST")
        self.user = os.getenv("NEXTCLOUD_USER")
        self.password = os.getenv("NEXTCLOUD_PASS")
        logger.info(f"🔗 TaskManager подключается к: {self.url}")

    def _client(self):
        return caldav.DAVClient(url=self.url, username=self.user,
                                password=self.password, ssl_verify_cert=False)

    def _get_calendar(self, name="задачи"):
        for cal in self._client().principal().calendars():
            if cal.get_display_name().lower() == name.lower():
                return cal
        return None

    def create_task(self, title, description, due_date, priority=5, calendar_name="задачи", parent_uid=None):
        cal = self._get_calendar(calendar_name)
        if not cal: return None
        uid = str(uuid.uuid4())
        c = vobject.iCalendar(); c.add("prodid").value = "-//RPG//EN"; c.add("version").value = "2.0"
        vt = c.add("vtodo")
        vt.add("uid").value = uid
        vt.add("summary").value = title
        vt.add("description").value = description or ""
        vt.add("status").value = "NEEDS-ACTION"
        vt.add("due").value = due_date
        vt.add("priority").value = str(priority)
        if parent_uid: vt.add("related-to").value = parent_uid
        cal.save_event(c.serialize())
        return uid

    def find_todo(self, keyword):
        cal = self._get_calendar("задачи")
        if not cal: return None
        for todo in cal.todos(include_completed=False):
            try:
                vt = vobject.readOne(todo.data).vtodo
                if keyword.lower() in (str(vt.summary.value) if hasattr(vt, "summary") else "").lower():
                    return todo
            except Exception: continue
        return None

    def get_stats_summary(self):
        import psycopg2
        conn = psycopg2.connect(host=os.getenv("DB_HOST", "postgres"), dbname=os.getenv("DB_NAME", "rpg_stats"),
                                user=os.getenv("DB_USER"), password=os.getenv("DB_PASS", ""))
        cur = conn.cursor()
        cur.execute("""SELECT calendar_name, COUNT(*),
            SUM(CASE WHEN status='completed' THEN 1 ELSE 0 END),
            SUM(CASE WHEN status='failed' THEN 1 ELSE 0 END)
            FROM tasks_history WHERE completed_at>=CURRENT_DATE-30 OR created_date>=CURRENT_DATE-30
            GROUP BY calendar_name""")
        cats = [{"calendar": r[0], "total": r[1], "completed": r[2], "failed": r[3]} for r in cur.fetchall()]
        cur.execute("SELECT total_xp, current_streak FROM hero_wallet WHERE id=1")
        xp, streak = cur.fetchone() or (0, 0)
        cur.close(); conn.close()
        return {"categories": cats, "total_xp": xp, "current_streak": streak}
