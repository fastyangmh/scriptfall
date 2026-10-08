# Feature F12: dedicated Equipment Sets

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Exactly four Sets were added to the existing framework. Initial staged/unstaged
baseline was clean; actual baseline collection was **3,051 tests**, nine playable
classes, five Sets, schema **16**, scripting API **1.0**, application **0.4.0**,
50 affixes and 33 Legendary powers. No application/schema/API version change,
migration, item conversion, Git mutation or integration-candidate rebuild occurred.
Original saves, backups, settings and player scripts were not validation inputs or
modified. Historical F7 attribution remains **E — unresolved**.

## Definitions and eligibility

All four use Rare helmet/chest/gloves/boots and cumulative **2/3/4** thresholds.
Their bonuses activate only for their named class; off-class ownership preserves
identity and ordinary stats. Stable piece IDs remain `set_id:slot`.

| Stable ID / name / class | 2 pieces | 3 pieces | 4 pieces |
| --- | --- | --- | --- |
| `concordant` / Concordant Host / Summoner | Summon Guard/Spirit cost 10% less Mana | Owned Guard/Spirit maximum health +15%; refresh never heals | Accepted Focus with both living types gives current minions +20% attack speed for 2s, once per 6s; new summons do not inherit it |
| `vigilant` / Vigilant Bastion / Knight | Judgment costs 10% less Resolve | Sanctuary radius +8 | First positive frontal guarded hit primes one Sanctuary cast within 2s: duration +1s, capped at 4s and 60% of cooldown |
| `tempered` / Tempered Fury / Barbarian | Heavy Swing costs 10% less Fury | Ground Slam radius +6 | Positive paid Heavy Swing/Ground Slam outside Berserk primes one Berserk cast within 3s: duration +1s, including its incoming-damage drawback; once per 8s, with at least 4s recovery |
| `wayfarer` / Wayfarer's Measure / Assassin | Measured Step costs 20% less Energy | Precision Strike range +6 | Positive primary consumption of one ready owned Mark reduces equipped Measured Step remaining cooldown by 2s once, floored at zero |

