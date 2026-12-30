---
starts_at: 2026-03-10 06:28
timezone: America/Chicago
---
# A morning alarm is snoozed, then goes off again

Snoozing has to keep an alarm quiet, and then ring it again without anybody touching the
app. The page stays open the whole time, so don't use `open`.

1. Look at the page.
   **Expect:** "Wake up" at 6:30am under Alarms, and nothing ringing.
2. `advance 06:30`
   **Expect:** "Alarm Triggered" fills the screen, for "Wake up".
3. Click "Snooze alarm", then "10 min".
   **Expect:** the overlay is gone, and "Wake up" says "Snoozed until 6:40am".
4. `advance 06:39`
   **Expect:** still quiet.
5. `advance 06:41`
   **Expect:** "Alarm Triggered" is back. Alarms are looked at once a minute, so 6:40 can
   be slightly too early.
6. Click "Cancel alarm", then `advance 07:00`
   **Expect:** the overlay went away and stayed away, and "Wake up" is no longer listed.
