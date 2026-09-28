# MVP-8 implementation report

MVP-8 adds presentation polish around the existing Scriptfall simulation. It does
not add classes, dungeon themes, gameplay systems, balance changes or scripting
runtime controls. MVP-9 has not begun.

## 1. Audit and validation

Before implementation, README.md, ARCHITECTURE.md, ROADMAP.md, MVP6_REPORT.md and
MVP7_REPORT.md were read. Renderer, player/monster rendering, skills, camera,
tiles, gear, input, editor, console, events and preference persistence were
inspected. The baseline passed **387 tests in 742.17 seconds**.

Baseline native Cocoa smoke passed both themes (120 frames each) and programming
(165 frames), including inventory/equipment, save/reload, errors and exactly one
paused step. Captures were visually inspected before changes.

Simulation owns collision, positions, combat, cooldowns, resources, effects,
loot, progression, generation, discovery and boss outcomes. Presentation owns
sprites, animation state/timing, VFX, audio, camera transforms and UI layout.
The boundary remains Simulation → immutable snapshots/events → presentation.

The first expanded full run passed **427 tests in 750.11 seconds**. The final
suite contains **431 tests** (387 regressions + 44 presentation cases). Final
**full run passed in 748.67 seconds**. A final 148-case focused combat/build/UI
check also passed after refining conditional-buff observation; no gameplay rule
changed. Focused presentation and
programming checks pass, including subsequent console layout/number stacking
refinements. Compileall and whitespace checks pass. The generated API reference
is unchanged and matches live catalog output exactly.

## 2. Rendering architecture

`ui/presentation.py` is a read-only consumer of detached snapshots and the existing
structured EventBuffer. It owns tick-based camera, actor visual state, bounded
VFX/corpses/notices and optional audio. `ui/world.py` draws those views with cached
sprites. `ui/display.py` owns integer scaling, centered letterboxing and inverse
pointer mapping; rendering and aiming/clicks use the same camera offset.

Gameplay canvas is **480×270**, world viewport **360×210**. Coding expands to
**640×400**. Default windows are **960×540 / 1280×800**, using nearest-neighbor
integer scaling. Resizable and desktop fullscreen modes preserve that transform.
Only rendered coordinates are rounded; simulation positions remain floats.
Smoothing is optional and follows simulation ticks; shake is at most a pixel
horizontally and does not move the HUD. Camera clamps to map bounds.

The initial 640×480 coding canvas forced an OS resize on this laptop and dropped
to 1× scale. Native inspection prompted the 640×400 revision, adaptive editor/
console rows and bounded console wrapping. Coding now fits this display at 2×.
The inventory lifecycle overlay was also removed after capture inspection.

## 3. Assets and animation architecture

**69 PNG files**, **16 WAV files**, a manifest and CC0 provenance/license file are
packaged under `src/scriptfall/assets/`. They are original offline-generated
placeholders, rebuilt with `tools/generate_assets.py`; no external art/samples,
runtime art generation or downloaded copyrighted assets are used.

`ui/assets.py` caches decoded images, animation frames and sounds. Missing asset
keys/files/manifests identify the asset/path in AssetError. Asset package-data
configuration includes sprites, audio, metadata and license in distributions.
No domain/headless import loads images or initializes SDL/audio.

Reusable AnimationClip frame selection uses FPS/loop metadata. Actors have three
frames in each of four directions (down/up/left/right) across idle, walk, attack,
cast, hit, death, dash and charge rows. Normal sprites are 16×24, bosses 24×32.
ActorAnimation responds to observed displacement and facts, holds brief reactions,
and anchors at the feet. Death corpses fade and expire after 45 simulation ticks.
Both bosses have larger sprites, attack/cast/hit/death states and encounter bars.
Animation never gates attack timing, movement or damage.

## 4. Projectiles, skill and Legendary feedback

All projectiles are **presentation-only**: gameplay still resolves instant hits.
There are no projectile collision entities or damage callbacks. Ranger arrows,
Fireball, ranged monster arrows/cold/fire bolts and Ash Tyrant fire are visible;
Chain Lightning uses linked angular arcs. Arrow shaft/tip geometry, flame shapes,
cold diamond pulses and lightning links distinguish attacks beyond color.

