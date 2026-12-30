---
starts_at: 2026-03-10 23:45
timezone: America/Chicago
---
# Somebody's birthday

What takes all day starts at midnight, but nobody wants an alarm then. It has to stay
visible until the day is over.

1. `open /me/tomorrow`
   **Expect:** "Mom's birthday" as "all day", then "Standup" at 10:00am.
2. `open /me/today`, `advance 00:05`, then `pushes`
   **Expect:** still "Tuesday March 10". No alarm rings, and there are no notifications.
3. `advance 08:00`
   **Expect:** "Wednesday March 11". Under Events: "Mom's birthday" with "All day", then
   "Standup" at 10:00am.
4. Click "See all events".
   **Expect:** "2 events today". "Mom's birthday" is under "All day (1)", and "Standup"
   under "Upcoming (1)".
5. `use kiosk`
   **Expect:** Events 2, with "all day Mom's birthday" first.
6. `use phone`, then `open /me/today/edit`
   **Expect:** "Starts at" is 09:30 and "Ends at" is 11:30, half an hour around "Standup".
7. `open /me/today`, `advance 10:00`, click "Cancel alarm", then `advance 21:00`
   **Expect:** "Mom's birthday" is still under Events, and "Standup" no longer is.
