---
starts_at: 2026-03-10 09:00
timezone: America/Chicago
---
# Back home from another time zone

Lykke is still on Copenhagen's time, where it's 3:00pm. After switching, everything has to
happen at the time it shows, with nothing at the moment it would have been in Copenhagen.

1. `use kiosk`, then click "Keep timezone Europe/Copenhagen". `open /me/today/kiosk`.
   **Expect:** it doesn't ask again.
2. `use phone`
   **Expect:** "New timezone detected", as this device hasn't been asked yet.
3. Click "Use timezone America/Chicago".
   **Expect:** "Timezone updated to America/Chicago", and still "Tuesday March 10". "Take
   pills" is at 8:00pm, "Dentist" at 11:00am and "Dinner" at 9:30pm.
4. `advance 14:01`
   **Expect:** "Alarm Triggered" for "Calendar reminder: Dentist". Click "Cancel alarm":
   "Take pills" doesn't ring, although it's 8:00pm in Copenhagen by now.
5. `advance 17:59`
   **Expect:** nothing rings. "Unpack" is under Upcoming, "after 6:00p".
6. `advance 20:01`
   **Expect:** "Alarm Triggered" for "Take pills". "Unpack" is under Tasks.
7. Click "Cancel alarm", then `advance 21:31`
   **Expect:** still "Tuesday March 10", although it's a new day in Copenhagen. "Dinner" is
   under "Right now".
