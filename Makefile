.PHONY: help setup dev backend frontend test lint seed load docker docker-down clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------

setup: ## Install all dependencies (backend + frontend)
	cd backend && python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt -r requirements-dev.txt
	cd frontend && npm ci

# ---------------------------------------------------------------------------
# Development
# ---------------------------------------------------------------------------

dev: ## Start backend + frontend for local dev (requires Postgres + Redis running)
	@echo "Starting backend on :8000 and frontend on :3000..."
	@trap 'kill 0' INT; \
		cd backend && . .venv/bin/activate && uvicorn app.main:app --reload --port 8000 & \
		cd frontend && npm run dev & \
		wait

backend: ## Start backend only
	cd backend && . .venv/bin/activate && uvicorn app.main:app --reload --port 8000

frontend: ## Start frontend only
	cd frontend && npm run dev

# ---------------------------------------------------------------------------
# Quality
# ---------------------------------------------------------------------------

test: ## Run backend tests
	cd backend && python -m pytest tests/ -v --tb=short

test-cov: ## Run backend tests with coverage
	cd backend && python -m pytest tests/ -v --tb=short --cov=app --cov-report=term-missing

lint: ## Lint backend code
	cd backend && ruff check app/ --select E,W,F --ignore E501

lint-fix: ## Auto-fix lint issues
	cd backend && ruff check app/ --select E,W,F --ignore E501 --fix

# ---------------------------------------------------------------------------
# Data & Models
# ---------------------------------------------------------------------------

seed: ## Run seed script (download data, train, register, promote)
	cd backend && python -m seed.seed_data

load: ## Generate 200 synthetic predictions for monitoring dashboard
	cd backend && python -m scripts.generate_load

# ---------------------------------------------------------------------------
# Docker
# ---------------------------------------------------------------------------

docker: ## Build and start all services with Docker Compose
	docker compose up --build

docker-up: ## Start services (no rebuild)
	docker compose up

docker-down: ## Stop all services
	docker compose down

docker-clean: ## Stop services and remove volumes
	docker compose down -v

# ---------------------------------------------------------------------------
# Cleanup
# ---------------------------------------------------------------------------

clean: ## Remove build artifacts and caches
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	rm -rf backend/.venv backend/data frontend/.next frontend/node_modules
