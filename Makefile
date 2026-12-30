.PHONY: install serve serve-dev serve-frontend serve-frontend-dev migrate migrate-create setup login sign-out-all devices device-remove google-setup google-connect google-status google-disconnect test test-target typecheck check check-backend check-frontend check-mappers check-handlers check-routes check-repositories fix export-openapi generate-types

# Everything here runs from this folder. Commands for the backend start with this.
BACKEND := cd backend &&

install:
	@$(BACKEND) poetry install --quiet
	@cd frontend && npm install --no-audit --no-fund --loglevel=error

# Running Lykke. This also does everything that happens in the background, so only one can
# run at a time. It listens on this machine only.
UVICORN := $(BACKEND) poetry run uvicorn lykke.app:app --host 127.0.0.1 --port 8080

serve: migrate
	@$(UVICORN)

# The same, and restarts when the code changes.
serve-dev: migrate
	@$(UVICORN) --reload --reload-dir lykke

# The built app on http://localhost:8888, safe to put behind Tailscale Funnel.
serve-frontend:
	@cd frontend && npm run build && npm run serve

# The same, and reloads when the code changes. It serves the source code, so keep it private.
serve-frontend-dev:
	@cd frontend && npm run dev

# Database
migrate:
	@$(BACKEND) poetry run alembic upgrade head

migrate-create: migrate
	@if [ -z "$(MSG)" ]; then \
		echo "Usage: make migrate-create MSG='your migration message'"; \
		exit 1; \
	fi
	@$(BACKEND) poetry run alembic revision --autogenerate -m "$(MSG)"

# Signing in, devices and Google Calendar. Libraries warn about each other here; none of
# that is for the person at the terminal.
LYKKE := $(BACKEND) poetry run python -W ignore -m lykke.presentation.cli

setup: install
	@$(LYKKE) setup $(ARGS)

login:
	@$(LYKKE) login

sign-out-all:
	@$(LYKKE) sign-out-all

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

# Quality and tests. Every test gets its own database, so yours is never touched.
PYTEST := $(BACKEND) ENV_FILE=.env.test poetry run pytest --vcr-record=once

test:
	@$(PYTEST) tests

test-target:
	@$(PYTEST) $(if $(findstring /,$(TARGET)),$(TARGET:backend/%=%),tests -k '$(TARGET)') -vv -s

typecheck:
	@$(BACKEND) poetry run mypy lykke

# `make -k check` carries on after a failure, and `-j2` runs both sides at once.
check: check-backend check-frontend

check-backend: typecheck check-mappers check-handlers check-routes check-repositories test

check-frontend:
	@cd frontend && npm run check

check-mappers:
	@$(BACKEND) poetry run python scripts/check_mappers.py

check-handlers:
	@$(BACKEND) poetry run python -m scripts.check_handlers

check-routes:
	@$(BACKEND) poetry run python -m scripts.check_routes

check-repositories:
	@$(BACKEND) poetry run python -m scripts.check_repositories

fix:
	@$(BACKEND) poetry run ruff check --fix lykke
	@$(BACKEND) poetry run black lykke

# Type generation
export-openapi:
	@$(BACKEND) ENV_FILE=.env.test poetry run python scripts/export_openapi_schema.py

generate-types: export-openapi
	@$(BACKEND) poetry run python scripts/generate_ts_types.py
