import os, re, logging, json
import psycopg2
logger = logging.getLogger(__name__)

SYNONYMS = {
    'food': ['еда', 'продукты', 'кафе', 'ресторан', 'кофе', 'обед', 'ужин', 'food'],
    'housing': ['жилье', 'жильё', 'аренда', 'коммуналка', 'rent', 'housing'],
    'transport': ['транспорт', 'такси', 'бензин', 'автобус', 'метро', 'grab', 'transport'],
    'comms': ['связь', 'интернет', 'телефон', 'симка', 'internet', 'comms'],
    'fun': ['развлечени', 'кино', 'игры', 'бар', 'клуб', 'fun'],
    'health': ['здоровье', 'аптека', 'врач', 'спортзал', 'health'],
    'shopping': ['одежда', 'покупки', 'техника', 'shopping'],
}

class FinanceManager:
    def __init__(self):
        self.currency = os.getenv('FIN_CURRENCY', 'USD')

    def _db(self):
        return psycopg2.connect(host=os.getenv('DB_HOST', 'postgres'),
            dbname=os.getenv('DB_NAME', 'rpg_stats'), user=os.getenv('DB_USER'),
            password=os.getenv('DB_PASS', ''))

    def _map_category(self, text):
        low = text.lower()
        for cat, keys in SYNONYMS.items():
            for k in keys:
                if k in low: return cat
        return 'other'

    def categories(self):
        conn = self._db(); cur = conn.cursor()
        cur.execute("SELECT category FROM finance_budgets ORDER BY category")
        cats = [r[0] for r in cur.fetchall()]; cur.close(); conn.close()
        return cats

    def add_transaction(self, tx_type, amount, raw_text, category=None):
        cat = category or (self._map_category(raw_text) if tx_type == 'expense' else 'income')
        conn = self._db(); cur = conn.cursor()
        cur.execute("""INSERT INTO finance_transactions (tx_type, category, amount, currency, note, source)
                       VALUES (%s,%s,%s,%s,%s,'ntfy') RETURNING id""",
                    (tx_type, cat, amount, self.currency, raw_text.strip()))
        tid = cur.fetchone()[0]; conn.commit(); cur.close(); conn.close()
        return tid, cat

    def set_balance(self, amount):
        conn = self._db(); cur = conn.cursor()
        cur.execute("""INSERT INTO finance_settings(key, value) VALUES ('savings', %s)
                       ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, updated_at = NOW()""", (amount,))
        conn.commit(); cur.close(); conn.close()

    def get_balance(self):
        conn = self._db(); cur = conn.cursor()
        cur.execute("SELECT value FROM finance_settings WHERE key='savings'")
        r = cur.fetchone(); cur.close(); conn.close()
        return float(r[0]) if r else 0.0

    def monthly_report(self):
        conn = self._db(); cur = conn.cursor()
        cur.execute("""SELECT b.category, b.monthly_limit, COALESCE(SUM(t.amount),0)
                       FROM finance_budgets b
                       LEFT JOIN finance_transactions t
                         ON t.category=b.category AND t.tx_type='expense'
                        AND date_trunc('month', t.tx_date)=date_trunc('month', CURRENT_DATE)
                       GROUP BY b.category, b.monthly_limit ORDER BY 3 DESC""")
        rows = cur.fetchall()
        cur.execute("""SELECT COALESCE(SUM(amount) FILTER (WHERE tx_type='income'),0),
                              COALESCE(SUM(amount) FILTER (WHERE tx_type='expense'),0)
                       FROM finance_transactions
                       WHERE date_trunc('month', tx_date)=date_trunc('month', CURRENT_DATE)""")
        inc, exp = cur.fetchone(); cur.close(); conn.close()
        return rows, float(inc), float(exp)

    def analytics(self, days=90):
        conn = self._db(); cur = conn.cursor()
        cur.execute("""SELECT COALESCE(SUM(amount) FILTER (WHERE tx_type='income'),0),
                              COALESCE(SUM(amount) FILTER (WHERE tx_type='expense'),0)
                       FROM finance_transactions WHERE tx_date >= CURRENT_DATE - %s""", (days,))
        inc, exp = cur.fetchone()
        months = max(days / 30.0, 0.5)
        avg_inc, avg_exp = float(inc) / months, float(exp) / months
        cur.execute("""SELECT category, COALESCE(SUM(amount),0) FROM finance_transactions
                       WHERE tx_type='expense' AND tx_date >= CURRENT_DATE - %s
                       GROUP BY category ORDER BY 2 DESC LIMIT 5""", (days,))
        top = [{'category': r[0], 'spent': float(r[1])} for r in cur.fetchall()]
        cur.close(); conn.close()
        savings = self.get_balance()
        net = avg_inc - avg_exp
        runway = None if net >= 0 else (round(savings / (-net), 1) if savings > 0 else 0.0)
        return {'period_days': days, 'avg_monthly_income': round(avg_inc, 1), 'avg_monthly_expense': round(avg_exp, 1),
                'monthly_net': round(net, 1), 'daily_burn': round(max(-net, 0) / 30, 1), 'savings': savings,
                'runway_months': runway, 'top_expense_categories': top}

    def ai_classify(self, ai, message):
        from rpg_system.ai_prompts import FIN_CLASSIFY_PROMPT
        cats = self.categories()
        resp = ai.chat("Финансовый классификатор. Верни ТОЛЬКО JSON.",
                       FIN_CLASSIFY_PROMPT.format(categories=', '.join(cats), message=message),
                       temperature=0.1, max_tokens=150, model=ai.fast_model)
        clean = re.sub(r'^```json\s*|\s*```$', '', (resp or '').strip(), flags=re.MULTILINE)
        data = json.loads(clean)
        if data.get('category') not in cats + ['income']:
            data['category'] = 'other'
        return data
