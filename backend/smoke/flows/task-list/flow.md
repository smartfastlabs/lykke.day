---
starts_at: 2026-03-10 09:00
timezone: America/Chicago
---
# Working through the task list

The most used page: adding tasks, doing them, and giving up on some.

1. Click "See all tasks".
   **Expect:** "Make bed", "Stretch", "Read", "Water plants" and "Dishes", in this order.
   5 Total, 0 Done, 5 Pending, 0 Punted.
2. Fill "Add a task" with "Buy <b>milk</b> & 🥛", then click "Add task".
   **Expect:** the task is on the list exactly as typed, once. 6 Total, 6 Pending. The
   field is empty again.
3. Fill "Add a task" with three spaces, then click "Add task".
   **Expect:** "Task name is required.", and still 6 Total.
4. Swipe "Buy <b>milk</b> & 🥛" right.
   **Expect:** it's gone from the list. 1 Done, 5 Pending, 17 %.
5. Swipe "Stretch" left, then click "Punt it".
   **Expect:** it's gone from the list. 1 Done, 4 Pending, 1 Punted.
6. Click the "Done" below the list, which is the second one (`--nth 2`).
   **Expect:** "Buy <b>milk</b> & 🥛" is listed as "Done".
7. `open /me/today/tasks`
   **Expect:** the same 4 tasks in the same order as in step 1, and the same numbers.
8. `open /me/today`, then click "Add adhoc task". Fill "Task name" with "Call the bank",
   fill "Category" with "ADMIN", then click "Save & return".
   **Expect:** back home, with "Call the bank" under Tasks, and "Available 4".