| Class | Skill feedback |
| --- | --- |
| Warrior | Slash facing arc; Whirlwind rotating ring; Charge trail; War Cry warm pulse |
| Ranger | Basic Shot arrow; Multishot spread; Dash afterimages; Rain of Arrows impact circle/arrows |
| Mage | Fireball bolt/explosion; Frost Nova ring/crystal ticks; Teleport departure/arrival bursts; Chain Lightning links |

Two additive facts use the existing bounded EventBuffer, not another event bus:
`skill_cast` records validated successful origin/destination/known aim/hits and
triggered powers; `boss_ability` records a visible boss's summon/ground warning.
Rejected casts emit no success fact. Lethal shots retain their pre-hit known aim.
Conditional buffs/refunds appear only when activated, not merely because gear is
equipped. Extra-hit powers remain identified by actual damage facts.

Echoing Blades gets a gold secondary ring, Twin Flame a secondary explosion,
Storm of Arrows secondary rain, and Splitting Arrows secondary target impact.
Chain Reaction links the extra known target. Other activated powers reuse gold
badges, ordinary effect timers and existing skill trails/pulses. Iron Fortress
is visible as an active status. No separate per-power renderer exists.

Damage numbers float, with gold `!` for critical hits and green `+` for healing.
Same-tick hits on one target stack instead of sharing the same origin. Brief hit
flashes, pixel bursts, event sounds and subtle shake provide impact feedback.
Reduced flashes and damage-text/shake toggles are available.

## 5. Dungeon and elite visuals

Ashen Catacombs has cool gray stone, brick seams, cracks/bones/debris. Infernal
Crypt uses warm charcoal/rust stone and ember accents. Four floor/wall variants
per theme use coordinate hashing, without gameplay RNG or collision changes.
Shared procedural geometry and discovery rules remain unchanged.

Doors/chests have closed/open sprites with an opening pulse. Healing shrines use
a green cross/crystal; Power shrines use a warm crystal; spent shrines dim. Locked
portals are dim, active portals pulse. Nonblocking debris is baked into floor art.

All six elite modifiers have named/color/shape cues: Fast speed lines, Armored
shield, Vampiric pink aura/drain link, Fire Enchanted flames, Frozen frost ticks,
Teleporting violet rings/flashes. Combined names remain visible above elites.
Boss UI has name/health and BLAST state; ground warnings retain radius/progress,
cross and label. Grave Warden's actual summons trigger a casting pulse. Minimap
shows discovered terrain and known doors/chests/shrines/portals/player only.

## 6. UI/UX and programming integration

Health/resource bars, four icon cards, bindings, costs/cooldowns/lock state, XP,
active status timers and notices replace the old crowded text HUD. Ground loot
has item-type icons, rarity markers and three separated vertical label lanes.
Tab toggles labels without removing markers.

Inventory retains scrolling/selection, all nine gear slots and equip/drop/
unequip/ring commands. C switches to current/candidate comparison; J/K chooses
a comparison ring slot. Data uses the exact shared `compare_item` final-stat
calculation, including current effects. No universal score or proc forecast exists.
Stats are grouped Core/Offense/Defense/Utility, with readable percentages and
all equipped powers across two columns. Item details retain base, level, rarity,
all rolled affixes, totals and power description.

F4/editor, F10/reference and backtick/console remain toggles. Clicking the game
or code/reference chooses keyboard focus; visible panels do not permanently own
input. Entering coding focus stops manual movement, and held movement is blocked
in coding, inventory and settings. Editor row counts adapt to the panel. Stdout,
errors, combat and system output use colors; F12 switches logs/events. Compact
errors retain filename/line/exception/message; full tracebacks remain scrollable.

F7/F8 still pause/step exactly one simulation tick. VFX, camera and animation use
tick time and freeze on pause. Script F6/F9 lifecycle remains separate. Public
API names/signatures, manual/Python command equivalence, runtime budgets and
trusted-code behavior are unchanged.

## 7. Audio and persisted comfort settings

