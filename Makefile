.PHONY: up down build logs ps psql deploy sync seed
up:
	docker compose up -d
build:
	docker compose up -d --build
down:
	docker compose down
logs:
	docker compose logs -f --tail=100
ps:
	docker compose ps
psql:
	docker compose exec postgres psql -U $${POSTGRES_USER:-ontology} -d $${POSTGRES_DB:-ontology}
seed:
	docker compose exec core-api python -m app.seed
sync:
	bash scripts/remote-sync.sh
deploy:
	bash scripts/remote-deploy.sh
