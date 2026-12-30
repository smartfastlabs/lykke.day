---
name: smoke-test
description: Run or write Lykke's smoke tests, which use the real app in a browser on a clock you control. Use it to check that alarms, meetings, reminders and live updates still work end to end, or when asked to smoke test a change.
---

# Smoke tests

A flow is a script for you to act out: you use the app, and judge what it shows. Lykke, its
frontend, database and browser are real. The clock and the push service are stand-ins, so
nothing leaves the machine and hours pass in seconds. No flow uses Google Calendar or an LLM:
meetings are made in Lykke's own calendar.

Run every command from the repository's root:

```bash
poetry -C backend run python -m smoke <command>
```

It needs `poetry -C backend install`, `npm ci` in `frontend/` with the Node version in
`frontend/.nvmrc`, and once `poetry -C backend run playwright install chromium`.

## Running a flow

1. `list` shows the flows. `start <flow>` prints the steps and the page. One flow runs at a
   time.
2. For each step, in order: do it, compare the page with **Expect**, then record it with
   `step <number> pass|fail "<what you saw>"`. Do this before the next step, because it
   also takes the screenshot.
3. `finish` checks what was saved and prints the report. It fails the flow if a step failed
   or is missing, a check failed, or the app or page had an error. Only its result counts.

Read the page before you record a step, so never do and record it in one command. A step
passes because of what you read, not because the command worked.

If a step fails, record it as failed and go on with the next one if that still makes sense.
Don't reload, retry or work around it, and don't change the flow or the app to make it
pass. Report what you saw and what you expected instead. `stop` gives up without a result.

### Commands

| Command | What it does |
|---|---|
| `look` | Shows the time and what is on the page |
| `advance 10m`, `advance 2h`, `advance 06:40` | Lets time pass, minute by minute, with all background work |
| `click "<name>"`, `fill "<name>" "<text>"` | Uses the thing with exactly this name. `--nth 2` picks the second |
| `swipe "<text>" left\|right` | Swipes the row with this text |
| `do <event>` | Makes something happen outside the app, as the flow defines it |
| `pushes` | Lists every notification so far, with its time |
| `stop-app`, `start-app` | Restarts Lykke and leaves its page open |
| `open <path>` | Goes to a page. This reloads the app, so only do it if the step says so |
| `use kiosk`, `use laptop`, `use phone` | Switches to another device, and opens Lykke on it the first time. The rest stays open. Nobody ever signed in on the laptop |
| `screenshot [name]` | Saves a picture and prints its path |

Time stands still between commands, so take as long as you like.

### Reading the page

`look` lists what a screen reader would find. That includes labels hidden behind a row
until it's swiped, such as "Remove", "Complete Task", "Not going" and "Missed". They don't
mean that something was removed or missed. Take a screenshot when looks matter or you
aren't sure.

"That's all she wrote..." is the page for a day with nothing left to do. The app goes there
by itself, which is only right if the step says so.

## Writing a flow

Add a folder to `backend/smoke/flows/` with two files, and read an existing one first.

`flow.md` starts with `starts_at` and `timezone`, then says why the flow matters and what
to do. Number the steps, and give each an **Expect** that somebody who doesn't know Lykke
could judge: exact words and times, not "looks right". Start shortly before the
interesting moment.

`flow.py` has:

- `seed(world)`: what the owner already has. Every run starts with an empty database, so
  there is no data to maintain. All names are made up.
- `check(world)`: asserts what has to be saved in the end. Cover what the page can't show,
  such as reminders that must not be sent.
- Any other public async function becomes a `do` event: `move_meeting` is `do move-meeting`.
- `REFUSED`: requests that have to fail, such as `("POST /api/me/today/alarms answered
  400",)`. `*` stands for anything, such as an ID. Any other failed request fails the flow.

`backend/smoke/world.py` has everything a flow can set up and look at. Add to it rather
than using repositories in a flow.

A day without open tasks or meetings goes straight to "That's all she wrote...", so give
the owner something to do.

Then run the flow, break what it tests on purpose, and make sure that it fails.

## When a run itself goes wrong

Everything about a run is in `backend/smoke/.runs/<flow>-<time>/`: `server.log`,
screenshots, the report, and Lykke's own folder in `data/`. The database is a normal
SQLite file.