Optional Audio consumes facts, without callbacks into gameplay. There are melee,
arrow/cast/explosion/critical/hurt/death/boss, selection/equip/pickup/menu hooks.
Master, music, effects and UI volume multiply independently. A reserved music
channel selects Town, Ashen, Infernal or boss placeholder loops; effect channels
and catch-up requests are bounded. Sound assets load once and mixer failure logs
silent fallback. `--no-audio` skips mixer initialization. Master mute stops effects
and silences music cleanly. Automated checks verify playback requests/channel
state, not subjective sound quality or a listener's assessment.

F3 exposes volumes, screen shake, damage text, reduced flashes, smoothing and
integer window/UI scale. Preferences persist through the existing SQLite settings
table. Old saves receive defaults; finite/ranged numbers and booleans are checked.
Schema remains **4**, and ordinary preference updates preserve comfort settings.
UI scale changes integer canvas/window scale, not individual font metrics.

## 8. Native graphical results and reproducible scenarios

`tools/visual_smoke.py` uses isolated valid level-10 saves, seed 123/Tier 1, actual
host input and public controllers. The equipped Legendary and inventory ring are
specified in the saved fixture; live gameplay state is never privately mutated.
The example is adjusted to use Charge/Dash/Teleport and wait six simulation seconds
at bosses so abilities can be inspected. There are **15 ordinary fixed ticks per
drawn frame**, with no damage/rule bypass. These timings are accelerated smoke
scenarios, not ordinary-speed human play sessions.

| Theme | Class | Frames | Simulation ticks | Result |
| --- | --- | ---: | ---: | --- |
| Ashen Catacombs | Warrior | 517 | 7,696 | Complete, Grave Warden ability/extra hit captured |
| Ashen Catacombs | Ranger | 530 | 7,891 | Complete, arrows/spread/rain captured |
| Ashen Catacombs | Mage | 538 | 8,011 | Complete, Fireball/Nova/lightning/Teleport/Twin Flame |
| Infernal Crypt | Warrior | 499 | 7,426 | Complete, Ash Tyrant warning captured |
| Infernal Crypt | Ranger | 1,114 | 16,651 | Complete, Ash Tyrant warning captured |
| Infernal Crypt | Mage | 1,119 | 16,726 | Complete, Ash Tyrant warning/Twin Flame captured |

All use native **Cocoa**, complete alive in town, observe boss/loot/equip/completion
facts, check settings restoration, save/run code and assert exactly one paused
step. Union of runs observes all twelve class skill facts. Captures for both
themes/classes, bosses, elites, comparisons, stats, settings, editor and combat
were visually inspected. A separate fullscreen/audio-disabled Mage/Infernal run also completes on Cocoa
at 1,119 frames / 16,726 ticks with zero audio playback requests. Its summary is
`docs/mvp8-fullscreen-results.json`. The offscreen `tools/elite_gallery.py` fixture
shows all six elite indicators from immutable views; it is explicitly an art
coverage fixture, not a gameplay campaign. A separate 165-frame native programming smoke exercises
stdout, NameError, SyntaxError, runaway protection, recovery and pause/step.
This is automated native-display testing with capture inspection, not a claim of
sustained human ergonomics/balance testing or subjective polish quality.

Reproduce Warrior Whirlwind/Charge, Ranger spread/rain, Mage Fireball/Nova,
Legendary extra hits, named elites, both bosses, drops/pickup/equip, level notices
and editor save/run with the native tool. Its event/tick/capture summary is saved
in `docs/mvp8-native-results.json`. For errors use F4 to enter/save/run
`def update(): raise NameError("visual check")`; F7 pauses and F8 steps. Existing
MVP-6 smoke is retained as a historical external harness, not a repository tool.

## 9. Deterministic/headless regression evidence

Explicit public `08_full_bot.py` runs, seed 123:

| Class | Result | Ticks | Final HP | Attack | Pickups / equips |
| --- | --- | ---: | ---: | ---: | --- |
| Warrior | Complete | 7,885 | 158 | 37 | 22 / 8 |
| Ranger | Complete | 7,111 | 127 | 42 | 21 / 9 |
| Mage | Complete | 7,549 | 98 | 42 | 18 / 6 |

An isolated temporary copy using the pre-MVP-8 staged simulation/AI files was
compared to the current implementation. **All three complete RunResults match
exactly**, including ticks, final stats/HP/XP, loot and text logs. Newly added
structured presentation facts are intentionally additional observations.

