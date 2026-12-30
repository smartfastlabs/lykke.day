---
starts_at: 2026-03-10 09:00
timezone: America/Chicago
---
# Checking in with your own signals

What to rate is a setting, and everything in a check-in is optional. Saved ones aren't shown
anywhere, so check() looks at them.

1. `open /me/settings/check-ins/user-status`. Click the first "Remove" three times, then "+ Add
   Signal". For the last signal, which is the fourth, fill "e.g. Anxiety" with "Back pain" and
   "What this signal should represent" with "From sitting too long". Click "Enable Now".
   **Expect:** "User status check-in enabled". The signals are Mood, Energy, Focus and Back
   pain.
2. `open /me/today`, click "Add", then "Add check-in".
   **Expect:** those four signals, with "From sitting too long" at the last one.
3. Click "Save & return".
   **Expect:** "Add text or rate at least one status signal."
4. Fill "How are you doing right now? (optional)" with "Slept well", the first "Skip" with 3.5
   and the fourth with 11.
   **Expect:** the fields say just that.
5. Click "Save & return".
   **Expect:** "Check-in saved." on the page for today.
6. `advance 01:15`, `open /me/checkin`, fill only "How are you doing right now? (optional)" with
   "Can't sleep", then click "Save & return".
   **Expect:** "Check-in saved." It's still "Tuesday March 10".
