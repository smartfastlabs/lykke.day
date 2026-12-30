---
starts_at: 2026-03-10 09:00
timezone: America/Chicago
---
# The kiosk keeps up with the phone

The kiosk hangs on the wall and nobody ever reloads it. Whatever happens on the phone has
to show there by itself, including what leaves today.

1. `use kiosk`
   **Expect:** Reminders 0, Events 1 with "Dentist" at 3:00pm, Tasks 3, and the routine
   "Morning" with 0/3. "WS connected".
2. `use phone`, click "Add", then "Add reminder". Fill "Reminder name" with "Call
   grandma", then click "Save & return". `use kiosk`
   **Expect:** Reminders 1, with "Call grandma". Still Tasks 3.
3. `use phone`, swipe "Call grandma" left, then click "Remind me tomorrow". `use kiosk`
   **Expect:** Reminders 0. It's no longer for today.
4. `use phone`, click "Morning", then swipe "Stretch" right. `use kiosk`
   **Expect:** Tasks 2 without "Stretch", and "Morning" with 1/3.
5. `use phone`, click "Add", then "Add event". Fill "Name" with "Lunch with Kim" and
   "Start time" with "12:30", then click the "Add event" at the bottom. `use kiosk`
   **Expect:** Events 2, with "Lunch with Kim" at 12:30pm before "Dentist".
6. `do move-dentist`
   **Expect:** Events 1. "Dentist" is gone, because it's tomorrow now.
7. `do move-review`
   **Expect:** Events 2. "Review" was tomorrow, and is today at 4:00pm now.
8. `use phone`, then `open /me/today/edit`. Fill "Plan title" with "A calm day", then
   click "Save changes". `use kiosk`
   **Expect:** "A calm day" at the top instead of "Today".
