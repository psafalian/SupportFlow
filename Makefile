.PHONY: up test lint build down

up:
	docker compose up --build

test:
	docker compose --profile test run --rm backend-test

lint:
	cd backend && uv run ruff check . && uv run mypy .
	cd frontend && npm run lint && npm run typecheck

build:
	cd frontend && npm run build
	docker compose build backend

down:
	docker compose down

