# v0.2 human playtest checklist

> Archived v0.2 record/template. No active playtest cycle is implied.

Human playtesting is deferred by release decision. This checklist is retained for future sessions.

Candidate: **0.2.0-rc1**, five classes, four shared active/passive slots, save schema 6. Current features are frozen. Allow roughly 45–60 minutes for a first session and 20–30 minutes for each follow-up build; progression can take longer. Stop and report a crash, lost save or unusable editor. No personal details are needed: use T01, T02, etc.

Use the technical RC1 macOS candidate at `dist/Scriptfall-macOS-0.2.0-rc1/Scriptfall.app`, or launch source with `.venv/bin/python -m scriptfall`. Record which you used and the version shown in Diagnostics. An organizer can provide a separate test save; retain your normal save. Use the Controls view if a key is unclear. Laptop function keys may require Fn.

## First session

- [ ] Create/select a character; record class, level and prior ARPG/Python experience.
- [ ] Read its class description. Describe what you expect its special mechanic to do.
- [ ] In town, focus the game and press **F6** to open Skills/Build. Inspect available and level-locked skills.
- [ ] Spend a skill point to learn a skill/passive; upgrade a learned skill. Compare the current and next rank descriptions. Note what changes, especially at ranks 3 and 5 when available.
- [ ] Build a four-slot loadout. Use Up/Down to select a skill, Enter to learn/upgrade, 1–4 to choose a slot, and E to equip it (U clears the selected slot). Record all four slots and ranks.
- [ ] Include an active/passive combination. Passives only contribute while equipped; they are not buttons you cast. Ordinary attack still works. Try another mix when back in town.
- [ ] Open inventory (**I**); inspect your weapon, major affixes and any Legendary power. Explain which part of the build the gear supports. No Legendary drop is required for this session.
- [ ] Enter an available normal dungeon using its portal. Record theme/tier and starting level. Start with an ordinary early dungeon, not a high Trial.
- [ ] Fight normal packs. Observe resource recovery, group size, downtime and whether the class mechanic changes your choices.
- [ ] Fight an elite. Note its modifiers and whether the danger is readable.
- [ ] Fight the boss. Describe an ability you understood and any unexpected difficulty spike. Record clear/fail, deaths and available combat measurements.
- [ ] Return to town and change the build. Changes to learning/ranks/slots require a living character in town. Free town respec is available if needed.
- [ ] Compare a second build on the same tier with similar gear. Record changed ranks, slots and equipment rather than calling the builds identical.
- [ ] Press **F4** to open/focus the detached Programming Window. Move/resize it; keep both game and editor visible if possible.
- [ ] Save a copy of your strategy using ordinary file tools if you want to retain it, then make a small Python edit. Try a comment first, then a targeting, cooldown or resource condition using the API view.
- [ ] Use **Command/Ctrl+S** to save and **F5** to run/reload. Confirm the change affects gameplay. While the editor has focus, **F6** pauses/resumes automation; with game focus it opens the build panel.
- [ ] Try a different strategy suited to the build: accumulate/spend Combo, maintain poison, observe threats before Counter, or manage an AoE window. The shipped class archetype examples are references, not required coding experience.
- [ ] In town, use the training dummy for a ten-second measurement. Copy the visible metrics and identify unavailable ones as **unknown**.
- [ ] Save through the pause menu, quit normally, relaunch and Continue. Check class, points, ranks, four slots, gear and saved Python text.
- [ ] Optionally attempt an unlocked Abyss Trial. Record its number separately from normal dungeons; do not skip normal progression to test Trial 10.

## Coverage over follow-up sessions

Across testers, cover all five classes and three builds per class:

| Class | Archetypes to try |
| --- | --- |
| Warrior | Whirlwind; Rally burst; guarded defense |
| Ranger | isolated crit; AoE; mobility |
| Mage | fire; frost; lightning |
| Rogue | Combo finisher (`rogue_crit` example); poison; trap |
| Martial Artist | Flurry; Counter; Spirit Burst |

Use [the fixture inventory](../../gameplay/BUILDS.md) for examples. Record any archetype unavailable at your current level rather than granting yourself progress. Test early normal, mid progression, high unlocked normal tier and a representative Trial as access allows. Keep the dungeon, tier, gear and level comparable when comparing builds.

- [ ] Try 4 active/0 passive, 3/1, 2/2, 1/3 and 0/4 in town/dummy as practical; use ordinary attack for 0/4. Which tradeoffs feel worthwhile?
- [ ] Compare ranks 1–5 when points/level allow. Are rank 3/5 changes noticeable? Are any upgrades hard to justify?
- [ ] Compare one build with and without its defining passive/Legendary if available. Record both measurements, gear differences and the limitation if absent.
- [ ] Check Rage (Warrior), Energy (Ranger), Mana (Mage), Energy/Combo (Rogue), Spirit/Flow (Martial Artist). Note starvation, missed-hit behavior, and apparent endless spending with reproduction steps.

## Detached editor follow-up

- [ ] F4 opens/focuses; edit while simulation continues; game and editor focus switch naturally.
- [ ] Copy/paste Python punctuation and a comment; save/reload retains exact text.
- [ ] Introduce a small syntax error, read the error, repair and rerun. Do not test errors against your only copy of a script.
- [ ] Close/reopen the editor; check unsaved buffer and running strategy behavior.
- [ ] Browse API/events; identify missing factual state needed by your strategy. Do not request an automatic rotation helper.
- [ ] Move to a second monitor if available; otherwise mark untested. Record readability and comfort during sustained play/editing.

## Feedback questions (answer in words, no scores)

1. Does the class feel distinct? Compare Rogue/Ranger and Martial Artist/Warrior if you tried both. Does its resource/mechanic matter?
2. Do four slots create meaningful choices or a serious restriction? Is a passive worth a slot? Did you naturally try multiple loadouts?
3. Do upgrades feel meaningful? Are rank milestones noticeable? Which skill would you never upgrade, and why?
4. Are passive descriptions understandable? Do they change play? Does any feel mandatory? Support this with a comparison if possible.
5. Can you identify several viable builds? Do they change your actions and Python strategy?
6. Is the detached editor useful and comfortable? Does focus feel natural? Are API/event views sufficient? Which factual state is missing?
7. Are normal dungeons, elites and bosses understandable and appropriately difficult? Where did difficulty suddenly change?
8. Are affixes understandable, Legendary effects noticeable and loot relevant? Does gear support your chosen build?
9. How do current encounter density, downtime, group size and elite frequency feel? Record requests for more monsters for v0.4.

## Recording a session

Use [the session template](HUMAN_PLAYTEST_REPORT.md). Record factual measurements where available; **unknown** is better than an estimate presented as a measurement. Prefer ticks/simulation seconds; paused/editor time should not be counted as combat duration. Human feelings and automated measurements stay separately attributed.

Issue severity:

- **Blocker:** cannot progress, crash, data loss, unusable editor or corrupt save.
- **High:** broken class mechanic, grossly dominant build, ordinary content impossible for a class or major build nonfunctional because of passive slots.
- **Medium:** weak skill, confusing UI or underwhelming breakpoint.
- **Low:** wording, cosmetic preference or minor visual clarity.

A preference is feedback, not automatically a defect. Record expected/actual behavior, steps, occurrences/attempts and evidence. Submit local logs/screenshots only when relevant; omit personal information.

Equipment sets, gold, upgrade materials and enhancement are deferred to **v0.3**. Higher character/item/monster caps, more monster types/density, harder content and higher dungeon/endgame caps are deferred to **v0.4**. They are not Phase 5 changes.
