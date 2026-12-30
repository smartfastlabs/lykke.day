---
starts_at: 2026-03-10 09:00
timezone: America/Chicago
---
# Choosing when to be reminded of events

The rules apply to every event, however far ahead they go. Without rules it's quiet.

1. `open /me/settings/calendar-notifications`. Click the first "Remove" until there are none, then "Save
   changes". Open the page again.
   **Expect:** "No rules, so there are no reminders."
2. `open /me/today`, `advance 10:01`, then `pushes`
   **Expect:** "Standup" is under "Right now". Nothing rings, and there are no notifications.
3. `open /me/settings/calendar-notifications`, click "Add rule" and fill "Minutes before" with
   2880, which is two days. Click "Add rule" again. For the second one, fill "Channel" with
   "Alarm on open devices" and "Minutes before" with 90. Click "Save changes".
   **Expect:** "Calendar reminder settings saved", and both rules are as entered.
4. `open /me/today`, click "Add", then "Add event". Fill "Name" with "Concert", click "Thu",
   fill "Start time" with 10:30, click "30 min", fill "Category (optional)" with "SOCIAL",
   then click "Add event".
   **Expect:** the dialog closes. "Concert" isn't on today's page.
5. Add another event in the same way: only the name "Dentist", "Tomorrow" and "15 min".
   `open /me/tomorrow`.
   **Expect:** "Dentist" at 9:00am, and no "Concert".
6. `open /me/today`, `advance 11:00`, then `pushes`
   **Expect:** "Calendar event created" for both, then one reminder at 10:30 that says
   "Concert" is "in 2 days".
7. `advance 07:31`
   **Expect:** "Wednesday March 11". "Alarm Triggered" for "Calendar reminder: Dentist".
8. Click "Cancel alarm". `open /me/settings/calendar-notifications`, click "Enabled", then
   "Save changes". `open /me/today`, then `advance 09:01` and `advance 09:00`.
   **Expect:** "Thursday March 12", and nothing rings.
9. `advance 10:31`, then `pushes`
   **Expect:** "Concert" is under "Right now", and there's no new notification.
