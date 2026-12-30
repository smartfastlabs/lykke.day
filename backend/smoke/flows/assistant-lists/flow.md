---
starts_at: 2026-03-10 09:00
timezone: America/Chicago
---
# What the assistant knows about you

Factoids, tactics, triggers and time blocks are lists in the settings. Something that's used by
something else can still be changed and deleted.

1. `open /me/settings/factoids/new`. Fill "Content" with "Allergic to nuts", "Type" with
   "Episodic" and "Criticality" with "Critical", then click "Create Factoid".
   **Expect:** "Allergic to nuts" with "episodic • critical".
2. Click "Allergic to nuts". Fill "Content" with "Allergic to peanuts" and "Criticality" with
   "Important", then click "Save changes".
   **Expect:** only "Allergic to peanuts", with "episodic • important".
3. `open /me/settings/time-blocks/new`. Fill "Name" with "Deep", "Description" with "No phone",
   "Type" with "Focus" and "Category" with "Planning", then click "Create Time Block".
   **Expect:** "Deep" with "FOCUS • PLANNING • No phone".
4. Click "Deep". Fill "Name" with "Deep work", empty "Description", then click "Save changes".
   **Expect:** "Deep work" with "FOCUS • PLANNING", and no description.
5. `open /me/settings/tactics/new`. Fill "Name" with "Box breathing" and "Description" with
   "Four counts each", then click "Create Tactic". Click "New Tactic" and add "Walk" with
   "Around the block" in the same way.
   **Expect:** both are listed.
6. `open /me/settings/triggers/new`. Fill "Name" with "Bad meeting" and "Description" with "Left
   me tense", then click "Create Trigger". Click "Bad meeting".
   **Expect:** both tactics, and neither is checked.
7. Click "Box breathing", then "Save tactics". `open /me/settings/triggers`, then click "Bad
   meeting".
   **Expect:** only "Box breathing" is checked.
8. `open /me/settings/tactics`, click "Box breathing", then "Delete tactic". `open
   /me/settings/triggers`, then click "Bad meeting".
   **Expect:** only "Walk" is left, and it isn't checked.
9. Click "Walk", "Save tactics", then "Delete trigger".
   **Expect:** "No triggers yet." `open /me/settings/tactics`: "Walk" is still there.
