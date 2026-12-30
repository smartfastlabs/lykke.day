---
starts_at: 2026-03-10 21:00
timezone: America/Chicago
---
# Planning tomorrow the evening before

What was planned has to be there in the morning. The new day begins by itself, on a page
that stays open.

1. `open /me/tomorrow`
   **Expect:** "Wednesday March 11", the alarm "Wake up" at 6:30am, and the routine
   "Morning". Nothing else.
2. Click "Add alarm". Fill "Alarm name (optional)" with "Early train" and "HH:MM" with
   "05:45", then click "Save & return".
   **Expect:** "Early train" at 5:45am and "Wake up" are listed, in this order.
3. Click the "Remove alarm" next to "Wake up", which is the second one.
   **Expect:** "Wake up" is gone right away. "Early train" is still there.
4. Click "Add task". Fill "Task name" with "Pack lunch", then click "Save & return".
   **Expect:** "Pack lunch" under Tasks.
5. Click "Add reminder". Fill "Reminder name" with "Tickets are in the drawer", then click
   "Save & return".
   **Expect:** "Tickets are in the drawer" under Reminders, "active".
6. Click "Add routine", then "Add Packing".
   **Expect:** it says "Packing Added".
7. `open /me/tomorrow`, then click "Edit tomorrow". Fill "Starts at" with "05:00", "Ends
   at" with "01:00" and "Plan title" with "Trip to Milwaukee". Fill "Add an intention..."
   with "Stay calm", click "Add intention", then "Save changes".
   **Expect:** back on the page for tomorrow, with everything that was added.
8. Click "Edit tomorrow" again.
   **Expect:** 05:00, 01:00, "Trip to Milwaukee" and "Stay calm" were kept.
9. `open /me/today`, then `advance 05:44`
   **Expect:** "Trip to Milwaukee", "Wednesday March 11", the task, the reminder and the
   alarm "Early train". The routines are "Morning" and "Packing". Nothing is ringing.
10. `advance 05:46`
    **Expect:** "Alarm Triggered" for "Early train".
11. Click "Cancel alarm", then `advance 06:32`
    **Expect:** nothing ringing. "Wake up" was removed.