Bases, piece IDs and exact current tooltips are in the [Set catalog](../../gameplay/SETS.md)
and both generated [API references](../../../API_REFERENCE.md#equipment-set-catalog).
Tooltips retain active/locked threshold labels, show class requirements for all
owners, and fit the current inventory detail width in the host font check. No new
collection UI, class, rarity, slot, crafting rule, currency or public script exists.

## Authoritative lifecycle and F11 interaction

Set counts still derive from valid distinct equipped identities/slots/instances;
inventory and stash do not count. There is no second count cache. Equip, replacement,
unequip and restore use existing equipment refresh. Dropping a threshold removes
its pending Set opportunities/gates/minion buffs immediately and refreshes minion
health without healing. Already accepted Sanctuary/Berserk retain their finite
cast snapshots; subsequent casts use the remaining thresholds.

Rejected actions grant nothing. First guarded-hit detection uses the existing
resolved frontal physical outcome. Mark consumption uses the existing positive
primary boundary before Legendary secondary requests, so multihits consume once
and secondary/periodic damage cannot consume. Paid calm-spender detection runs once
after the accepted primary cast, regardless of victim count. Focus validates visible
targets and owned living minions; gates and markers hold no discarded actors.
No detection draws RNG or performs another damage calculation. No hook recursively
casts, creates minions, grants Fury/Resolve, or consumes another Mark.

Death, map/run/training reset and teardown clear transient Set state. Successful
skill/preset/attribute/Paragon changes clear opportunities after persistence succeeds;
failed transactions retain prior state. Saving/previewing presets neither captures
gear nor refreshes effects. Observation and preview tests preserve RNG, events,
resources and effect clocks. Equipment rejection with a full inventory preserves
thresholds and pending effects. Existing enhancement/reroll, stash, protection and
bulk-action rules preserve membership; character-switch/fresh-process tests restore
only static equipment identity and never Set combat transients.

All Sets work without F11. Each is also tested separately with both dedicated
powers. Concord/Regroup coexist with bounded Focus attack speed; Knight damage
primes coexist with the Sanctuary extension; Heavy Swing's Set discount multiplies
with Berserk Economy while Measured Slam retains its calm-only condition; Assassin
followthrough and Step regeneration coexist with one Mark cooldown refund. Normal
minion caps, frontal geometry, skill slots, Mark ownership, Berserk drawback and
recovery remain authoritative. No extra damage-resolution/proc path was introduced.

Schema remains **16**. Set IDs already serialize generically; **no migration is
required**. Historical migrations and existing item identities remain unchanged.

## Controlled comparisons

Thirty-six initialized fixtures: four classes × no dedicated power/Power 1/Power 2
× **0/2/4 pieces**, each with exact independent replay. Fixed seed seven, level 40,
rank-one skills, zero attributes/Paragon, identical four Rare armor bases/rolls/
modifiers and identical ring base/rolls/modifiers per class. Membership alone changes
between thresholds; the same declared 12-second immortal-dummy policy runs in every
arm. These are initialized comparisons, not natural progression balance.

Columns below are **0 / 2 / 4 pieces without F11 powers**. All 36 encounters finish
with zero deaths/potions. Duration is 12 simulation seconds per arm. Incoming damage
is **9.495** in every Knight arm and zero elsewhere.

| Class | Damage dealt | Resource spent | Intended mechanic measured |
| --- | --- | --- | --- |
| Summoner | 2810.645 / 2810.645 / 2872.370 | 54 / 48.6 / 48.6 Mana | Minion damage 1237.5 / 1237.5 / 1299.225; peak attack speed .9 / .9 / 1.08; nine Focus/Regroup orders each; two timed Set activations at four pieces |
| Knight | 984.750 / 984.750 / 984.750 | 90 / 82.8 / 82.8 Resolve | Two guarded hits each; Guard active 1.2s each; Sanctuary active 2.5 / 2.5 / 3.5s; one Set opportunity |
| Barbarian | 2135.250 / 2135.250 / 2157.188 | 120 / 114 / 114 Fury | Capped generation 105 / 101 / 101; Berserk active 3 / 3 / 4s; three Heavy Swings and two Slams each; two calm prime grants at four pieces |
| Assassin | 877.500 / 877.500 / 877.500 | 72 / 68 / 68 Energy | Two Marks prepared/matured/consumed, zero expired; two Steps each; four-piece arm refunds 2s of Step cooldown for each consumed Mark |

Capped ordinary tick recovery is 54/48.6/48.6 Mana, 34.5 Resolve each, zero Fury,
and 72/68/68 Energy. Knight guarded Resolve rewards encounter full capacity, so
stored generation is zero despite two qualifying prevented-hit outcomes. The policy
does not spend every extra mobility opportunity or challenge minion durability.
Full per-power resource, command, Mark, Guard, minion, state, rejection and outcome
facts remain in the controlled-comparison receipt. Raw damage need not increase for
a Set whose intended benefit is efficiency or timing.

## Validation and retained retries

Final complete suite after final relevant source change:

`.venv/bin/python -m tools.run_tests --workers 4 --output build/validation/batch-f12/full-suite-final-source`

**3,132 passed**, zero failures/errors/skips; every collected case executed once.
Two earlier complete runs passed **3,128** before four tooltip-fit cases were added.
Final Set/F11/F12 focused check: **254 passed**, including **57 F12 cases**; earlier
stash/protection/preset regression subset: **507 passed** before tooltip coverage.

Final maintained validation independently passes all eleven tools: **47 headless
flows** (25 campaigns, three mobility parity, ten natural economy, nine Set/economy),
**51** public-runtime examples, **23** current-schema save layouts, **15** build
fixtures, **112** skills × ten ranks, **50** affixes/**33** powers, nine Set definitions,
both generated API references, canonical/bundled examples, controls and required
license resources. Expanded Set/economy fixtures use unchanged tick/runtime budgets,
ordinary Rare gear for the later classes, and boosted Set probability with natural
piece choice; they are not natural drop-rate or 1→40 balance evidence.

Exact read-only archived-HEAD comparison confirms all **five legacy Set definitions**
and **15 legacy combat dictionaries** unchanged. All **12 F11 measurement dictionaries**
match the pre-edit baseline exactly. No combat goldens were rewritten.

Retained initial failures and corrections:

- F12 focused setup: **37 passed / 8 failed** from repeated-seed duplicate item IDs
  and an assumed equipment persistence callback that does not exist. Distinct fixture
  seeds and the real full-inventory rejection path corrected it: **45 passed**.
- Archived comparison initially imported API_VERSION from the wrong module;
  corrected to the actual `scriptfall.api_version`, then exact comparisons passed.
- Initial Set/economy run exposed the five-class-only benchmark helper. New ordinary
  Rare fixtures corrected that; its next run exposed full inventory preventing
  unequip. Selling an earned surplus copy while retaining the chosen four pieces
  corrected it; all nine flows passed, then passed again in final maintained runs.
- Isolated controls check lacked its cwd-relative bundled resource path. Unchanged
  repository-root retry passed; final isolated checks include the read-only src path.
- First compact-tooltip check: **252 passed / 2 failed** on measured line width.
  Shorter factual descriptions corrected it: **254 passed**; no width was widened.

No assertions were weakened, skips added, or runtime/tick budgets widened. Original
failures, all retries and final receipts remain under ignored
`build/validation/batch-f12/`, including `maintained-final/`, legacy exact receipts,
`measurements-final.json`, and the full-suite worker XML/completeness summary.

## Native/frozen status and limits

Native/frozen acceptance remains **pending**. No unchanged desktop/display blocker
was reprobed, and no prior integration candidate was rebuilt or overwritten. The
existing older candidate contains neither F11 nor F12 and cannot certify them.
The font-width check is automated layout evidence, not interactive acceptance.

Focused real-desktop checklist, using disposable user data:

1. Inspect the four Set tooltips, class requirements, counts and active/locked tiers.
2. Equip 2/3/4 pieces and exercise each command/timing opportunity with and without
   either dedicated Legendary power.
3. Remove a piece and confirm immediate pending-effect deactivation; verify finite
   already-cast windows expire. Repeat on a separately prepared F12 frozen candidate.

Drop frequency, long-run build viability, practical timing/mobility choices, human
readability across fonts and packaged behavior remain acceptance/balance limitations.
Git and release operations remain manual. Work stops after F12.
