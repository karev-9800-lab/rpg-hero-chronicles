up:
	docker compose up -d --build
logs-a:
	docker logs -f rpg_assistant
logs-w:
	docker logs -f rpg_worker
brief-morning:
	docker exec rpg_worker python scripts/analyze_morning.py
brief-evening:
	docker exec rpg_worker python scripts/analyze_evening.py
campaign-seed:
	docker exec rpg_worker python scripts/import_campaign.py seed
campaign-clean:
	docker exec rpg_worker python scripts/import_campaign.py clean
psql:
	docker exec -it rpg_postgres psql -U $$(grep DB_USER .env | cut -d= -f2) -d rpg_stats
