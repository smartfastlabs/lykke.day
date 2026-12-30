---
starts_at: 2026-03-10 17:00
timezone: America/Chicago
---
# Reminders, today and tomorrow

A reminder that's put off until tomorrow must not get lost in between.

1. Click "Add", then "Add reminder". Fill "Reminder name" with "Call grandma", then click
   "Save & return".
   **Expect:** "Call grandma" under Reminders, and nowhere else: "Available" is still 1.
2. Click "Add reminder". Fill "Reminder name" with "Take out the trash", then click "Save &
   return". Click "See all reminders".
   **Expect:** both reminders. 2 Total, 2 Active, 0 Done, 0 Punted.
3. Swipe "Call grandma" left, then click "Remind me tomorrow".
   **Expect:** it's gone. 1 Total, 1 Active.
4. Swipe "Take out the trash" right.
   **Expect:** 1 Total, 0 Active, 1 Done, 100 %. It's still listed.
5. Swipe "Take out the trash" left.
   **Expect:** it's gone. 0 Total.
6. `open /me/tomorrow`
   **Expect:** "Call grandma" under Reminders, "active".
7. `open /me/today`, then `advance 07:00`
   **Expect:** "Wednesday March 11", with "Call grandma" under Reminders.
8. Swipe "Call grandma" left, then click "Punt it".
   **Expect:** it's gone from Reminders.
