---
starts_at: 2026-03-10 09:00
timezone: America/Chicago
---
# Devices that get notifications

Every run is a new install, so the keys that sign notifications are made on the way. The
phone is subscribed already. Browsers subscribe with their maker's servers, which the harness
stands in for.

1. `open /me/settings/notifications/push`, then click "Subscribe". Fill "e.g., My iPhone,
   Work Laptop" with "Tablet", then click the second "Subscribe".
   **Expect:** the dialog closes. "Tablet" and "Phone" are listed.
2. Click "Send test push".
   **Expect:** "Sent test notification to 2 devices."
3. Click "Subscribe" again, fill in "Old tablet", then click the second "Subscribe".
   **Expect:** it's the same device, so "Old tablet" replaces "Tablet". There are still two.
4. Click "Old tablet", fill "Device name" with "Kitchen tablet", then click
   "Save changes".
   **Expect:** "Kitchen tablet" and "Phone" are listed.
5. Click "Kitchen tablet", then "Send test push".
   **Expect:** "All changes saved", and "Sent test notification to Kitchen tablet."
6. `advance 09:51`, then click "Delete subscription".
   **Expect:** only "Phone" is listed.
7. `advance 11:00`, then `pushes`
   **Expect:** "This device now gets notifications from Lykke." twice, two test notifications,
   then both reminders for "Standup" and both for "Dentist".