The full suite protects both themes/all classes across deterministic seeds,
all four Tier-3 Legendary controller examples, repeatable loot/power rolls,
persistence/migrations, budget/runaway protection and API contracts. New checks
prove rendering does not change snapshots or combat/loot RNG state, assets are
optional in a no-pygame domain process, and invalid audio/display drivers do not
prevent headless domain operation. Dummy-display host launches pass with audio
explicitly disabled and with an unavailable audio backend. Settings round trips,
master mute, label separation, focus routing, effects expiry and panel rendering
are covered without screenshot equality tests.

## 10. Performance, placeholders and known limitations

Renderer microbenchmark (dummy display, 300 measured draws after 50 warmups,
current snapshot, no simulation stepping/frame limit): **0.261 ms mean / 0.321 ms
p95** with no effects; **0.512 ms mean / 0.592 ms p95** at the 128-effect cap.
Fourteen decoded images and one cropped frame were cached for this small visible
room. This is a local microbenchmark, not a broad hardware/large-map guarantee.

Accelerated native frame means were roughly **18–23 ms**, including 15 simulation
ticks, autosaves, rendering and the 60-fps cap. They do not establish ordinary-play
FPS, because their simulation workload is 15×. Fonts/images are not created or
loaded every frame; animation/image/sound caches are finite. Effects/corpses/
notices/audio channels are bounded, expire and clear at map boundaries. Loot label
layout sorts once and uses independent lanes, avoiding pairwise collision solving.

All sprites are still small generated original placeholders, with shared body/
animation construction, three frames/state and limited boss distinction. Ambient
loops are basic synthesized drones; there is no finished soundtrack or professional
sound mix. Multishot/afterimages are indicative trajectories, not authoritative
hit locations. Instant damage may appear before a visual bolt finishes traveling.
Doors/chests switch sprites immediately and use a transient opening pulse rather
than a long authored opening clip. Debris is tile art, not a separate prop engine.

Dense loot beyond lane capacity keeps markers but suppresses excess visible
labels; long names/descriptions/nameplates can be shortened. Very small windows
crop at 1× rather than blur; fullscreen chooses the largest fitting integer scale,
while the scale preference controls windowed dimensions; prefer the documented minimum dimensions. Coding at
640×400 trades visible lines for crisp 2× presentation and scrolling. No mouse
slider settings, OS clipboard, autocomplete, character selector, cinematic UI,
new gameplay content or scripting isolation redesign was added.

Existing trusted-script limitations remain. Sustained human playtesting, listening,
comfort, balance and final art quality remain unclaimed. No MVP-9 scope is agreed;
possible later work is human feedback, asset/audio refinement or separately scoped
existing roadmap work. MVP-9 implementation has not begun.

## 11. Exact launch and verification commands

```sh
.venv/bin/python -m scriptfall
.venv/bin/python -m scriptfall --new --class warrior --auto
.venv/bin/python -m scriptfall --new --class ranger --auto
.venv/bin/python -m scriptfall --new --class mage --auto
.venv/bin/python -m scriptfall --editor --console --scale 2
.venv/bin/python -m scriptfall --fullscreen
.venv/bin/python -m scriptfall --no-audio
.venv/bin/python -m scriptfall --theme infernal_crypt
.venv/bin/python tools/visual_smoke.py --output /private/tmp/scriptfall-mvp8-smoke
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python tools/presentation_bench.py
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=unavailable .venv/bin/python -m scriptfall --training --no-audio --frames 3
.venv/bin/python -m pytest -q
.venv/bin/python -m pytest tests/test_presentation.py tests/test_programming_ui.py -q
.venv/bin/python -m scriptfall.scripting.runner --class warrior --seed 123 --script scripts/examples/08_full_bot.py
.venv/bin/python -m scriptfall.scripting.runner --class ranger --seed 123 --script scripts/examples/08_full_bot.py
.venv/bin/python -m scriptfall.scripting.runner --class mage --seed 123 --script scripts/examples/08_full_bot.py
.venv/bin/python -m pytest tests/test_builds.py -k 'public_all_classes or public_find_equip'
.venv/bin/python tools/generate_assets.py
.venv/bin/python tools/elite_gallery.py --output /private/tmp/scriptfall-mvp8-elites.png
.venv/bin/python tools/visual_smoke.py --class mage --theme infernal_crypt --fullscreen --no-audio --output /private/tmp/scriptfall-mvp8-fullscreen
```

