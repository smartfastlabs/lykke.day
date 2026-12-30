# lykke.day

![Tests](https://github.com/smartfastlabs/lykke.day/actions/workflows/ci.yml/badge.svg?branch=main)
[![codecov](https://codecov.io/github/smartfastlabs/lykke.day/graph/badge.svg?token=LKE5MI43G4)](https://codecov.io/github/smartfastlabs/lykke.day)

> **AI experiment + work in progress**  
> This repository is actively changing and may break at any time.  
> It is an experiment in two directions:
> 1. Developing software **with AI** (LLM-first workflows, human direction/review).
> 2. Building products **on top of LLMs** that are ethical, practical, and genuinely helpful.

## What “Lykke” Means

“Lykke” is the Danish/Norwegian word for **happiness** (or wellbeing).  
The name reflects the product goal: helping people structure days that feel meaningful, sustainable, and humane.

## What Lykke Is About

Lykke is about intentional daily living: planning your day around what matters, following through with consistency, and reflecting without turning life into hustle metrics.

The project exists to support wellbeing-first productivity. The core idea is simple: a day should feel purposeful and sustainable, not overloaded.

## Development Ethos

This repository is intentionally centered on both process and product values.

### LLM Development

- LLMs write essentially all production code in this repo.
- Humans set direction, constraints, and review.
- The goal is to learn what workflows, architecture, and guardrails make this approach reliable.
- The product goal is to explore how to build AI-powered tools that are ethical by design and useful in real life.

This means commits may be frequent, structure may shift, and rough edges are expected.

At the architecture level, the backend follows Clean Architecture with CQRS. The codebase is organized into five layers with strict dependency flow:

- `core` - shared primitives, constants, config, and cross-cutting utilities
- `domain` - entities, value objects, domain services, and domain events
- `application` - commands, queries, protocols, and use-case orchestration
- `infrastructure` - database/repository/gateway implementations and workers
- `presentation` - FastAPI routes, request/response schemas, and API wiring

Dependency direction is inward: outer layers depend on inner layers, never the reverse.

## Current Status

- Not stable
- Not production-ready
- No compatibility guarantees between commits

If you are reading this, treat the project as a live lab notebook rather than a finished product.

## Working with OpenCode

Agents work on this project through [OpenCode](https://opencode.ai), which picks all of this up by itself.

### Commands

- [`/add-feature`](.opencode/commands/add-feature.md) - Add or change a backend feature, layer by layer
- [`/commit-message`](.opencode/commands/commit-message.md) - Review the staged changes and write a commit message
- [`/pr-summary`](.opencode/commands/pr-summary.md) - Write a GitHub PR summary for the current branch
- [`/run-tests`](.opencode/commands/run-tests.md) - Run the tests and fix root causes
- [`/run-typecheck`](.opencode/commands/run-typecheck.md) - Run the type checker and fix root causes

### Instructions

Each `AGENTS.md` applies to its own folder, and is loaded when an agent reads something there:

- [Backend Architecture](backend/AGENTS.md)
- [Events](backend/lykke/AGENTS.md)
- [Domain](backend/lykke/domain/AGENTS.md)
- [Application](backend/lykke/application/AGENTS.md)
- [Infrastructure](backend/lykke/infrastructure/AGENTS.md)
- [Presentation](backend/lykke/presentation/AGENTS.md)
- [Core](backend/lykke/core/AGENTS.md)

Commands, queries, entities and other parts of a layer have their own in their folders.

### Checks

- [`handler-patterns`](.opencode/plugins/handler-patterns/index.ts) checks command handlers, query handlers, API routes and repositories when an agent changes them. Run `make check-handlers`, `make check-routes` and `make check-repositories` in `backend/` to check them all.
- [`opencode.jsonc`](opencode.jsonc) formats Python files with Black after each edit.

## Local Development

### Prerequisites

- Docker
- Optional: Python 3.14+ with Poetry (only if running backend commands outside Docker)
- Node.js 18+ with npm

### Setup

```bash
git clone https://github.com/smartfastlabs/lykke.day.git
cd lykke.day

# Backend
cd backend
poetry install
make docker-up
make init-db
make migrate-dev
make serve

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

### Your password and Google Calendar

These commands only work on the machine that runs Lykke, never over the network:

```bash
cd backend
make setup              # prepare the database and get your password
make reset-password     # get a new one and sign out every device
make devices            # see which devices are signed in
make google-setup       # connect Google Calendar, with a step by step guide
make google-status      # see what is connected and when it last synced
make google-disconnect
```

Lykke checks Google for changes every 5 minutes (`CALENDAR_SYNC_INTERVAL_MINUTES`). Google
never needs to reach your machine.

### Opening Lykke on your phone

Set `WEB_DOMAIN` in `backend/.env` to your public `https://` address, then run these in
`backend/`, each in its own terminal:

```bash
make serve             # API, worker and scheduler
make serve-frontend    # the built app, on port 8888
tailscale funnel 8888
```

Don't put `npm run dev` behind a public address: it serves the source code.

### Common Commands

```bash
# backend/
make test
make typecheck
make check

# frontend/
npm run test
npm run type-check
npm run lint
```

## Contributing

Contributions are welcome, especially if you are interested in AI-assisted development practices.

Before opening a PR:

1. Run checks (`make check` in `backend/`, tests/lint in `frontend/`)
2. Keep changes small and explicit
3. Add or update tests when behavior changes
4. Document any prompt, workflow, or guardrail improvements

## License

GNU Affero General Public License v3.0 (AGPLv3) - see `LICENSE`.
