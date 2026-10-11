.PHONY: up down build logs test lint clean

up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f

test:
	./scripts/test-all.sh

lint:
	./scripts/lint-all.sh

clean:
	docker compose down -v
