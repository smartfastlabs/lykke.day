---
starts_at: 2026-03-10 22:00
timezone: America/Chicago
---
# Staying up past midnight

Whatever happens before the new day starts still belongs to tonight: an alarm at 1:00am, a
meeting after midnight, and a task that runs until 1:30am. When a day starts is a setting.

1. Look at the page.
   **Expect:** Tuesday March 10. "Go to bed" at 1:00am is under Alarms, and "Call with
   Tokyo" at 12:45am is among the events.
2. `open /me/settings/profile`
   **Expect:** "A new day starts at" is 03:00.
3. Change it to 05:00 and save.
   **Expect:** it goes back to the settings without an error.
4. `open /me/today`, `advance 00:35`, then click "Evening".
   **Expect:** still Tuesday March 10, with "Call with Tokyo" coming up. "Take out
   contacts" is in the routine, and can be done now.
5. `advance 00:46`, click "Cancel alarm", then `advance 01:00`
   **Expect:** first "Alarm Triggered" for "Calendar reminder: Call with Tokyo", then for "Go to
   bed".
6. Click "Cancel alarm", then `advance 01:31`
   **Expect:** "Take out contacts" is late, under "Right now".
7. Complete it. On the list, that is a swipe to the right.
   **Expect:** nothing is left, so the page becomes "That's all she wrote...".
8. `advance 03:30`
   **Expect:** still "That's all she wrote...", because the day now starts at 5:00am.
9. `advance 05:01`
   **Expect:** Wednesday March 11, by itself. "Go to bed" is under Alarms again.
