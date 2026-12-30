---
starts_at: 2026-03-10 09:30
timezone: America/Chicago
---
# Saying who goes to which meeting

What the owner says about a meeting decides whether Lykke still reminds them of it, so
taking it back has to work too.

1. `open /me/today/events`
   **Expect:** "3 events today", all under "Upcoming (3)": "Standup" 10:00am, "Dentist"
   11:00am and "Call with Kim" 1:00pm. No row has "Change attendance status".
2. Swipe "Dentist" right, then click "Went".
   **Expect:** "Dentist" has "Change attendance status".
3. Click "Change attendance status", then "Clear".
   **Expect:** it's gone from "Dentist" again.
4. `open /me/today/events`
   **Expect:** still no "Change attendance status".
5. `advance 10:01`
   **Expect:** without a reload, "Standup" is under "Earlier today (1)" and the other two
   are under "Upcoming (2)". The alarm for "Standup" rings.
6. Click "Cancel alarm", then swipe "Standup" left.
   **Expect:** a sheet with "Didn’t happen", "Missed" and "Clear", but not "Not going",
   because it has already started.
7. Click "Missed", then swipe "Call with Kim" left and click "Not going".
   **Expect:** "2 events today". "Standup" has "Change attendance status", and "Call with
   Kim" is gone.
8. `advance 13:01`, then `pushes`
   **Expect:** reminders for "Standup" and "Dentist", and none for "Call with Kim". The
   alarm for "Dentist" still rings.
