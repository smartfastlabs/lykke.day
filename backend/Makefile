.PHONY: serve serve-frontend serve-prod serve-http test typecheck check test-target docker-up docker-down docker-restart migrate-dev migrate-test migrate-prod migrate-create migrate-reset-dev migrate-reset-test init-db migrate-data-to-prod setup reset-password devices device-remove google-setup google-connect google-status google-disconnect docker-build export-openapi generate-types worker scheduler check-mappers check-handlers check-routes check-repositories fix worker-prod dozzle

COMPOSE_FILE := ../docker-compose.yml
COMPOSE := docker compose -f $(COMPOSE_FILE)
API_SERVICE := api
DOCKER_RUN_API := $(COMPOSE) run --rm --no-deps -T $(API_SERVICE)
TEST_DATABASE_URL := postgresql+psycopg://lykke_test:password@postgres:5432/lykke_test
RESOLVE_PRODUCTION_DB_URL = if [ -n "$$PRODUCTION_MIGRATION_DB_URL" ]; then DATABASE_URL="$$PRODUCTION_MIGRATION_DB_URL"; elif [ -f .env.prod ] && grep -q '^PRODUCTION_MIGRATION_DB_URL=' .env.prod; then DATABASE_URL=$$(grep '^PRODUCTION_MIGRATION_DB_URL=' .env.prod | cut -d'=' -f2-); else echo "Error: PRODUCTION_MIGRATION_DB_URL not set and not found in .env.prod"; exit 1; fi;

# Docker management
docker-up:
	@$(COMPOSE) up -d --wait postgres redis

docker-down:
	@$(COMPOSE) down

docker-restart: docker-down docker-up

docker-build:
	@$(COMPOSE) build api worker scheduler

init-db: docker-up
	@echo "Postgres initialization runs from backend/docker/init-db.sh on first startup."
	@echo "If the postgres volume already exists, recreate it to rerun init scripts."

# Application targets (Docker-first local development)
serve:
	@$(COMPOSE) up --build api worker scheduler

# The built app on http://localhost:8888, safe to put behind Tailscale Funnel. Use
# `npm run dev` in frontend/ while changing the code, and keep that one private.
serve-frontend:
	@cd ../frontend && npm run build && npm run serve

serve-http:
	@$(COMPOSE) up --build api

worker:
	@$(COMPOSE) up --build worker

scheduler:
	@$(COMPOSE) up --build scheduler

# Database migrations
migrate-dev: docker-up
	@$(DOCKER_RUN_API) poetry run alembic upgrade head

migrate-test: docker-up
	@$(COMPOSE) run --rm --no-deps -T -e DATABASE_URL=$(TEST_DATABASE_URL) $(API_SERVICE) poetry run alembic upgrade head

migrate-reset-dev: docker-up
	@echo "Resetting dev database and migrating to current branch head..."
	@$(COMPOSE) exec -T postgres psql -v ON_ERROR_STOP=1 -U lykke -d postgres -c "DROP DATABASE IF EXISTS lykke_dev WITH (FORCE);"
	@$(COMPOSE) exec -T postgres psql -v ON_ERROR_STOP=1 -U lykke -d postgres -c "CREATE DATABASE lykke_dev OWNER lykke;"
	@$(MAKE) migrate-dev

migrate-reset-test: docker-up
	@echo "Resetting test database and migrating to current branch head..."
	@$(COMPOSE) exec -T postgres psql -v ON_ERROR_STOP=1 -U lykke -d postgres -c "DROP DATABASE IF EXISTS lykke_test WITH (FORCE);"
	@$(COMPOSE) exec -T postgres psql -v ON_ERROR_STOP=1 -U lykke -d postgres -c "CREATE DATABASE lykke_test OWNER lykke_test;"
	@$(COMPOSE) exec -T postgres psql -v ON_ERROR_STOP=1 -U lykke -d lykke_test -c "GRANT ALL ON SCHEMA public TO lykke_test;"
	@$(MAKE) migrate-test

migrate-create: docker-up
	@if [ -z "$(MSG)" ]; then \
		echo "Usage: make migrate-create MSG='your migration message'"; \
		exit 1; \
	fi
	@$(DOCKER_RUN_API) poetry run alembic revision --autogenerate -m "$(MSG)"

