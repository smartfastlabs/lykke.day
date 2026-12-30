---
starts_at: 2026-02-27 18:00
timezone: America/Chicago
---
# New routines, on the right days

A routine that turns up on the wrong day is worse than none. This starts on the last
Friday of February, so that "the 31st" has to mean the 28th.

1. `open /me/settings/task-definitions/new`. Fill "Name" with "Take out the bins" and
   "Description" with "All three", then click "Create Task Definition".
   **Expect:** the list of task definitions, with "Take out the bins".
2. `open /me/settings/routine-definitions/new`. Fill "Name" with "Trash night" and
   "Frequency" with "Custom weekly", then click "Create Routine Definition".
   **Expect:** "Select at least one day of the week", and still "Create Routine
   Definition". Nothing is saved.
3. Click "Sunday", "Add task", then "Take out the bins".
   **Expect:** "Configure task" for "Take out the bins". Still nothing is saved.
4. Click "Attach task", "Edit", then "Cancel".
   **Expect:** "Take out the bins" is under "Tasks in this routine". Still nothing is saved.
5. Click "Create Routine Definition".
   **Expect:** the list of routine definitions, with "Trash night".
6. `open /me/settings/routine-definitions/new`. Fill "Name" with "Pay rent", "Frequency"
   with "Monthly" and "Enter day (1-31)" with "31". Click "Add task", "Take out the bins",
   fill "Task name (optional)" with "Transfer the rent", then click "Attach task" and
   "Create Routine Definition".
   **Expect:** the list of routine definitions, with "Pay rent" too.
7. `open /me/today`, then `advance 08:00`
   **Expect:** "Saturday February 28", with the routine "Pay rent" and without "Trash
   night".
8. `advance 08:00`
   **Expect:** "Sunday March 1", with the routine "Trash night" and without "Pay rent".
