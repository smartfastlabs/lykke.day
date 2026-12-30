---
starts_at: 2026-03-10 23:50
timezone: America/Chicago
---
# The app is left open overnight

By morning, an app nobody touched has to show the new day and ring its alarm. Lykke moves
on to the new day at 3:00am rather than at midnight, everywhere at once. The page stays
open the whole time, so don't use `open`.

1. Look at the page.
   **Expect:** Tuesday March 10, nothing ringing.
2. `advance 02:59`
   **Expect:** still Tuesday March 10, and nothing else changed either. No alarms are
   listed, because Tuesday's is done.
3. `advance 03:01`
   **Expect:** Wednesday March 11, with "Wake up" at 6:30am under Alarms and the routine
   "Morning" at 0/1.
4. `advance 06:29`
   **Expect:** nothing ringing yet.
5. `advance 06:30`
   **Expect:** "Alarm Triggered" for "Wake up".
6. Click "Cancel alarm", then `advance 07:00`
   **Expect:** nothing ringing, and still Wednesday March 11.