migrate-prod: docker-build
	@bash -c '$(RESOLVE_PRODUCTION_DB_URL) $(COMPOSE) run --rm --no-deps -T -e DATABASE_URL=$$DATABASE_URL $(API_SERVICE) poetry run alembic upgrade head'

serve-prod: docker-up
	@echo "Starting API + Taskiq worker + scheduler against production DB..."
	@bash -c ' \
		$(RESOLVE_PRODUCTION_DB_URL) \
		export DATABASE_URL=$$DATABASE_URL; \
		export REDIS_URL=redis://redis:6379; \
		$(COMPOSE) up --build api worker scheduler dozzle'

dozzle:
	@$(COMPOSE) up -d dozzle
	@echo "Dozzle is running at http://localhost:9999"

worker-prod: docker-up
	@echo "Starting Taskiq worker (and scheduler) against production DB..."
	@bash -c ' \
		$(RESOLVE_PRODUCTION_DB_URL) \
		$(COMPOSE) run --rm --no-deps -e DATABASE_URL=$$DATABASE_URL -e REDIS_URL=redis://redis:6379 $(API_SERVICE) bash -c "poetry run taskiq scheduler lykke.presentation.workers.tasks:scheduler & SCHEDULER_PID=\$$!; trap \"kill \$$SCHEDULER_PID 2>/dev/null; exit\" EXIT INT TERM; poetry run taskiq worker lykke.presentation.workers.config:broker lykke.presentation.workers.tasks"'

# Your password, devices and Google Calendar. These run on this machine rather than in
# Docker: Google sends its answer to 127.0.0.1, which a container can't receive. Libraries
# warn about each other here; none of that is for the person at the terminal.
LYKKE := poetry run python -W ignore -m lykke.presentation.cli

setup: docker-up
	@poetry install --quiet
	@$(LYKKE) setup $(ARGS)

reset-password:
	@$(LYKKE) reset-password

devices:
	@$(LYKKE) devices

device-remove:
	@if [ -z "$(ID)" ]; then echo "Usage: make device-remove ID=<id from make devices>"; exit 1; fi
	@$(LYKKE) devices remove $(ID)

google-setup:
	@$(LYKKE) google setup $(ARGS)

google-connect:
	@$(LYKKE) google connect $(ARGS)

google-status:
	@$(LYKKE) google

google-disconnect:
	@$(LYKKE) google disconnect $(ARGS)

# Quality and tests
test: docker-up
	@$(COMPOSE) run --rm --no-deps -T -e DATABASE_URL=$(TEST_DATABASE_URL) -e ENV_FILE=.env.test $(API_SERVICE) poetry run pytest tests --vcr-record=once

test-target: docker-up
	@$(COMPOSE) run --rm --no-deps -T -e DATABASE_URL=$(TEST_DATABASE_URL) -e ENV_FILE=.env.test $(API_SERVICE) poetry run pytest $(if $(findstring /,$(TARGET)),$(TARGET),tests -k '$(TARGET)') --vcr-record=once -vv -s

typecheck:
	@$(DOCKER_RUN_API) poetry run mypy lykke

check-mappers:
	@$(DOCKER_RUN_API) poetry run python scripts/check_mappers.py

# These only read the code, so they run without Docker
check-handlers:
	@python3 -m scripts.check_handlers

check-routes:
	@python3 -m scripts.check_routes

check-repositories:
	@python3 -m scripts.check_repositories

fix:
	@$(DOCKER_RUN_API) poetry run ruff check --fix lykke
	@$(DOCKER_RUN_API) poetry run black lykke

check:
	@$(MAKE) typecheck
	@$(MAKE) test

# Type generation
export-openapi:
	@$(DOCKER_RUN_API) poetry run python scripts/export_openapi_schema.py

generate-types: export-openapi
	@$(DOCKER_RUN_API) poetry run python scripts/generate_ts_types.py

# Data migration
migrate-data-to-prod: docker-build
	@if [ -z "$$DEST_DATABASE_URL" ]; then \
		$(RESOLVE_PRODUCTION_DB_URL) \
		$(COMPOSE) run --rm --no-deps -T -e DEST_DATABASE_URL=$$DATABASE_URL $(API_SERVICE) poetry run python scripts/migrate_data_to_production.py $(ARGS); \
	else \
		$(COMPOSE) run --rm --no-deps -T -e DEST_DATABASE_URL=$$DEST_DATABASE_URL $(API_SERVICE) poetry run python scripts/migrate_data_to_production.py $(ARGS); \
	fi
