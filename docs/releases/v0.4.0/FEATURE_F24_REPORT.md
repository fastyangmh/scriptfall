# F24 Equipment Loadouts and Build Presets v2

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

2026-10-06 (Asia/Tokyo). F24 only; application 0.4.0, schema 16 and API 1.0
unchanged. No Git/release operation, original user-data write, candidate overwrite
or F25 work. F7 remains **E — unresolved**. Native/frozen acceptance is pending;
F24 is absent from the retained F22 candidate.

## Model, ownership and application

Verified the existing three-preset, stable UUID, character/class-owned model:
all learned ranks, four ordered skill slots and attributes; Paragon excluded.
F24 extends it with optional immutable `(slot, canonical item ID, display name)`
references for the actual nine equipment slots. `None` means Build only; an
empty tuple means captured equipment with every slot empty. Omitted slots in a
captured recipe are empty. No historical item rolls or hidden item copies exist.

Old presets retain exact IDs/names/recipes and remain Build only. No SQL migration
is needed: schema 13 already stores generic JSON in `payload_json`; schema 16's
layout is unchanged. The reader validates the optional `equipment` field, while
Build-only serialization retains the original four-key, version-1 payload. No
retroactive capture or required resave occurs.

Full apply resolves exact IDs only within the current character's equipped,
carried and stashed equipment. Bases are class-neutral under the existing equip
rules; slot and Set membership validation is reused, and effective Set/Legendary
powers remain class-qualified. Another character, ground drops and merchants
cannot supply a target. Missing/illegal/conflicting identities reject full apply;
there is no fuzzy match, recreation or silent subset application.

Final-state planning reserves incoming items first. Displaced items use carried
inventory, then stash, in fixed equipment-slot order and lowest free position.
Untouched storage positions survive. Full bags and ring cycles can exchange
items directly; impossible final storage rejects before mutation. Protection and
current rolls/enhancement stay attached to canonical items. Loot policy and
bulk-selection state are unaffected; none is captured or changed.

Pure preview separates build changes/reasons and exact equipment current/target
views, source/final locations, missing/invalid reasons, unequipped items, current
item comparisons, complete final stats and resulting Set thresholds. It never
transfers, saves, consumes RNG, refreshes effects or changes vitals/cooldowns.
Manual Presets uses **F3** during save/overwrite for Build only / Build + Equipment
and **F4** in apply preview for Full / Build only. Existing confirmations remain.
API save/overwrite adds `capture_equipment=False`; preview/apply adds
`mode="full"` or `"build_only"`. Full is the default; intentional Build only
ignores equipment. Immutable list views expose capture status; full preview is
the authoritative equipment-availability check.

One outer transaction installs build and final ownership, calculates stats with
normal absolute-vital clamping, and performs one authoritative save. Failure
restores ranks/slots/points/attributes, all item locations and positions, equipment
revision/modifiers, stats and exact vitals. Cooldowns, effects, minions and
unrelated pending-save revisions remain intact; existing save-retry diagnostics
still apply. Successful reconciliation uses normal class/F11/F12/F19 lifecycle
rules. Sources rebind without an equip proc or proximity-effect duration refresh.
Sets derive from final canonical pieces; duplicate Legendary powers activate once.
Current Paragon level/XP/allocations always survive; no swap heals or restores resource.

## Controlled and performance evidence

Authoritative receipt: `build/validation/batch-f24/measurements-verified.json`.
Six initialized level-40 A → B → A scenarios (18 applies): Warrior, Mage,
Summoner, Knight, Barbarian, Assassin. A uses a ranked passive, nine attribute
investments, four class Set pieces and two exact Legendary rings with one effective
power. B uses its ranked F19 active, thirteen different attribute investments and
nine ordinary items including all six F20 bases, with no Set bonuses or powers.
Both carried and stashed targets participate. Every switch matches the intended
skills/attributes/equipment/stats, final Set/power state and item conservation.
HP/resource remain 19/2; cooldowns remain 7.5s; Paragon remains level 3, XP 123 and
its exact three investments. Temporary combat windows need not reproduce.

Full inventory/stash (30/60) timing medians: preview **0.04331 ms**, missing preview
**0.03423 ms**, two in-memory switches **0.24050 ms** (100 samples each), two
switches including two SQLite saves **16.86665 ms** (20 samples). Durable evidence
also closes the writer and verifies ownership with an independent reader. These
are local initialized timings, not native UI latency or progression balance.

## Validation and retained corrections

Added **88** focused F24 cases; final F24 check **88 passed**, expanded integration
check **720 passed**. Coverage includes old/default payloads, empty/full capture,
all 26 bases, exact identities/current enhancement/protection, three legal source
locations with gaps, missing items, illegal slot/membership/ownership/version,
full/near-full/impossible capacities, zero-storage cycles, one-save rollback,
pending-save preservation, Set/Legendary/F19/Paragon state, dependent minions,
immutable API/modes and headless UI rendering. Nine independent-process restores
cover Build only, equipped/carried/stashed, missing, enhanced/rerolled, Set and
Legendary references.

Final complete maintained suite: **4,464 passed** in **51.58710s**, four workers,
zero failures/errors/skips, every collected case once (`full-verified/summary.json`);
prior F23 count verified as 4,376. All **20 maintained
validators passed**: headless campaigns/economy/Set flows, 51 runtime examples,
23 save layouts, catalogs/ranks/builds, generated docs/controls, F11/F12 fixtures,
F19 (135/135 completed, zero deaths) and F20 item/economy measurements. Historical
63 combat, 36 layout/currency and ten navigation receipts match exactly. No
assertion, skip, golden or runtime budget was weakened.

All logs remain under `build/validation/batch-f24/`. Initial controls: 246 passed,
one failed because generated controls omitted F3/F4; regenerated, combined check
321 passed. Expanded lifecycle: 713 passed/seven failed (six fixture lookups used
class-keyed F19 metadata as skill IDs; one reversed effect duration/remaining).
Next retry: 719 passed/one failed because that fixture omitted required movement
multiplier; corrected integration: 720 passed. Final receipt review found B's
unspecified occupied ring slot left one A ring equipped; explicit ring destinations
and equip-success/zero-power assertions corrected it. Final F24 check passes all
88. Earlier measurement receipts are retained as superseded; no production rule
was changed to accommodate a fixture. The first complete suite passed 4,464;
the final complete rerun also passed 4,464 and verifies the corrected switching
fixture (`full-verified/`, 51.58710s versus first-run 53.90503s).

## Native/frozen checklist

No unchanged desktop blocker was reprobed and no candidate was overwritten.
Owner checks in source and a future manually built F24 candidate: save both capture
modes; read/scroll comparisons and missing warnings; apply stash-backed Full and
intentional Build only; perform A → B → A with Set/Legendary/Paragon/vitals checks;
restart and verify persistence. The panel retains seven visible detail lines,
keyboard toggles and scrolling; native focus, readability and frozen persistence
remain unaccepted. Implementation stops at F24.
