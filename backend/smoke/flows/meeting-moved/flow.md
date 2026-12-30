---
starts_at: 2026-03-10 13:40
timezone: America/Chicago
---
# Somebody moves a meeting in Google Calendar

Lykke asks Google for changes every 5 minutes. A meeting that moved has to move in the
open app too, and remind at the new time only.

1. Look at the page.
   **Expect:** "Budget review" at 2:00pm.
2. `do move-meeting`, then `advance 13:47`, then `pushes`
   **Expect:** "Budget review" is at 3:00pm, without reloading. One notification says that
   it changed.
3. `advance 14:49`, then `pushes`
   **Expect:** nothing new. No reminder went out for 2:00pm.
4. `advance 14:56`, then `pushes`
   **Expect:** two reminders, from 14:50 and 14:55.
