---
starts_at: 2026-03-10 09:00
timezone: America/Chicago
---
# A signed-in device adds another one

Nobody has to be at the computer that runs Lykke to sign in somewhere new. A code signs in
exactly one device, whether it's typed or scanned, and a lost device can be signed out from
any other. Browsers only tell what kind of device it is, so you can say what to call it. On
the laptop, nobody signed in yet.

1. `open /me/settings/devices`
   **Expect:** only "Phone", which is "This device". There is no button to sign it out.
2. Click "Add device".
   **Expect:** a QR code, a code of two times four characters, and "Works once, until
   9:10 AM."
3. `use laptop`, fill "Code" with the code from the phone, then click "Sign in".
   **Expect:** today, with the task "Water plants".
4. `use phone`, then `advance 1m`
   **Expect:** without a reload, the code is gone and it says that a device with Chrome is
   signed in. It asks what to call it, with that name filled in.
5. Fill "Device name" with "Work laptop", then click "Save".
   **Expect:** "Work laptop" is listed next to "Phone", with a button to sign it out. The
   question is gone.
6. Click "Rename Phone", fill "Device name" with "Pocket", then click "Save".
   **Expect:** "Pocket" is "This device", and "Work laptop" is still listed.
7. `use laptop`, then `open /me/settings/devices`
   **Expect:** "Work laptop" is "This device", and "Pocket" is listed too.
8. Click "Menu", then "Navigation", then "Logout Sign out of this device." Fill "Code" with
   the same code again, then click "Sign in".
   **Expect:** "That code doesn't work", because it was used before.
9. `use phone`, then click "Add device".
   **Expect:** a new code. Only "Pocket" is listed, because the laptop signed out.
10. `use laptop`, then `open /login#code=` followed by the new code. That is what scanning the
    QR code opens.
    **Expect:** the page to sign in, with the code filled in and without an error. It doesn't
    sign in by itself.
11. Click "Sign in".
    **Expect:** today, with the task "Water plants".
12. `use phone`, `advance 1m`, then click "Cancel".
    **Expect:** the device with Chrome keeps the name it came with, and nothing is asked.
13. Click the button that signs the device with Chrome out.
    **Expect:** it says that it's signed out, and only "Pocket" is listed.
14. `use laptop`, then `open /me/today`
    **Expect:** the page to sign in.
