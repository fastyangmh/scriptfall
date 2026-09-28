# Human release playtest

Record OS, architecture, version and diagnostics. These checks need a human;
automated Cocoa smoke tests do not establish subjective usability or audio quality.

Automated pytest checks cover persistence, migration, isolation, recovery and
script protection. Scripted native Cocoa smoke covers title creation, editor,
pause, gameplay, normal quit and Continue; frozen native checks cover packaged
resources and saved gameplay. Evidence is linked from MVP10_REPORT.md. None of
the unchecked human tasks below is marked passed by those automated results.

- [ ] Launch the packaged application from Finder / Explorer with empty user data.
- [ ] Read the title and Python introduction; find Controls and Settings.
- [ ] Create a named Warrior, Ranger and Mage; confirm descriptions and selection.
- [ ] Move manually, attack and cast skills; interact with the portal and a door.
- [ ] Open Programming, save a change, Run, and see the character attack.
- [ ] Introduce syntax/runtime errors; correct them while gameplay remains usable.
- [ ] Browse the API through the pause menu; distinguish game pause and script pause.
- [ ] Complete a dungeon, collect loot, equip/compare gear, return to town.
- [ ] Try Forge salvage; confirm before destruction. Preview/commit a reroll.
- [ ] Observe a boss ability and death recovery; verify carried items are retained.
- [ ] Select an unlocked tier/theme; try an unlocked Abyss Trial and town dummy.
- [ ] Change volumes/comfort/window scale/fullscreen and verify persistence.
- [ ] Save, return to title, switch characters; verify separate builds and scripts.
- [ ] Quit normally, relaunch and Continue; verify character, items and code.
- [ ] Upgrade over a populated prior save and custom script; verify originals remain.
- [ ] On an isolated copy, corrupt a save and confirm recovery text/log access.
- [ ] Listen for sound quality; inspect small-window text and accessibility comfort.

Do not alter the only copy of a real save during recovery testing. Record failures
and reproduction steps locally; Scriptfall does not upload diagnostics.
