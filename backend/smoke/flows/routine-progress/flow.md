---
starts_at: 2026-03-10 07:00
timezone: America/Chicago
---
# Doing part of a routine

A routine is often half done when it's put off or given up on. What was already done has to
stay done, and has to keep counting.

1. Look at the page.
   **Expect:** "Morning" with 0/3, and "Showing 1 now · 0 done · 1 later".
2. Click "Morning", then swipe "Make bed" right.
   **Expect:** "Morning" says 1/3. "Stretch" and "Read" are left to do.
3. Swipe "Morning" left, click "Snooze", then "10 min".
   **Expect:** "Showing 0 now · 0 done · 2 later", and no "Morning".
4. Click "See all routines".
   **Expect:** "Make bed" is "Done". "Stretch" and "Read" are "Snoozed". "Morning" says 1/3.
5. `open /me/today`, then `advance 07:12`
   **Expect:** "Morning" is back with 1/3.
6. Swipe "Morning" left, then click "Punt it". Click "See all routines".
   **Expect:** "Make bed" is still "Done". "Stretch" and "Read" are "Punted".
   "Morning" is "Done" with 1/3, because nothing is left of it.
7. `open /me/today`, then `advance 20:01`
   **Expect:** "Evening" with 0/2.
8. Swipe "Evening" right.
   **Expect:** no "Evening" with something left to do. If the page says "That's all she
   wrote...", that's right as well: nothing is left today.
9. `open /me/today/routines`
   **Expect:** 2 Total, 0 Active, 2 Done. "Evening" is "Done" with 2/2. "Add Evening" and
   "Add Morning" say "Added".
