---
starts_at: 2026-03-10 07:58
timezone: America/Chicago
---
# Alarms with a link, on the kiosk

A video plays by itself on the kiosk, but nobody ever reloads it. So whatever an alarm does,
the kiosk has to be back for the next one. Two alarms at the same time may not hide each
other. There's no internet here, so the video itself stays empty.

1. `use kiosk`, then `advance 08:00`
   **Expect:** an iframe for the video of "Morning music", with "Stop video".
2. `use phone`
   **Expect:** "Alarm Triggered" for "Morning music" with "Open link", and no iframe.
3. `use kiosk`, then click "Stop video".
   **Expect:** no iframe. "Alarm Triggered" for "Take pills", which was at 8:00am too.
4. Click "Cancel alarm", then `use phone`
   **Expect:** nothing rings on the phone either.
5. `use kiosk`, then `advance 09:00`
   **Expect:** it's still the kiosk: "Alarm Triggered" for "Read the news", with "Open link".
6. `advance 09:30`
   **Expect:** still "Read the news", as nobody turned it off.
7. Click "Cancel alarm".
   **Expect:** "Alarm Triggered" for "Leave for work", without "Open link".
8. Click "Cancel alarm".
   **Expect:** nothing rings, and the page still shows "Water the plants".