Infernal Crypt manual entry still requires a continued level-10+ character. T
cycles themes; F enters. Use separate `--database` paths for independent manual
trials; the smoke tool always uses isolated temporary saves. F3 settings, I gear,
C comparison, J/K comparison ring, B stats, F4 code, F5 saved-file run, F6 script
pause/resume, F7 simulation pause, F8 step, F9 stop, F10 API and backtick/F12 console
remain the workflow. Existing `scripts/player.py` and prior staged work are retained.

## 12. Files added and changed

Relative to the pre-existing staged MVP-7 tree, **109 files are added** and
**16 files are changed**. Most additions are 87 small asset/provenance files.
No commit or staging change was made. The exact inventory follows.

### Changed files

- `ARCHITECTURE.md`
- `README.md`
- `ROADMAP.md`
- `SCRIPTING.md`
- `pyproject.toml`
- `src/scriptfall/application.py`
- `src/scriptfall/game/monsters/ai.py`
- `src/scriptfall/game/simulation.py`
- `src/scriptfall/persistence/mappers.py`
- `src/scriptfall/persistence/repositories.py`
- `src/scriptfall/ui/app.py`
- `src/scriptfall/ui/editor.py`
- `src/scriptfall/ui/items.py`
- `src/scriptfall/ui/programming.py`
- `src/scriptfall/ui/world.py`
- `tests/test_programming_ui.py`

### Added files

