---
starts_at: 2026-03-10 09:00
timezone: America/Chicago
---
# A new device signs in and out

A code from the computer that runs Lykke signs a new device in. Without one, a device gets
nothing, and signing out must only affect the device that does it.

1. `use laptop`
   **Expect:** the page to sign in, without anything about the owner's day.
2. Click "Sign in" without a code.
   **Expect:** "Enter your code".
3. Fill "Code" with "k7m2-p9xd", then click "Sign in".
   **Expect:** "That code doesn't work", as nobody made one yet. Still the page to sign in.
4. `do make-login`, which is what `make login` does. Fill "Code" with "k7m2-p9xe", then
   click "Sign in".
   **Expect:** "That code doesn't work" again, because the last letter is wrong.
5. Fill "Code" with "K7M2 P9XD", then click "Sign in".
   **Expect:** today, with the task "Water plants". How a code is typed doesn't matter.
6. Swipe "Water plants" right, then `use phone`.
   **Expect:** "Water plants" is done here too, without a reload. As that was all, the page
   says "That's all she wrote...".
7. `use laptop`, click "Menu", then "Navigation", then "Logout Sign out of this device."
   **Expect:** the page to sign in.
8. `open /me/today`
   **Expect:** still the page to sign in.
9. `use phone`, then `open /me/today/tasks`
   **Expect:** the phone is still signed in: 1 Total, 1 Done.
