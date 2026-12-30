---
starts_at: 2026-03-10 06:29
timezone: America/Chicago
---
# Snoozing for a whole day

"1 day" goes past the end of today. What was snoozed has to come back tomorrow, although
tomorrow is a new day with its own alarms and tasks. The page stays open the whole time,
so don't use `open`.

1. Look at the page.
   **Expect:** "Leave for airport" at 6:30am under Alarms, and the task "Renew passport".
2. `advance 06:30`, click "Snooze alarm", then "1 day".
   **Expect:** nothing ringing, and the alarm says "Snoozed until 6:30am".
3. Swipe "Renew passport" left, click "Snooze", then "1 day".
   **Expect:** "Renew passport" is gone. The alarm is still listed as snoozed.
4. `advance 05:00`
   **Expect:** nothing ringing.
5. `advance 06:28`
   **Expect:** still nothing ringing.
6. `advance 06:32`
   **Expect:** "Alarm Triggered" for "Leave for airport".
7. Click "Cancel alarm".
   **Expect:** nothing ringing. "Renew passport" is back on the list.
