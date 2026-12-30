---
starts_at: 2026-03-07 06:00
timezone: America/Chicago
---
# The night the clocks go forward

On March 8, it's 3:00am right after 1:59am. The day is an hour shorter, 2:30am doesn't exist,
and everything after it still has to happen at the time it shows.

1. `advance 06:31`
   **Expect:** "Saturday March 7", and the alarm "Wake up" rings.
2. Click "Cancel alarm", then `advance 01:31`
   **Expect:** still "Saturday March 7". The alarm "Lights out" rings, although it says
   2:30am: that's skipped tonight, and an hour later the day would be over.
3. Click "Cancel alarm", then `advance 01:58`
   **Expect:** still "Saturday March 7", and nothing rings.
4. `advance 3m`
   **Expect:** the time is 03:01. By itself, it's "Sunday March 8", with "Brunch" at 10:00am.
   Nothing rings.
5. `advance 06:29`
   **Expect:** nothing rings yet.
6. `advance 06:31`
   **Expect:** the alarm "Wake up" rings. "Stretch" is under Upcoming, "after 7:00a".
7. Click "Cancel alarm", then `advance 10:01` and `pushes`
   **Expect:** "Brunch" is under "Right now", and its alarm rings. It had reminders at 09:50
   and 09:55.
