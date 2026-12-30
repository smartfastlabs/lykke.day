---
starts_at: 2026-03-10 09:00
timezone: America/Chicago
---
# A new device signs in and out

The password is all that protects Lykke. A new device gets nothing without it, and signing
out must only affect the device that does it.

1. `use laptop`
   **Expect:** the page to sign in, without anything about the owner's day.
2. Click "Sign in" without a password.
   **Expect:** "Enter your password".
3. Fill "Password" with "smoke-test-passwort", then click "Sign in".
   **Expect:** "Wrong password", and still the page to sign in.
4. Fill "Password" with "smoke-test-password", then click "Sign in".
   **Expect:** today, with the task "Water plants".
5. Swipe "Water plants" right, then `use phone`.
   **Expect:** "Water plants" is done here too, without a reload. As that was all, the page
   says "That's all she wrote...".
6. `use laptop`, click "Menu", then "Navigation", then "Logout Sign out of this device."
   **Expect:** the page to sign in.
7. `open /me/today`
   **Expect:** still the page to sign in.
8. `use phone`, then `open /me/today/tasks`
   **Expect:** the phone is still signed in: 1 Total, 1 Done.
