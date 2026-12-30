---
starts_at: 2026-03-10 09:58
timezone: America/Chicago
---
# A meeting starts

An alarm rings when a meeting starts, on every device where Lykke is open. Dealing with it
on one device has to silence all of them.

1. Look at the page, then `use kiosk`.
   **Expect:** both show "Team sync" at 10:00am, and nothing is ringing.
2. `advance 10:00`
   **Expect:** on the kiosk, an alarm with "Calendar reminder: Team sync".
3. `use phone`
   **Expect:** "Alarm Triggered" for "Calendar reminder: Team sync" here too.
4. Click "Snooze alarm", then "10 min".
   **Expect:** nothing ringing. The alarm is listed as snoozed until 10:10am.
5. `use kiosk`
   **Expect:** nothing ringing here either.
6. `advance 10:11`. The 10 minutes began a few seconds after 10:00am.
   **Expect:** the same alarm again.
7. `use phone`, click "Cancel alarm", then `advance 10:12`
   **Expect:** nothing ringing.
8. `use kiosk`
   **Expect:** nothing ringing here either.
