---
starts_at: 2026-03-10 09:00
timezone: America/Chicago
---
# Adding and removing alarms

Alarms are easy to get wrong: in the past, without a name, or next to ones that already
went off.

1. `open /me/settings/alarms`, then click "New preset". Fill "Alarm name (optional)" with
   "Tea is ready", "Alarm time (optional)" with "09:05" and "Optional link" with
   "https://example.com/tea", then click "Save presets".
   **Expect:** "Alarm presets updated." The preset is still filled in.
2. `open /me/today`, click "Add", then "Add alarm". Fill "Choose a preset (optional)" with
   "Tea is ready · link".
   **Expect:** the name, the time 09:05 and the link are filled in.
3. Click "Save & return".
   **Expect:** "Tea is ready" at 9:05am under Alarms, with "Open alarm link".
4. Click "Add alarm". Fill "Alarm time" with "08:00", then click "Save & return".
   **Expect:** "8:00 am has already passed", and still on the form.
5. Fill "Alarm time" with "01:15", then click "Save & return".
   **Expect:** "1:15 am Alarm" is listed after "Tea is ready", because that's tonight.
6. Click "See all alarms".
   **Expect:** "Wake up" at 6:30am is listed as well, although it went off already.
7. Swipe "1:15 am Alarm" left.
   **Expect:** it's gone. "Wake up" and "Tea is ready" are still there.
8. `advance 09:05`, then click "Cancel alarm".
   **Expect:** "Tea is ready" rang. "Wake up" and "Tea is ready" are still listed.
9. `open /me/today/alarms`
   **Expect:** the same two alarms.
