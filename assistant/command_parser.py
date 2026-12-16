import logging, json, re
from datetime import datetime, timedelta
from rpg_system.ai_prompts import GOAL_DECOMPOSE_PROMPT, ANALYZE_PROMPT, FIN_ADVICE_PROMPT
from finance_manager import FinanceManager
from career_manager import CareerManager, KEYWORD_MAP, DUE_SHIFT_HOURS
logger = logging.getLogger(__name__)

FIN_KEYWORDS = ["💸", "💰", "трата", "расход", "потратил", "доход", "получил", "зарплата",
                "перевод", "приход", "бюджет", "финанс", "баланс", "сбережени",
                "аналитика", "ранвей", "на сколько хватит"]
CAREER_KEYWORDS = ["отклик", "ответ", "собес", "оффер", "воронка", "минимум",
                   "настроение", "сделано", "dday", "д-день"]

class CommandParser:
    def __init__(self, ai_engine, task_manager, goal_decomposer, notify):
        self.ai = ai_engine; self.tm = task_manager; self.gd = goal_decomposer
        self.send = notify
        self.fm = FinanceManager(); self.cm = CareerManager()

    def process(self, m): return self._route(m)
    def parse(self, m): return self._route(m)
    def parse_and_execute(self, m): return self._route(m)
    def handle(self, m): return self._route(m)

    def _route(self, message):
        logger.info(f"🔥 _route: {message[:60]}")
        low = message.lower()
        if re.search(r'(создай|сгенерируй|добавь).{0,40}задач', low) and \
           re.search(r'(ежедневн|каждый день|на\s*\d+\s*(дн|дня|дней|недел|недели|недель|мес|месяц))', low):
            return self._handle_recurring(message)
        if any(k in low for k in CAREER_KEYWORDS): return self._handle_career(message)
        if any(k in low for k in FIN_KEYWORDS): return self._handle_finance(message)
        if any(k in low for k in ["создай задач", "подготовь план", "разбей цель", "план подготовки", "составь список", "создай план"]):
            return self._handle_goal_decomposition(message)
        if any(k in low for k in ["проанализируй", "статистика", "итоги", "как дела"]):
            return self._handle_analysis(message)
        return self._handle_chat(message)

    def _handle_recurring(self, message):
        low = message.lower()
        m = re.search(r'(\d+)\s*(дней|дня|дн|недель|недели|недел|месяцев|месяца|месяц|мес)', low)
        if not m: return "📅 Укажи период: «на 14 дней» или «на 2 недели»."
        n, unit = int(m.group(1)), m.group(2)
        days = n * 7 if unit.startswith('недел') else (n * 30 if unit.startswith('мес') else n)
        days = max(1, min(days, 60))
        tq = re.search(r'["«]([^"»]+)["»]', message)
        title = tq.group(1).strip() if tq else 'ежедневная задача'
        created = 0
        for i in range(days):
            if self.tm.create_task(title=f"📅 {title}", description=f"День {i+1} из {days}.",
                due_date=datetime.now() + timedelta(days=i, hours=DUE_SHIFT_HOURS),
                priority=1, calendar_name="задачи"): created += 1
        res = f"✅ Создано {created} задач на {days} дн.\n📌 «{title}» (сдвиг +{DUE_SHIFT_HOURS} ч)"
        if self.send: self.send(res)
        return res

    def _handle_career(self, message):
        low = message.strip().lower()
        m = re.match(r'^\+?\s*отклик\s+(.+)$', low)
        if m:
            self.cm.log_funnel(m.group(1), 'application')
            n = self.cm.funnel_report().get('application', (0, 0))[1]
            return f"📤 Отклик: {m.group(1)}\nВоронка за 30 дней: {n} откликов."
        m = re.match(r'^ответ\s+(.+)$', low)
        if m: self.cm.log_funnel(m.group(1), 'response'); return f"📬 Ответ: {m.group(1)}! Готовься к собесу."
        m = re.match(r'^собес\s+(.+)$', low)
        if m: self.cm.log_funnel(m.group(1), 'interview'); return f"🎯 Собес: {m.group(1)}! Запиши выводы."
        m = re.match(r'^оффер\s*(.*)$', low)
        if m: self.cm.log_funnel(m.group(1) or 'offer', 'offer'); return "🎉 ОФФЕР! Главная цель достигнута."
        if 'воронка' in low:
            r = self.cm.funnel_report()
            a, resp, intv, off = (r.get(k, (0, 0)) for k in ('application', 'response', 'interview', 'offer'))
            conv = f"{resp[1]/a[1]*100:.0f}%" if a[1] else "—"
            return (f"📊 ВОРОНКА (7д / 30д):\n📤 Отклики: {a[0]} / {a[1]}\n📬 Ответы: {resp[0]} / {resp[1]}\n"
                    f"🎯 Собесы: {intv[0]} / {intv[1]}\n🏆 Офферы: {off[0]} / {off[1]}\nКонверсия: {conv}")
        if 'минимум' in low:
            created = self.cm.create_minimum_today()
            return "🎯 Минимум создан:\n" + "\n".join(f"   • {c}" for c in created) if created else "🎯 Минимум уже создан."
        if 'dday' in low or 'д-день' in low:
            d = self.cm.dday()
            return (f"⏳ D-DAY: {d['dday'].isoformat()} (через {d['days_money']} дн.)\n"
                    f"💰 Сбережения: {d['savings']:.0f}, burn {d['burn']:.0f}/мес\n"
                    f"🏠 Жильё ещё {d['housing_days']} дн (до {d['housing_until'].isoformat()})")
        parts = []
        m = re.search(r'настроение\s*[:=]?\s*(\d{1,2})', low)
        if m: self.cm.set_mood(int(m.group(1))); parts.append(f"😌 Настроение {m.group(1)}/10 записано")
        m = re.search(r'сделано\s*[:=]?\s*(.+)$', low)
        if m:
            keys = [k for k, words in KEYWORD_MAP.items() if any(w in m.group(1) for w in words)]
            done = self.cm.complete_minimum(keys)
            parts.append(f"✅ Закрыто минимумов: {len(done)}/3")
        if parts:
            parts.append(f"🔥 Стрик минимума: {self.cm.minimum_streak()} дн.")
            return "\n".join(parts)
        return "🤔 Не распознал команду. Примеры: «отклик CompanyX», «воронка», «минимум», «настроение 7, сделано: отклик, английский»"

    def _handle_finance(self, message):
        msg = message.strip(); low = msg.lower()
        m = re.match(r'^(?:баланс|сбережения|сбережени)\D*([0-9]+(?:[.,][0-9]{1,2})?)', low)
        if m:
            val = float(m.group(1).replace(',', '.')); self.fm.set_balance(val); d = self.cm.dday()
            return f"💾 Баланс: {val:.0f}\n⏳ D-DAY: {d['dday'].isoformat()} (через {d['days_money']} дн)"
        if any(k in low for k in ['аналитика', 'ранвей', 'на сколько хватит', 'финансовый анализ', 'финансовая стабильность']):
            return self._handle_fin_analysis()
        verbs = r'(💸|💰|трата|расход|потратил|доход|получил|зарплата|перевод|приход)'
        num = re.search(r'([0-9]+(?:[.,][0-9]{1,2})?)', msg)
        if re.search(verbs, low) and num:
            amount = float(num.group(1).replace(',', '.'))
            is_income = bool(re.search(r'(доход|получил|зарплата|перевод|приход|💰)', low))
            text = msg.replace(num.group(1), '', 1)
            if is_income:
                self.fm.add_transaction('income', amount, text, category='income'); return f"💰 Доход: {amount:.0f}"
            cat = self.fm._map_category(text); via = ""
            if cat == 'other':
                try: cat = self.fm.ai_classify(self.ai, message).get('category', 'other'); via = " (ИИ)"
                except Exception as e: logger.error(f"AI classify failed: {e}")
            self.fm.add_transaction('expense', amount, text, category=cat)
            return f"💸 Расход: {amount:.0f} → «{cat}»{via}"
        rows, inc, exp = self.fm.monthly_report()
        lines = [f"📊 Финансы за {datetime.now().strftime('%B %Y')}:",
                 f"Доход: {inc:.0f} | Расход: {exp:.0f} | Баланс: {inc-exp:.0f}", ""]
        for cat, limit, spent in rows:
            pct = round(spent / limit * 100) if limit else 0
            lines.append(f"{cat}: {spent:.0f}/{limit:.0f} ({pct}%) {'█'*min(pct//10,10)}{'░'*(10-min(pct//10,10))}")
        return "\n".join(lines)

    def _handle_fin_analysis(self):
        a = self.fm.analytics(90)
        runway = "профицит, накопления растут" if a['runway_months'] is None else f"хватит на ~{a['runway_months']} мес"
        top3 = ", ".join(f"{t['category']} {t['spent']:.0f}" for t in a['top_expense_categories'][:3]) or "нет данных"
        base = (f"💧 РАНВЕЙ: {a['savings']:.0f}; доход {a['avg_monthly_income']:.0f}/мес, "
                f"расход {a['avg_monthly_expense']:.0f}/мес → {runway}\n📊 Топ расходов 90д: {top3}")
        try:
            from rpg_system.ai_prompts import FIN_ADVICE_PROMPT
            advice = self.ai.chat("Финансовый аналитик. СТРОГО на русском, только по цифрам.",
                                  FIN_ADVICE_PROMPT.format(metrics=json.dumps(a, ensure_ascii=False)),
                                  temperature=0.5, max_tokens=400, model=self.ai.fast_model) or ""
        except Exception as e: advice = f"(ИИ-совет недоступен: {e})"
        res = base + "\n\n🤖 СОВЕТЫ ИИ:\n" + advice
        if self.send: self.send(res)
        return res

    def _handle_goal_decomposition(self, query):
        try:
            if self.send: self.send("⏳ Анализирую цель и создаю иерархию задач...")
            response = self.ai.chat("Планировщик. Верни СТРОГО JSON объект с полями tasks и overall_advice.",
                GOAL_DECOMPOSE_PROMPT.format(title=query, description="(опирайся ТОЛЬКО на цель пользователя)"),
                temperature=0.3, max_tokens=1500, model=self.ai.fast_model)
            if not response: raise ValueError("пустой ответ")
            data = json.loads(re.sub(r'^```json\s*|\s*```$', '', response.strip(), flags=re.MULTILINE))
            tasks_data = data if isinstance(data, list) else data.get("tasks", [])
            overall = "Удачи!" if isinstance(data, list) else data.get("overall_advice", "Удачи!")
            if not isinstance(tasks_data, list): raise ValueError("не массив")
            max_days = max((int(t.get("due_days", 3)) for t in tasks_data), default=7)
            main_uid = self.tm.create_task(title=f"🎯 ЦЕЛЬ: {query}", description=f"💡 {overall}",
                due_date=datetime.now() + timedelta(days=max_days, hours=DUE_SHIFT_HOURS), priority=1, calendar_name="задачи")
            if not main_uid: raise ValueError("нет главной задачи")
            created = 0
            for t in tasks_data:
                if self.tm.create_task(title=f"→ {t.get('title','')}", description=f"💡 {t.get('description','')}",
                    due_date=datetime.now() + timedelta(days=int(t.get("due_days", 3)), hours=DUE_SHIFT_HOURS),
                    priority=int(t.get("priority", 5)), calendar_name="задачи", parent_uid=main_uid): created += 1
            sub = "\n".join(f"   → {t['title']} (через {t['due_days']} дн.)" for t in tasks_data)
            res = f"✅ Цель + {created} подзадач.\n\n🎯 {query} (до {max_days} дн.)\n📋 {sub}\n\n💡 {overall}"
            if self.send: self.send(res)
            return res
        except Exception as e:
            logger.error(f"Goal error: {e}", exc_info=True)
            if self.send: self.send(f"❌ Ошибка: {str(e)[:100]}")
            return "❌ Ошибка."

    def _handle_analysis(self, query):
        try:
            if self.send: self.send("⏳ Анализирую статистику...")
            stats = self.tm.get_stats_summary()
            res = self.ai.chat("Аналитик. Кратко, по цифрам.",
                ANALYZE_PROMPT.format(stats_data=json.dumps(stats, ensure_ascii=False), query=query),
                temperature=0.6, max_tokens=384, model=self.ai.fast_model) or "🤔 Нет данных."
            if self.send: self.send(res)
            return res
        except Exception as e: return f"❌ Ошибка анализа: {str(e)}"

    def _handle_chat(self, query):
        try:
            res = self.ai.chat("Помощник RPG. Кратко.", f"Пользователь: {query}",
                temperature=0.7, max_tokens=256, model=self.ai.fast_model) or "..."
            if self.send: self.send(res)
            return res
        except Exception: return "❌ Ошибка чата."
