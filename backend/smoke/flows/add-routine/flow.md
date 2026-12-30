---
starts_at: 2026-03-10 09:00
timezone: America/Chicago
---
# Cleaning on a Tuesday

A routine for another day can be done today too. That's only for today: it doesn't change when
it normally comes by.

1. `use kiosk`, `use phone`, then click "Add routine".
   **Expect:** "Morning" says "Added". "Add Cleaning" and "Add Laundry" say "Add".
2. Click "Add Cleaning".
   **Expect:** "Cleaning" says "Added", and is available with 0/2: "Vacuum", and "Mop the
   floor" after 2:00p. 2 Total, 2 Active.
3. `use kiosk`
   **Expect:** without reloading, "Vacuum" is under Tasks, and "Cleaning" has 0/2.
4. `use phone`, `open /me/today`, click "Cleaning", then swipe "Vacuum" right.
   **Expect:** "Showing 1 now · 0 done · 1 later", because the floor has to wait until 2:00pm.
5. `advance 14:01`
   **Expect:** "Cleaning" is available with 1/2.
6. Swipe "Cleaning" left, then click "Punt it". `open /me/today/routines`.
   **Expect:** "Cleaning" is "Done" with 1/2, and still "Added". It can't be added twice.
7. `open /me/today`, then `advance 08:00`
   **Expect:** "Wednesday March 11", with "Laundry" and "Morning", and no "Cleaning".
8. `advance 08:00` three times
   **Expect:** "Saturday March 14", with "Cleaning" and "Morning", and no "Laundry".
