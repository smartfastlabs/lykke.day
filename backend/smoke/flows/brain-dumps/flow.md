---
starts_at: 2026-03-10 09:00
timezone: America/Chicago
---
# Brain dumps

They belong to the day they were added on, and are only encrypted in the database. Without an
LLM, nothing happens with them by itself.

1. `open /me/brain-dump`. Add three thoughts by filling "Add a thought..." and clicking "Add
   brain dump item": "Call the plumber", "Gift for Kim" and "Learn to juggle".
   **Expect:** all three are listed in that order, and the field is empty again.
2. `use kiosk`, `open /me/brain-dump`, then `use phone`. Swipe "Call the plumber" right and
   "Gift for Kim" left.
   **Expect:** "Call the plumber" can now be removed instead of punted.
3. `use kiosk`
   **Expect:** without reloading, "Call the plumber" can be removed there as well.
4. Swipe "Call the plumber" left, then `use phone`
   **Expect:** it's gone on the phone too.
5. `stop-app`, then `start-app`. `advance 01:30`, then add "Late thought".
   **Expect:** "Gift for Kim", "Learn to juggle" and "Late thought" are listed.
6. `open /me/today/brain-dumps`
   **Expect:** "Tuesday March 10". "Gift for Kim" is PUNT, "Learn to juggle" and "Late
   thought" are ACTIVE, and the last one was added at 1:30 AM.
7. Click "Late thought".
   **Expect:** "Added Mar 11, 1:30 AM" and "Date 2026-03-10".
8. `open /me/brain-dump`, then `advance 03:01`
   **Expect:** no thoughts are listed, because it's a new day.
