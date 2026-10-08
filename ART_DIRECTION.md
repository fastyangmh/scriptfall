# Scriptfall pixel-art direction

Readability first, then consistency, animation and asset quantity. Scriptfall uses
its own modest top-down dark-fantasy artwork, generated offline from original
pixel drawing instructions. No external game art or audio samples are included.
The assets are CC0; see `src/scriptfall/assets/LICENSE.md`.

## Resolution and scaling

Gameplay renders at **480×270**, with a **360×210** world viewport, a 120-pixel
sidebar and 60-pixel HUD. Its default window is 960×540. `--scale 1|2|3` and F3
select integer gameplay scaling; fullscreen uses the largest fitting integer
scale, centered with letterboxing. Below logical size the canvas is cropped.

The detached Programming Window defaults to **960×640** and has a **480×320**
minimum. It draws editor, console and tabs directly into its independently
resizable native surface; it does not expand or rescale the game canvas. Keep
text readable at native window size. The embedded fallback alone uses a 640×400
combined logical canvas when programming is expanded.

`pygame.transform.scale`, never smoothscale, performs gameplay scaling. World and
camera positions are rounded only in presentation; simulation coordinates remain
floating point. Gameplay pointer input uses the inverse of the exact letterbox
transform, including the camera offset; detached coding uses its own window
coordinates. HUD text remains outside camera shake.

## Palette and silhouettes

Shared near-black outlines and subdued backgrounds support brighter characters,
bone/metal highlights, teal player cues and restrained gold UI accents.
Ashen Catacombs uses blue-gray stone and pale bones. Infernal Crypt uses warm
charcoal, rust stone and ember accents. Decorations are nonblocking artwork.
Unknown tiles stay near-black. Wall seams and a strong door silhouette identify
collision; wall artwork never defines collision.

Nine class entries cover Warrior, Ranger, Mage, Rogue, Martial Artist, Summoner,
Knight, Barbarian and Assassin; silhouettes and motion should remain readable at native pixel size. Skeletons use pale skulls, robe casters use hoods/staves, demons use
horns, Hellhounds use a horizontal silhouette, and bosses use larger crowned
sprites. These are small original placeholders, not final production artwork.

## Asset layout and naming

Assets live inside the installable package at `src/scriptfall/assets/`:

- `characters/`: nine playable-class atlases, including the four later cores.
- `monsters/`: sixteen non-boss definitions, with shared placeholder atlases;
  Crypt Mauler/Ember Cantor and later tactical archetypes reuse existing art families.
- `bosses/`: grave_warden, ash_tyrant atlases.
- `tiles/`: theme_floor_N / theme_wall_N, doors, chests, shrines, portals.
- `items/`: item_TYPE icons.
- `effects/`: arrow, fireball, cold and enemy_fire sprites.
- `ui/`: icon_SKILL sprites and shared/fallback icons for the skill roster.
- `audio/`: short synthesized SFX and four placeholder ambient loops.
- `manifest.json`: paths, dimensions, states, directions, clip timing and sounds.

Rebuild with `.venv/bin/python tools/generate_assets.py`. Generation does not run
in the game. Assets caches decoded images, cropped animation frames and sounds.
Missing manifests, keys or files raise `AssetError` with an actionable name/path.
The domain/headless runner never loads graphical or audio assets.

## Animation conventions

Normal actors use 16×24 frames; bosses use 24×32 frames. Feet anchor at world
position; sprite bodies extend upward. Atlases have eight state rows: idle,
walk, attack, cast, hit, death, dash and charge. Each row has down/up/left/right,
three frames each. Idle runs at 6 fps; other clips at 10 fps. Idle/walk loop;
other clips clamp to their final frame. Walking is observed displacement; events
select attacks/casts/hits, and death events retain bounded corpses for 45 ticks.
Animation timing never gates a cast, hit, movement or death.

## VFX conventions

Visuals represent already authoritative facts. Arrows have shaft/tip geometry;
fire/cold bolts have a compact flame/pulse silhouette; lightning has angular
links. Slash uses a short facing arc, Whirlwind a rotating ring, Charge/Dash
trails, War Cry a warm pulse, Multishot a spread, Rain impact arrows, Fireball a
bolt/explosion, Frost Nova a cold ring, Teleport two bursts, Chain Lightning links.
Gold secondary strikes identify actual Legendary damage events. Cast powers and
active status timers show buffs/chain extensions without predicting damage.

Elite modifiers use large enough shapes to read: speed lines, shield outline,
pink drain/aura, fire triangles, frost ticks and violet teleport rings. Elite
names retain modifier names. Boss ground warnings use a circle, filling progress,
a cross and BLAST label; Grave Warden summons use an event-driven casting pulse.

Damage text floats upward; critical hits add `!` and gold. Healing uses green `+`.
Impacts use short bounded pixel bursts. Effects freeze on paused simulation ticks,
expire by tick age, and cap at 128; corpses cap at 32 and notices at three. No
presentation RNG touches the simulation. Floor variation is a coordinate hash.

## UI and comfort

Nine gear slots show empty/occupied/selected states. C compares candidate and
current item with the exact shared final-stat calculation; J/K choose ring slots.
There is no item score or forecast of Legendary procs. Stats are grouped into
Core, Offense, Defense and Utility; percentages are formatted as percentages.
Ground labels use three vertical lanes; Tab hides labels but retains markers.

F4 opens/focuses the Programming Window; F10 selects API and backtick selects Console. Clicking the game or a
coding panel chooses keyboard ownership. Ctrl+S saves code only in editor focus;
outside coding focus it saves the character. The editor has adaptive visible rows,
scrolling and a fixed monospace font. Stdout, errors, combat and system output have
separate colors; F12 switches logs/events. Compact errors retain filename, line,
exception and message; the full traceback remains in the scrollable console.

F3 changes master/music/effects/UI volume, shake, damage text, reduced flashes,
camera smoothing and integer window/UI scale. Changes persist in existing SQLite
settings rows, with defaults for old saves and no schema migration. Reduced flashes
omit hit flashes/pixel bursts and shake; hazards remain visible. Audio is optional;
`--no-audio` never initializes the mixer, and unavailable audio devices degrade to
silent play. Ambient loops are simple placeholders, not a completed soundtrack.
