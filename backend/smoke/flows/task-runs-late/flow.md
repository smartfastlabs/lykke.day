---
starts_at: 2026-03-10 08:45
timezone: America/Chicago
---
# A task runs late, and is then done

A task that can be done from 9:00 to 10:00 has to move through the page as time passes.
Completing the last thing ends the day.

1. Look at the page.
   **Expect:** "Take vitamins" under "Upcoming".
2. `advance 09:10`
   **Expect:** it's no longer under "Upcoming", and Tasks counts 1 as available.
3. `advance 09:50`
   **Expect:** "Take vitamins" under "Needs attention".
4. `advance 10:05`
   **Expect:** "Take vitamins" under "Right now", and no longer under "Needs attention".
5. Swipe "Take vitamins" right.
   **Expect:** the page changes to "That's all she wrote...".
