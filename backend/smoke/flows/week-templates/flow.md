---
starts_at: 2026-03-13 18:00
timezone: America/Chicago
---
# A different Saturday

Every day is planned from the template for its weekday, so whatever happens to a template,
the next day still has to be planned.

1. `open /me/settings/day-templates/new`. Fill "Slug" with "lazy day", "Start time" with
   "09:00", "End time" with "22:00", "Alarm name" with "Sleep in", "Alarm time" with
   "09:30" and "Type" with "Generic". Click "Add alarm", then "Create Day Template".
   **Expect:** the list of day templates, with "lazy day" and "default" in it.
2. `open /me/settings/time-blocks/new`. Fill "Time block name" with "Reading", the type
   with "Other" and the category with "Hobby", then click "Create Time Block".
   **Expect:** the list of time blocks, with "Reading".
3. `open /me/settings/day-templates`, then click "lazy day". Fill "Time Block Definition"
   with "Reading (OTHER)", "Block start" with "20:00" and "Block end" with "21:30", then
   click "Add Time Block".
   **Expect:** "Reading" from 20:00 to 21:30, and "Sleep in" under Alarms.
4. `open /me/settings/profile`. Fill "Saturday template" with "lazy day", then click "Save
   changes".
   **Expect:** it's saved, without an error.
5. `open /me/settings/day-templates`, then click "lazy day". Click "Delete template".
   **Expect:** "This template is used on Saturday. Choose another one in your profile first".
6. Fill "Slug" with "slow day", then click "Save changes".
   **Expect:** the list of day templates, with "slow day" instead of "lazy day".
7. `open /me/settings/profile`
   **Expect:** "slow day" is selected for Saturday, and "default" for the other days.
8. `open /me/today`, then `advance 09:30`
   **Expect:** "Saturday March 14". The alarm "Sleep in" rings. "Current: No active block"
   and "Next: Reading (8:00p - 9:30p)".
9. Click "Cancel alarm", then `advance 20:01`
   **Expect:** "Current: Reading (8:00p - 9:30p)" and "Next: No upcoming block".
10. `advance 09:31`
    **Expect:** "Sunday March 15". No alarm rings, and there are no time blocks.
