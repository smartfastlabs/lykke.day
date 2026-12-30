.PHONY: install serve serve-dev serve-frontend migrate migrate-create setup reset-password devices device-remove google-setup google-connect google-status google-disconnect test test-target typecheck check check-mappers check-handlers fix export-openapi generate-types

install:
	@poetry install

# Running Lykke. This also does everything that happens in the background, so only one can
# run at a time. It listens on this machine only.
UVICORN := poetry run uvicorn lykke.app:app --host 127.0.0.1 --port 8080

serve: migrate
	@$(UVICORN)

# The same, and restarts when the code changes.
serve-dev: migrate
	@$(UVICORN) --reload --reload-dir lykke

# The built app on http://localhost:8888, safe to put behind Tailscale Funnel. Use
# `npm run dev` in frontend/ while changing the code, and keep that one private.
serve-frontend:
	@cd ../frontend && npm run build && npm run serve

# Database
migrate:
	@poetry run alembic upgrade head

migrate-create: migrate
	@if [ -z "$(MSG)" ]; then \
		echo "Usage: make migrate-create MSG='your migration message'"; \
		exit 1; \
	fi
	@poetry run alembic revision --autogenerate -m "$(MSG)"

# Your password, devices and Google Calendar. Libraries warn about each other here; none of
# that is for the person at the terminal.
LYKKE := poetry run python -W ignore -m lykke.presentation.cli

setup:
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

# Quality and tests. Every test gets its own database, so yours is never touched.
PYTEST := ENV_FILE=.env.test poetry run pytest --vcr-record=once

test:
	@$(PYTEST) tests

test-target:
	@$(PYTEST) $(if $(findstring /,$(TARGET)),$(TARGET),tests -k '$(TARGET)') -vv -s

typecheck:
	@poetry run mypy lykke

check: typecheck test

check-mappers:
	@poetry run python scripts/check_mappers.py

check-handlers:
	@poetry run python -I scripts/check_handlers.py

fix:
	@poetry run ruff check --fix lykke
	@poetry run black lykke

# Type generation
export-openapi:
	@poetry run python scripts/export_openapi_schema.py

generate-types: export-openapi
	@poetry run python scripts/generate_ts_types.py
