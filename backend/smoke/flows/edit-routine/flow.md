---
starts_at: 2026-03-10 20:00
timezone: America/Chicago
---
# Changing a routine over a few days

The days that come are planned from the routine as it is by then, including what was taken
out of it.

1. `open /me/settings/task-definitions`, click "Stretch", then "Delete task definition".
   **Expect:** "This task is used in Morning. Remove it there first".
2. `open /me/settings/routine-definitions`, then click "Morning". Fill "Name" with "Slow
   morning" and "Available time" with "09:00", then click "Save changes".
   **Expect:** the list of routine definitions, with "Slow morning" instead of "Morning".
3. Click "Slow morning".
   **Expect:** "All changes saved", and "Available time" is 09:00.
4. Click the "Edit" of "Stretch", which is the second one. Fill the second "Available time"
   with "10:00", then click the second "Save changes".
   **Expect:** "Stretch" with "(available: 10:00:00)".
5. `open /me/today`, then `advance 09:30`
   **Expect:** "Wednesday March 11", with "Slow morning" and not "Morning". Click it: "Make
   bed" says "after 9:00a", and "Stretch" says "after 10:00a" and is under Upcoming.
6. `open /me/settings/routine-definitions`, then click "Slow morning". Empty "Available
   time", then click "Save changes". Click "Slow morning" again.
   **Expect:** "Available time" is empty.
7. Click the second "Edit", empty the second "Available time", then click the second "Save
   changes". Click the first "Remove".
   **Expect:** "Stretch" has "No schedule set". "Make bed" is gone.
8. `open /me/today`, then `advance 08:00`
   **Expect:** "Thursday March 12". "Slow morning" is available with 0/1.
9. `open /me/settings/routine-definitions`, click "Slow morning", then "Delete routine".
   **Expect:** the list of routine definitions, without "Slow morning".
10. `open /me/settings/task-definitions`, click "Stretch", then "Delete task definition".
    **Expect:** the list of task definitions, without "Stretch".
11. `open /me/today`, then `advance 08:00`
    **Expect:** "Friday March 13", with "Evening" and without "Slow morning".
