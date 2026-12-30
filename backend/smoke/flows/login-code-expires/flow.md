---
starts_at: 2026-03-10 09:00
timezone: America/Chicago
---
# Codes that are too old

Lykke can be on a public address, so a code that somebody left on a screen may not keep
working. Only the newest one counts, and only for ten minutes.

1. `open /me/settings/devices`, then click "Add device".
   **Expect:** a code, and "Works once, until 9:10 AM."
2. `use laptop`, `advance 09:11`, fill "Code" with the code from the phone, then click
   "Sign in".
   **Expect:** "That code doesn't work", and still the page to sign in.
3. `use phone`
   **Expect:** "This code has expired." The code and its QR code are gone.
4. Click "Get a new code".
   **Expect:** a different code, and "Works once, until 9:21 AM."
5. `do make-login`, which makes the code "w3rt-y5zn" on the computer that runs Lykke.
   `use laptop`, fill "Code" with the code from step 4, then click "Sign in".
   **Expect:** "That code doesn't work", because there is a newer one.
6. Fill "Code" with "w3rt-y5zn", then click "Sign in".
   **Expect:** today, with the task "Water plants".
7. `use phone`, then `advance 1m`
   **Expect:** it says that a device with Chrome is signed in, and no longer shows a code.
