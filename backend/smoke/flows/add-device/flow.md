---
starts_at: 2026-03-10 09:00
timezone: America/Chicago
---
# A signed-in device adds another one

Nobody has to be at the computer that runs Lykke to sign in somewhere new. A code signs in
exactly one device, whether it's typed or scanned, and a lost device can be signed out from
any other. On the laptop, nobody signed in yet.

1. `open /me/settings/devices`
   **Expect:** only "Phone", which is "This device". There is no button to sign it out.
2. Click "Add device".
   **Expect:** a QR code, a code of two times four characters, and "Works once, until
   9:10 AM."
3. `use laptop`, fill "Code" with the code from the phone, then click "Sign in".
   **Expect:** today, with the task "Water plants".
4. `use phone`, then `advance 1m`
   **Expect:** without a reload, the code is gone and it says that a device with Chrome is
   signed in. It's listed next to "Phone", with a button to sign it out.
5. `use laptop`, click "Menu", then "Navigation", then "Logout Sign out of this device."
   Fill "Code" with the same code again, then click "Sign in".
   **Expect:** "That code doesn't work", because it was used before.
6. `use phone`, then click "Add device".
   **Expect:** a new code. Only "Phone" is listed, because the laptop signed out.
7. `use laptop`, then `open /login#code=` followed by the new code. That is what scanning the
   QR code opens.
   **Expect:** the page to sign in, with the code filled in and without an error. It doesn't
   sign in by itself.
8. Click "Sign in".
   **Expect:** today, with the task "Water plants".
9. `use phone`, `advance 1m`, then click the button that signs the device with Chrome out.
   **Expect:** it says that it's signed out, and only "Phone" is listed.
10. `use laptop`, then `open /me/today`
    **Expect:** the page to sign in.
