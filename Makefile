.PHONY: up down build logs test lint migrate seed clean

up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f

migrate:
	cd backend && alembic upgrade head

seed:
	./scripts/seed.sh

test:
	./scripts/test-all.sh

lint:
	./scripts/lint-all.sh

clean:
	docker compose down -v