- `ART_DIRECTION.md`
- `MVP8_REPORT.md`
- `docs/mvp8-combat.png`
- `docs/mvp8-elite-cues.png`
- `docs/mvp8-fullscreen-results.json`
- `docs/mvp8-infernal-boss.png`
- `docs/mvp8-inventory-comparison.png`
- `docs/mvp8-legendary.png`
- `docs/mvp8-native-results.json`
- `docs/mvp8-programming.png`
- `docs/mvp8-script-error.png`
- `docs/mvp8-settings.png`
- `src/scriptfall/assets/LICENSE.md`
- `src/scriptfall/assets/audio/arrow.wav`
- `src/scriptfall/assets/audio/ashen_catacombs.wav`
- `src/scriptfall/assets/audio/boss.wav`
- `src/scriptfall/assets/audio/boss_music.wav`
- `src/scriptfall/assets/audio/cast.wav`
- `src/scriptfall/assets/audio/critical.wav`
- `src/scriptfall/assets/audio/death.wav`
- `src/scriptfall/assets/audio/equip.wav`
- `src/scriptfall/assets/audio/explosion.wav`
- `src/scriptfall/assets/audio/hurt.wav`
- `src/scriptfall/assets/audio/infernal_crypt.wav`
- `src/scriptfall/assets/audio/melee.wav`
- `src/scriptfall/assets/audio/menu.wav`
- `src/scriptfall/assets/audio/pickup.wav`
- `src/scriptfall/assets/audio/select.wav`
- `src/scriptfall/assets/audio/town.wav`
- `src/scriptfall/assets/bosses/ash_tyrant.png`
- `src/scriptfall/assets/bosses/grave_warden.png`
- `src/scriptfall/assets/characters/mage.png`
- `src/scriptfall/assets/characters/ranger.png`
- `src/scriptfall/assets/characters/warrior.png`
- `src/scriptfall/assets/effects/arrow.png`
- `src/scriptfall/assets/effects/cold.png`
- `src/scriptfall/assets/effects/enemy_fire.png`
- `src/scriptfall/assets/effects/fireball.png`
- `src/scriptfall/assets/items/item_amulet.png`
- `src/scriptfall/assets/items/item_axe.png`
- `src/scriptfall/assets/items/item_boots.png`
- `src/scriptfall/assets/items/item_bow.png`
- `src/scriptfall/assets/items/item_chest.png`
- `src/scriptfall/assets/items/item_focus.png`
- `src/scriptfall/assets/items/item_gloves.png`
- `src/scriptfall/assets/items/item_helmet.png`
- `src/scriptfall/assets/items/item_ring.png`
- `src/scriptfall/assets/items/item_shield.png`
- `src/scriptfall/assets/items/item_staff.png`
- `src/scriptfall/assets/items/item_sword.png`
- `src/scriptfall/assets/items/item_wand.png`
- `src/scriptfall/assets/manifest.json`
- `src/scriptfall/assets/monsters/bone_knight.png`
- `src/scriptfall/assets/monsters/cultist.png`
- `src/scriptfall/assets/monsters/fallen.png`
- `src/scriptfall/assets/monsters/hellhound.png`
- `src/scriptfall/assets/monsters/imp.png`
- `src/scriptfall/assets/monsters/pyromancer.png`
- `src/scriptfall/assets/monsters/skeleton.png`
- `src/scriptfall/assets/monsters/skeleton_archer.png`
- `src/scriptfall/assets/monsters/wraith.png`
- `src/scriptfall/assets/monsters/zombie.png`
- `src/scriptfall/assets/tiles/ashen_catacombs_floor_0.png`
- `src/scriptfall/assets/tiles/ashen_catacombs_floor_1.png`
- `src/scriptfall/assets/tiles/ashen_catacombs_floor_2.png`
- `src/scriptfall/assets/tiles/ashen_catacombs_floor_3.png`
- `src/scriptfall/assets/tiles/ashen_catacombs_wall_0.png`
- `src/scriptfall/assets/tiles/ashen_catacombs_wall_1.png`
- `src/scriptfall/assets/tiles/ashen_catacombs_wall_2.png`
- `src/scriptfall/assets/tiles/ashen_catacombs_wall_3.png`
- `src/scriptfall/assets/tiles/chest_closed.png`
- `src/scriptfall/assets/tiles/chest_open.png`
- `src/scriptfall/assets/tiles/door_closed.png`
- `src/scriptfall/assets/tiles/door_open.png`
- `src/scriptfall/assets/tiles/infernal_crypt_floor_0.png`
- `src/scriptfall/assets/tiles/infernal_crypt_floor_1.png`
- `src/scriptfall/assets/tiles/infernal_crypt_floor_2.png`
- `src/scriptfall/assets/tiles/infernal_crypt_floor_3.png`
- `src/scriptfall/assets/tiles/infernal_crypt_wall_0.png`
- `src/scriptfall/assets/tiles/infernal_crypt_wall_1.png`
- `src/scriptfall/assets/tiles/infernal_crypt_wall_2.png`
- `src/scriptfall/assets/tiles/infernal_crypt_wall_3.png`
- `src/scriptfall/assets/tiles/portal_active.png`
- `src/scriptfall/assets/tiles/portal_locked.png`
- `src/scriptfall/assets/tiles/shrine_healing.png`
- `src/scriptfall/assets/tiles/shrine_power.png`
- `src/scriptfall/assets/tiles/shrine_used.png`
- `src/scriptfall/assets/ui/icon_basic_shot.png`
- `src/scriptfall/assets/ui/icon_chain_lightning.png`
- `src/scriptfall/assets/ui/icon_charge.png`
- `src/scriptfall/assets/ui/icon_dash.png`
- `src/scriptfall/assets/ui/icon_fireball.png`
- `src/scriptfall/assets/ui/icon_frost_nova.png`
- `src/scriptfall/assets/ui/icon_multishot.png`
- `src/scriptfall/assets/ui/icon_rain_of_arrows.png`
- `src/scriptfall/assets/ui/icon_slash.png`
- `src/scriptfall/assets/ui/icon_teleport.png`
- `src/scriptfall/assets/ui/icon_war_cry.png`
- `src/scriptfall/assets/ui/icon_whirlwind.png`
- `src/scriptfall/ui/assets.py`
- `src/scriptfall/ui/audio.py`
- `src/scriptfall/ui/display.py`
- `src/scriptfall/ui/presentation.py`
- `src/scriptfall/ui/settings.py`
- `tests/test_presentation.py`
- `tools/elite_gallery.py`
- `tools/generate_assets.py`
- `tools/presentation_bench.py`
- `tools/visual_smoke.py`
