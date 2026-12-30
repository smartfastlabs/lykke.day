---
starts_at: 2026-03-10 09:40
timezone: America/Chicago
---
# Two meetings at the same time

Neither meeting may hide the other. Saying no to one has to silence only that one.
Lykke doesn't warn about conflicts, so a missing warning isn't a failure.

1. Look at the page.
   **Expect:** "Budget review" and "Dentist" are both listed at 10:00am.
2. `advance 09:50`, then `pushes`
   **Expect:** one notification for each meeting.
3. Swipe "Dentist" left, then click "Not going" in the sheet that opens.
   **Expect:** "Dentist" is gone, and "Budget review" is still there.
4. `advance 09:55`, then `pushes`
   **Expect:** exactly one more notification, for "Budget review".
5. `advance 10:01`
   **Expect:** "Alarm Triggered" for "Calendar reminder: Budget review". Click "Cancel alarm":
   "Budget review" is under "Right now", and there's no alarm for "Dentist".
