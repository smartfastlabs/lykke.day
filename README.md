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

- [`code-patterns`](.opencode/plugins/code-patterns/index.ts) checks command handlers, query handlers, API routes and repositories when an agent changes them. Run `make check-handlers`, `make check-routes` and `make check-repositories` to check them all.
- [`opencode.jsonc`](opencode.jsonc) formats Python files with Black after each edit.

## Running Lykke

Every command below runs from this folder, through the [`Makefile`](Makefile).

Lykke runs on your own machine, for one person. One process does all of the work, and
everything it knows is in `~/.lykke`:

- `settings.yaml` - how Lykke works for you. Change it here or in the app
- `login-code.json` - a hash of the code that signs in your next device, if there is one
- `lykke.db` - everything else, in SQLite

### Prerequisites

- Python 3.14+ with [Poetry](https://python-poetry.org)
- Node.js 25 with npm
- SQLite, any version except 3.51.0 and 3.51.1, which can freeze (`brew upgrade sqlite`)

### Setup

```bash
git clone https://github.com/smartfastlabs/lykke.day.git
cd lykke.day
make setup             # installs what it needs and gives you a code to sign in
make serve             # the API and everything in the background
make serve-frontend    # in a second terminal: the app, on http://localhost:8888
```

There is no password. A code signs in one device, within 10 minutes. `make login` gives you
another one.

While changing the code, use `make serve-dev` and `make serve-frontend-dev`. Both reload by
themselves.

To back Lykke up, stop it and copy `~/.lykke`. `DATA_DIR` in `backend/.env` puts it somewhere
else. Keep the copy private: `keys.json` in it decrypts your brain dumps.

### Signing in on another device

On a device that is signed in, go to Settings → Devices → Add device. Scan the QR code with
your phone's camera, or open Lykke on the other device and type the code. Once it's signed in,
you can give it a name, such as "Kitchen tablet", and change that at any time. A device stays
signed in until you don't use it for 90 days, and you can sign it out on the same page.

On an iPhone, sign in with Safari first and then add Lykke to the Home Screen. If it's there
already, open it and type the code, because it doesn't share its sign-in with Safari.

No device at hand? `make login` shows the same codes. For QR codes, Lykke needs an address that
your phone can open: see [below](#opening-lykke-on-your-phone).

### Devices and Google Calendar

These commands only work on the machine that runs Lykke, never over the network:

```bash
make login              # get a code to sign a device in
make devices            # see which devices are signed in
make sign-out-all       # sign every device out, for example when you lost one
make google-setup       # connect Google Calendar, with a step by step guide
make google-status      # see what is connected and when it last synced
make google-disconnect
```

Lykke checks Google for changes every 5 minutes (`CALENDAR_SYNC_INTERVAL_MINUTES`). Google
never needs to reach your machine.

### Opening Lykke on your phone

Set `WEB_DOMAIN` in `backend/.env` to your public `https://` address, then run these,
each in its own terminal:

```bash
make serve
make serve-frontend
tailscale funnel 8888
```

Don't put `make serve-frontend-dev` behind a public address: it serves the source code.

### Common Commands

```bash
make check             # everything below
make check-backend     # types, mappers, handlers and tests
make check-frontend    # types, imports, lint and tests
make test              # only the backend's tests
make install           # after pulling changes
```

### Smoke tests

An agent can act out whole days in the real app, such as an alarm that is snoozed and rings
again, on a clock that it controls. Ask your agent to "run the smoke tests". How that works
and how to add one is in [the skill](.claude/skills/smoke-test/SKILL.md).

## Contributing

Contributions are welcome, especially if you are interested in AI-assisted development practices.

Before opening a PR:

1. Run `make check`
2. Keep changes small and explicit
3. Add or update tests when behavior changes
4. Document any prompt, workflow, or guardrail improvements

## License

GNU Affero General Public License v3.0 (AGPLv3) - see `LICENSE`.
