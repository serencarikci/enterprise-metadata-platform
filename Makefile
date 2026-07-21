.PHONY: help up down build logs test test-backend test-frontend lint format type-check migrate seed

help:
	@echo "Enterprise Metadata Platform"
	@echo "  make up             - Start stack (docker compose up --build)"
	@echo "  make down           - Stop stack"
	@echo "  make test           - Run all tests"
	@echo "  make test-backend   - Backend pytest"
	@echo "  make test-frontend  - Frontend unit tests"
	@echo "  make lint           - Lint backend + frontend"
	@echo "  make format         - Format backend"
	@echo "  make type-check     - mypy backend"

up:
	cp -n config/config-temp.env config/config.env 2>/dev/null || true
	docker compose up --build -d

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f

test: test-backend test-frontend

test-backend:
	cd backend && python -m pytest tests/ -q --tb=short

test-frontend:
	cd frontend && npm test -- --watch=false --browsers=ChromeHeadless

lint:
	cd backend && ruff check app tests
	cd frontend && npm run lint

format:
	cd backend && ruff format app tests && ruff check --fix app tests

type-check:
	cd backend && mypy app

migrate:
	cd backend && alembic upgrade head

seed:
	cd backend && python -m app.db.seed

compose-config:
	docker compose config
