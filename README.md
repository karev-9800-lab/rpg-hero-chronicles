# Homelab / Self-hosted Projects

Монорепо с сервисами домашнего сервера: музыкальный стек, трекер задач,
Telegram-боты, Nextcloud, GitLab CI и LLM-инфраструктура.

> ⚠️ Все секреты вынесены в `.env`-файлы (в репозитории лежат только
> `.env.example` с заглушками `CHANGE_ME`). Перед запуском скопируйте
> пример и заполните своими значениями. Токены ботов и пароли, которые
> когда-либо были в этом репозитории, считаются скомпрометированными —
> перевыпустите их.

## Структура

| Директория   | Описание                                                        |
|--------------|-----------------------------------------------------------------|
| `tasks/`     | Трекер задач «RPG»: FastAPI + PostgreSQL, CalDAV-синхронизация с Nextcloud, AI-ассистент (`assistant/`), ntfy-уведомления, Grafana |
| `navidrome/` | Музыкальный стек: Navidrome, Lidarr, Prowlarr, qBittorrent, slskd |
| `bots/`      | Telegram-боты: tgbot, navi-ai (плейлисты), tradingNews, trade, upwork-монитор |
| `nc/`        | Nextcloud (Docker + Apache SSL)                                 |
| `gitlab/`    | GitLab CE + nginx, CI-агенты                                    |
| `ollama/`    | Ollama + Open WebUI, сетевые ограничения                        |

## Быстрый старт

Каждый сервис — самостоятельный docker-compose проект:

```bash
cd tasks
cp .env.example .env        # заполнить свои значения
docker compose up -d
```

То же самое для остальных директорий (`navidrome/`, `nc/`, `bots/*`, `ollama/`).

## Переменные окружения

Основные группы (полный список — в `.env.example` каждого сервиса):

- `NEXTCLOUD_URL`, `NEXTCLOUD_USER`, `NEXTCLOUD_PASS` — доступ к CalDAV/WebDAV
- `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASS` — PostgreSQL
- `BOT_TOKEN` / `TELEGRAM_BOT_TOKEN` — токены Telegram-ботов (@BotFather)
- `NTFY_URL`, `NTFY_TOKEN` — push-уведомления
- `OLLAMA_URL` — локальный LLM
- `LIDARR_API_KEY`, `NAVIDROME_*` — музыкальный стек
- `GITLAB_ROOT_PASSWORD` — первичный пароль root GitLab

## Публикация

Перед первым публичным push рекомендуется выложить историю без секретов:

```bash
# самый простой способ — одна «чистая» история
git checkout --orphan clean-main
git add -A && git commit -m "Initial public release"
git branch -D main && git mv -f clean-main main 2>/dev/null || git rename-branch clean-main main
```

Либо переписать историю целиком через `git filter-repo`.
