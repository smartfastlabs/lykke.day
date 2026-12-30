---
starts_at: 2026-03-10 11:00
timezone: America/Chicago
---
# Lykke restarts while its app is open

Live updates only live in memory. After a restart, an open app has to reconnect by itself,
learn what it missed, and keep ringing alarms. The page stays open, so don't use `open`.

1. Look at the page.
   **Expect:** Tasks counts 2 as available, and "Stretch" is at 11:30am under Alarms.
2. `stop-app`, then `do water-plants`, then `look`
   **Expect:** still 2 available: the page can't know yet.
3. `start-app`, then `advance 11:02`
   **Expect:** 1 available, without reloading.
4. `advance 11:30`
   **Expect:** "Alarm Triggered" for "Stretch".
5. Click "Cancel alarm".
   **Expect:** the overlay is gone.
