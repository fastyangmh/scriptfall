# F5.3 — Dungeon objective variations

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Baseline: clean index/worktree at `60569958781ae56ae1ce305ffc3b2d1b65dfc9e5`.
Verified application 0.4.0, persistence schema 14, public API 1.0. Existing F5.1
and F5.2 authority/discovery/independent spawn streams are preserved. No versions,
Git/release operations, original user scripts or user saves changed.

[Objective rules](../../gameplay/DUNGEON_OBJECTIVES.md): normal entries select
60% Boss Hunt, 25% Purge, 15% Seal Breaker through a dedicated seed/tier stream.
Boss Hunt keeps the traditional boss/portal lifecycle. Purge requires the initial
hostile ID set including the boss, excluding every later summon/optional member.
Seal Breaker adds three fog-hidden, reachable, once-only Interact seals (two in
four-room fixtures) and still requires the original boss. No objective adds loot,
XP, currency or an encounter. Completion unlocks the existing exit once; return
uses the existing normal progression path. Trials retain their existing boss rule.

Snapshot/API/HUD expose immutable aggregate requirements and progress, with only
ordinary discovered seals in object queries/minimap/pathfinding. Click/E and
Python share command authority. Optional content cannot gate progress; required
seal actions cannot consume event rewards. Death/town/restart/close clears runtime
membership; restoration remains town-only. IDs/run checks reject old deaths and
membership stores no actor graphs. Example 08 handles discovered seals. Original
`scripts/player.py` and other user-authored Python are untouched; old scripts may
need objective awareness to finish Seal Breaker.

## Evidence and validation

Thirty-two objective tests cover deterministic selection and stream ownership,
Boss Hunt, authoritative Purge membership, actual hostile summons excluded,
Summoner-source deaths and duplicate rewards, both boss/seal orders, reachability,
fog-safe immutable queries, shared manual/Python Interact, optional accepted/
refused/failed content, late old IDs, death and isolated restart/close/save restore.
Existing event tests remain 49. The initial focused legacy run passed 111 and
failed three campaign log assertions; a new completion log restored the expected
exit-unlocked marker without changing gameplay. Initial objective tests passed
21 and failed one fixture that omitted the existing recovery call. Corrected
combined checks passed 136; expanded objective checks passed all 32.

`python -m tools.f5_3_measurements` uses full legal public-runtime exploration,
seed 2, tier 1, level 20, bare rank-one builds and alternating themes across all
six classes and all three objectives. Summoner learns a third rank-one Spirit
skill through the public town commands and uses guards/spirits with owner attacks.
All 18 fixtures completed with no deaths or script errors. Initial 18 completions
recorded no minion damage, failing that explicit participation assertion. A
minion-only guard retry completed the other 15 but lost all three Summoner runs;
no health, time, assertions or combat balance were changed. The mixed policy then
passed all 18, with Summoner minion damage 138.225/138.225/190.350 in the final measurements (three/three/four minion final hits). Initial failures and bounded retry receipts are retained.
Final fixtures took 5,893–7,375 ticks. Final measurements are under `build/validation/batch-f5-3/measurements.json`.
These initialized scenarios are representative completion evidence, not natural
progression or human balance acceptance.

An isolated read-only archive of HEAD ran the original bot at seed 2/level 3/tier 1
for all six classes. Forced Boss Hunt matches every gameplay event digest (excluding
the new objective metadata event), completion, ticks, deaths, XP, level and Gold.
The first Mage comparison differed by a quarter-unit enemy position: unnecessary
world revision invalidation at exit unlock was removed, preserving legacy navigation.
The comparison then matched all six exactly. Both original and corrected receipts
remain; this is separated from intentional Purge/Seal progression differences.

Maintained commands passed: `tools.campaigns` (25 flows), `tools.mobility_parity`
(3), `tools.natural_economy_campaigns` (10), `tools.set_economy_scenarios` (5),
`tools.validate_examples` (44), `tools.save_layouts` (23), `tools.build_audit`
(15 fixtures, 91 skills at ten ranks), `tools.strategy_measurements` (15 deterministic
fixtures), `tools.check_docs` and `tools.controls_docs --check`. Commands use the
project `.venv/bin/python`; all receipts live under ignored `build/validation/`.
No execution budgets or assertions were weakened. The final complete suite,
`python -m tools.run_tests --output build/validation/batch-f5-3/full`, passed
**2,354 tests**, zero failures/errors/skips, all eight workers successful, every
collected case executed exactly once (27.19 seconds). No full-suite retry was needed.
Final documentation checks passed local links in 53 Markdown files, both generated
API references, 44 example API checks and 165 Python snippets; controls checks passed.

## Native/frozen acceptance and limits

One display probe failed with `pygame.error: The video driver did not add any
displays`; no repeated GUI attempts. Native graphical and frozen acceptance remain
pending. On a display-capable host run `.venv/bin/python -m scriptfall --user-data
<fresh temporary directory>` and check:

- Objective name/requirement, progress, completion and next-action readability.
- Boss Hunt boss/exit behavior; Purge clear with late summons/optional actors left alive.
- Seal discovery, minimap fog, click/E activation, duplicate rejection, both boss/seal orders.
- Blood Altar/Elite Hunt with Purge and Cursed Cache/Trial Chamber with Seal Breaker.
- Summoner minion participation, exactly-once drops, death/restart cleanup and town restoration.
- Normal exit/return and Programming Window focus; repeat with a manually prepared frozen build.

Replayability remains bounded to three objectives, existing themes/bosses and a
small fixed seal count. Purge can resemble Boss Hunt for bots that already clear
all rooms; Seal Breaker has no extra combat consequence. Objective distribution
and human pacing remain provisional; no mid-run resume or objective bonuses.
F5 functional scope can be frozen after automated validation passes, with native/
frozen acceptance and balance review tracked as pending. Stop at F5.3: no automatic
feature phase, staging, commits, tags, pushes, publication or release version change.
