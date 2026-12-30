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
- `infrastructure` - database, repository and gateway implementations
- `presentation` - FastAPI routes, background jobs, the command line, and wiring

Dependency direction is inward: outer layers depend on inner layers, never the reverse.

## Current Status

- Not stable
- Not production-ready
- No compatibility guarantees between commits

If you are reading this, treat the project as a live lab notebook rather than a finished product.

## Cursor Quick Links

### Important Commands

- [Add Feature](.cursor/commands/add-feature.md)
- [Run Tests](.cursor/commands/run-tests.md)
- [Run Typecheck](.cursor/commands/run-typecheck.md)
- [Commit Message](.cursor/commands/commit-message.md)

### Important Rules

- [Backend Architecture](.cursor/rules/backend-architecture.mdc)
- [Python Help](.cursor/rules/python-help.mdc)
- [Events and Audit Logs](.cursor/rules/events-and-audit-logs.mdc)
- [Domain](.cursor/rules/domain.mdc)
- [Application](.cursor/rules/application.mdc)
- [Infrastructure](.cursor/rules/infrastructure.mdc)
- [Presentation](.cursor/rules/presentation.mdc)
- [Core](.cursor/rules/core.mdc)

## Running Lykke

Lykke runs on your own machine, for one person. Everything it knows is in one SQLite file,
`~/.lykke/lykke.db`, and one process does all of the work.

### Prerequisites

- Python 3.14+ with [Poetry](https://python-poetry.org)
- Node.js 25 with npm
- SQLite, any version except 3.51.0 and 3.51.1, which can freeze (`brew upgrade sqlite`)

### Setup

```bash
git clone https://github.com/smartfastlabs/lykke.day.git
cd lykke.day/backend
make setup             # installs what it needs and gives you a password
make serve             # the API and everything in the background

# In a second terminal
cd lykke.day/frontend
npm install
cd ../backend
make serve-frontend    # the app, on http://localhost:8888
```

While changing the code, use `make serve-dev` and, in `frontend/`, `npm run dev`. Both reload
by themselves.

To back Lykke up, run `sqlite3 ~/.lykke/lykke.db ".backup lykke-backup.db"`. Copying the file
while Lykke runs can miss the latest changes. `DATABASE_PATH` in `backend/.env` moves it.

### Your password and Google Calendar

These commands only work on the machine that runs Lykke, never over the network:

```bash
cd backend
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
make serve
make serve-frontend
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
