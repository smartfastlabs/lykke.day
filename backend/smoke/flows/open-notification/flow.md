---
starts_at: 2026-03-10 09:48
timezone: America/Chicago
---
# Tapping a notification, and losing the connection

Tapping one opens its page, which has to be about something. What's done while Lykke can't be
reached isn't saved, so the app has to say so.

1. `advance 09:51`, `open /me/today/notifications`, then click the first "Standup starts in 10
   minutes (10:00 AM)."
   **Expect:** "Sent Mar 10, 9:50 AM", and "Standup" at 10:00am under Events.
2. Swipe "Standup" left, then click "Not going". `open /me/today`.
   **Expect:** "Dentist" is listed, and "Standup" isn't.
3. `advance 09:56`, then `pushes`
   **Expect:** one more notification, for "Dentist".
4. `stop-app`, then swipe "Water the plants" right.
   **Expect:** "Can't reach Lykke. Try again in a moment." The task is still there.
5. `start-app`, then `advance 09:58`. Swipe "Water the plants" right again.
   **Expect:** it's gone, and "Pay rent" is still there.
6. `open /me/today/notifications`, then fill "Search notifications" with "Dentist".
   **Expect:** only the notification for "Dentist".
7. `open /me/today`, then `advance 10:01`
   **Expect:** nothing rings for "Standup".
