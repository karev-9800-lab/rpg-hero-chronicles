# 🎮 RPG Hero Chronicles

> A self-hosted gamified productivity system that turns daily disciplines, finances, and career goals into an RPG campaign — powered by a private AI assistant, CalDAV sync to Nextcloud, and Grafana observability.

![RPG Hero Chronicles — Main Dashboard](docs/screenshots/rpg-hero-chronicles.png)
<!-- СКРИН 1: десктоп, полный дашборд RPG Hero Chronicles (общая статистика + качества + дисциплины + тренд XP) -->
*Fig. 1 — Main dashboard: total XP, hero level, completion stats, streaks, and per-discipline progress.*

---

## What is this?

**RPG Hero Chronicles** is a personal operating system for self-discipline and career execution. Every task you complete in [Nextcloud Tasks](https://github.com/nextcloud/tasks) becomes XP. Every missed deadline becomes a penalty. Streaks, levels, attributes, and "boss gates" turn a boring to-do list into a game you actually want to win.

The system was built to run a real 8-week career sprint (job search + finances + daily habits) end-to-end, and it's designed to be reusable for any long-term personal campaign.

**Core principles:**

- 🏠 **Self-hosted, no SaaS** — Postgres, Grafana, ntfy, Ollama all run in Docker Compose on a single host.
- 🤖 **AI as the interface** — talk to your system in natural language via push notifications; an LLM parses commands, decomposes goals, classifies expenses, and writes daily briefings.
- 📊 **Data-driven honesty** — briefings are generated from real DB metrics with anti-hallucination prompts; dashboards reflect actual progress, not vibes.
- 🔄 **Closed loop** — notification → command → task in calendar → sync → XP → dashboard → next briefing.

---

## Screenshots

### Desktop — RPG Hero Chronicles

![Dashboard overview: XP, level, streaks, completion rate](docs/screenshots/hero-overview.png)
<!-- СКРИН 2: десктоп, верхняя часть "ОБЩАЯ СТАТИСТИКА" -->
*Fig. 2 — Global stats: 37,839 XP, Level 38, 2,333 completed tasks, 237-day streak, 11.5% completion rate.*

![Attribute progression and level gauges](docs/screenshots/attributes.png)
<!-- СКРИН 3: десктоп, "Прогресс качеств" + "До следующего уровня" -->
*Fig. 3 — Character attributes (strength, endurance, flexibility, speed, agility) with progress toward the next level.*

### Desktop — Running Analytics

![Running analytics: distance, pace, records](docs/screenshots/running-analytics.png)
<!-- СКРИН 4: десктоп, дашборд Running Analytics -->
*Fig. 4 — Auto-generated running analytics: 272.5 km total, 53 workouts, avg pace 7:36/km, longest run 10.79 km.*

### Mobile

<img src="docs/screenshots/mobile-hero.jpg" alt="Mobile view: streaks and completion rate" width="300">
<!-- СКРИН 5: мобильный, стрики + completion rate + качества -->
*Fig. 5 — Mobile-optimized dashboards for on-the-go progress checks.*

<img src="docs/screenshots/mobile-disciplines.jpg" alt="Mobile view: discipline progress and XP trend" width="300">

<!-- СКРИН 6: мобильный, панель дисциплин + тренд XP -->
*Fig. 6 — Per-discipline progress bars and daily XP trend.*

---

## Architecture

```text
┌───────────────────────────── Docker Compose ─────────────────────────────┐
│                                                                          │
│  ┌────────────┐  ┌──────────────┐  ┌──────────────┐                      │
│  │  postgres  │◄─┤  rpg-worker  │  │     ntfy     │  :2586               │
│  │   :5432    │  │ sync + AI    │  │  push broker │                      │
│  │            │  │ briefings    │  │              │                      │
│  └─────▲──────┘  └──────▲───────┘  └──────▲───────┘                      │
│        │                │                 │ SSE                          │
│  ┌─────┴──────┐  ┌──────┴─────────────────┴───────┐                      │
│  │  grafana   │  │         rpg-assistant          │                      │
│  │   :3000    │  │  command parser · finance ·    │                      │
│  │ dashboards │  │  career funnel · goal engine   │                      │
│  └────────────┘  └──────▲───────────────▲─────────┘                      │
└─────────────────────────┼───────────────┼────────────────────────────────┘
                          │               │
                   ┌──────┴──────┐  ┌─────┴──────────────┐
                   │   Ollama    │  │     Nextcloud      │
                   │ qwen2.5:3b  │  │  Tasks (CalDAV)    │
                   │ qwen2.5:7b  │  │  via external net  │
                   └─────────────┘  └────────────────────┘
```

| Component | Role |
|---|---|
| **postgres** | Single source of truth: task history, XP wallet, finances, job funnel, mood log, campaign registry |
| **rpg-worker** | CalDAV ↔ Postgres sync engine; morning/evening AI briefings; weekly analytics |
| **rpg-assistant** | Always-on SSE listener on ntfy; parses natural-language commands into DB/calendar actions |
| **ntfy** | Self-hosted push notification broker |
| **grafana** | 4 dashboards: Hero Chronicles, Running Analytics, Discipline Stats, Campaign |
| **Ollama** | Local LLM inference (fast model for parsing, large model for analysis) |
| **Nextcloud** | Task calendar via CalDAV — requires the **Tasks** app; the system writes and completes tasks remotely |
| **Android clients** | **tasks.org** (task UI) + **DAVx⁵** (CalDAV sync adapter) — see [Client setup](#client-setup) |

---

## Feature tour

### 🧬 Gamification engine

- **XP & penalties** — every completed task grants XP by difficulty; missed deadlines deduct XP and gold.
- **Levels & ranks** — 12-level progression curve (`0 → 7500 XP`) with thematic rank titles.
- **Streaks** — best/current streaks tracked globally and per daily-minimum protocol.
- **Attributes** — 5 character stats (strength, endurance, flexibility, speed, agility) leveled by discipline category.

### 🤖 AI assistant over ntfy

Send a message to your topic; the assistant reacts:

| Command | Action |
|---|---|
| `Создай план: <цель>` | LLM decomposes the goal → parent task + subtasks in Nextcloud (`RELATED-TO` hierarchy), each with AI advice |
| `💸 200 клуб` | Logs an expense; category resolved by synonym map, fallback to LLM classification |
| `💰 1000 перевод` | Logs income |
| `баланс 50000` | Sets savings → recalculates D-Day / runway |
| `аналитика` | Runway + top expenses + LLM financial advice (numbers-only, anti-hallucination) |
| `отклик CompanyX` / `ответ` / `собес` / `оффер` | Updates job-search funnel in Postgres |
| `воронка` | Funnel report (7d / 30d) with conversion rate |
| `минимум` | Creates today's 3-task daily minimum (funnel + English + body) |
| `настроение 7, сделано: отклик, английский` | Logs mood + closes minimum tasks + updates streak |
| `Создай ежедневные задачи на N дней, название "..."` | Generates a dated recurring-task series |

### 📉 Finance module

- Transactions + monthly budgets per category (RUB/USD/PHP configurable).
- Runway calculation: `savings ÷ monthly burn` → concrete **D-Day** shown in every briefing.
- AI analytics: top categories, 90-day trend, stability advice — strictly grounded in DB numbers.

### 🎯 Campaign engine

Long-horizon goals are modeled as **campaigns**:

```json
{
  "campaign": "global-remote",
  "window": "2026-12-07 → 2027-02-01",
  "structure": {
    "act1": "Setup & packaging (11 one-shots)",
    "act2": "First revenue (3 milestones)",
    "act3": "Full-time hunt (4 milestones + BOSS gate)",
    "side": "Certifications, portfolio, documents",
    "habit": "Daily minimums + weekly reviews (281 instances)"
  },
  "xp_total": 2605,
  "gate": "2027-02-01 — decision A/B/C"
}
```

- One-shot quests with hard deadlines; recurring habits expanded day-by-day with unique dated titles.
- **Boss gates** — binary checkpoints that force an explicit decision (continue / pivot / retreat).
- Idempotent importer (`import_campaign.py seed|clean`) — no duplicate tasks, safe to re-run.

### 📊 Observability (Grafana)

- **RPG Hero Chronicles** — global stats, attributes, discipline progress, XP trend.
- **Running Analytics** — distance, pace, weekly/monthly aggregates, top runs, records.
- **Discipline Stats** — every habit as a goal bar with `ILIKE`-based fuzzy title matching (handles emoji/typos in task names).
- **Campaign** — days-to-gate, XP, level, funnel stages, mood trend, overdue/open task tables.

---

## Quick start

### 1. Configure

```bash
cp .env.example .env   # DB creds, Nextcloud CalDAV, Ollama URL, ntfy topic, currency
```

### 2. Bring up the stack

```bash
docker compose up -d --build
```

### 3. Initialize schema

```bash
docker exec -i rpg_postgres psql -U rpg_user -d rpg_stats < db/schema.sql
```

### 4. Pull LLM models (once)

```bash
docker exec rpg_ollama ollama pull qwen2.5:3b
docker exec rpg_ollama ollama pull qwen2.5:7b
```

### 5. Seed a campaign (optional)

```bash
docker exec rpg_assistant python /app/import_campaign.py seed
```

### 6. Trigger briefings manually

```bash
docker exec rpg_worker python scripts/analyze_morning.py
docker exec rpg_worker python scripts/analyze_evening.py
```

### Required `.env` keys

```ini
DB_HOST=postgres
DB_NAME=rpg_stats
DB_USER=rpg_user
DB_PASS=change_me
NEXTCLOUD_URL=https://your-nextcloud.example.com/remote.php/dav/
NEXTCLOUD_USER=your_user
NEXTCLOUD_PASS=your_app_password
OLLAMA_URL=http://ollama:11434
OLLAMA_MODEL=qwen2.5:7b
OLLAMA_FAST_MODEL=qwen2.5:3b
NTFY_URL=http://ntfy:2586
NTFY_TOPIC=rpg_hero
FIN_CURRENCY=RUB
RPG_TZ=Asia/Manila
```

---

## Client setup

The RPG engine talks to Nextcloud over **CalDAV** and stores everything as `VTODO` items in a calendar named `задачи`. For the loop to close (create → complete on phone → sync → XP), three client-side pieces are required.

### Nextcloud server — Tasks app (required)

Install the **Tasks** app from the Nextcloud App Store:

1. Log in as admin → **Apps** → search **"Tasks"** → **Download and enable**.
2. The app exposes the CalDAV `VTODO` calendars in the web UI; without it the `задачи` calendar exists but is invisible in the browser.
3. Confirm the calendar `задачи` exists (create it in the Tasks app if missing) — the assistant and worker target it by name.

### Android — tasks.org + DAVx⁵ (required for mobile)

| App | Role | Install |
|---|---|---|
| **DAVx⁵** | CalDAV/CardDAV sync adapter for Android; bridges Nextcloud calendars to the OS | F-Droid or Play Store |
| **tasks.org** | Open-source task manager; reads/writes the synced CalDAV list | F-Droid or Play Store |

Setup order matters:

1. **DAVx⁵** → *Add account* → *Login with URL and username* → base URL `https://your-nextcloud.example.com/remote.php/dav/` + your Nextcloud user/app-password.
2. Grant calendar permissions; enable the **`задачи`** calendar for sync; set a sync interval (e.g. 15 min).
3. **tasks.org** → *Settings → Synchronization → Add CalDAV list* → pick the DAVx⁵ account and the `задачи` list.
4. Complete tasks on the phone. The worker picks up completions on its next sync and awards XP / updates streaks.

> ⚠️ Without **DAVx⁵**, tasks.org cannot see Nextcloud calendars at all. Without the **Tasks** app, the Nextcloud web UI shows no tasks. Both are mandatory parts of the closed loop, not optional extras.

### Other clients

Any CalDAV-capable client works (iOS Reminders via a CalDAV account, Thunderbird, Evolution) as long as it points at the same `задачи` calendar.

---

## Project layout

```text
.
├── docker-compose.yml
├── .env.example
├── db/schema.sql
├── assistant/              # rpg-assistant image
│   ├── main.py             # SSE listener + worker thread
│   ├── command_parser.py   # intent routing (goals / finance / career)
│   ├── task_manager.py     # CalDAV client (create / complete / hierarchy)
│   ├── finance_manager.py  # transactions, budgets, runway, AI classify
│   ├── career_manager.py   # job funnel, daily minimum, mood, D-Day
│   ├── ai_engine.py        # Ollama wrapper
│   └── ntfy_listener.py    # SSE consumer (ignores bot-tagged messages)
├── rpg_system/             # shared modules (worker)
│   ├── db_manager.py
│   ├── ai_analyst.py       # morning/evening briefings, stats collector
│   ├── notifier.py         # ntfy publisher (bot-tagged to avoid loops)
│   ├── ai_prompts.py
│   └── scheduler.py
├── scripts/
│   ├── analyze_morning.py
│   ├── analyze_evening.py
│   ├── generate_weekly_tasks.py
│   └── import_campaign.py  # campaign importer (seed/clean)
├── grafana/
│   ├── provisioning/
│   └── dashboards/
└── docs/screenshots/       # images above
```

---

## Design notes

- **Bot-tagged notifications** — all outbound ntfy messages carry a `bot` tag; the assistant ignores them, preventing feedback loops where the system replies to its own briefings.
- **Anti-hallucination prompts** — briefing prompts forbid invented numbers and demand citations from the provided stats block; empty data renders as "no data yesterday", never as fake praise.
- **Fuzzy discipline matching** — dashboards aggregate tasks by `title ILIKE '%отжим%'`-style patterns instead of exact names, so emoji/typos/variations don't break progress bars.
- **Idempotency everywhere** — campaign importer checks existing titles before creating; recurring tasks are keyed by `task_key:date`.
- **Header sanitization** — ntfy HTTP headers are ASCII-only; Cyrillic/emoji titles are cleaned or sent via JSON body to avoid `latin-1` encode errors.
- **Single calendar contract** — every component (assistant, worker, tasks.org, web UI) reads/writes the same `задачи` CalDAV calendar, so mobile completions and AI-created tasks never diverge.

---

## Roadmap

- [ ] Weekly review generator (funnel + budget + XP digest every Sunday)
- [ ] Auto-degrade: tasks failed 3× in a row get halved and re-created
- [ ] Emergency protocol: 0 completions × 2 days → micro-task + support message
- [ ] Subscriptions & recurring bills module
- [ ] Mobile PWA for task completion (currently via tasks.org + DAVx⁵)
- [ ] Prometheus exporter for system health (watchdog + heartbeat)

---

## License

MIT — use it, fork it, gamify your own life.

---

<p align="center">
  <sub>Built with Docker Compose · PostgreSQL · Grafana · ntfy · Ollama · Nextcloud Tasks · tasks.org · DAVx⁵ · Python 3.11</sub>
</p>
