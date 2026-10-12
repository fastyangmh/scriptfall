# Scriptfall pixel-art direction

Readability first, then consistency, animation and asset quantity. Scriptfall uses
its own modest top-down dark-fantasy artwork, generated offline from original
pixel drawing instructions. No external game art or audio samples are included.
The assets are CC0; see `src/scriptfall/assets/LICENSE.md`.

## Resolution and scaling

The game window defaults to **1280×720**. `--scale 1|2|3` and the F3 **Window
size** preference select **640×360 / 1280×720 / 1920×1080**, using a 640×360 base.
Persisted scale values remain 1–3; they describe window-size choices, not the exact
number of output pixels per logical pixel. Changing sections or opening/hiding the
embedded editor never resizes the window. An explicit size/fullscreen preference
or the user resizing the window changes its physical dimensions.

Main gameplay uses a **1280×720** presentation canvas. The **360×210** pixel-art
scene is enlarged with nearest-neighbor scaling into **(16, 16, 936, 546)**.
HUD text is rendered directly at 16/18 pixels with antialiasing on the presentation
canvas; it is not enlarged from the legacy 12-pixel text. Essential object labels
are projected onto the enlarged scene and rendered separately at readable size.

The character workspace also uses a **1280×720** logical canvas. Its Overview
presents nine equipment slots, all grouped final
stats and four skill slots in parallel, with a shared scrolling detail area below.
Other character sections place their existing 480×270 management pane at **2×**
in a **960×540** rectangle starting at **(16, 88)**, beside a persistent summary.
The top-level section bar stays in the same place across all seven sections.

The detached Programming Window defaults to **960×640** and has a **480×320**
minimum. It draws editor, console and tabs directly into its independently
resizable native surface. The embedded fallback uses a **640×520** logical canvas
fitted inside the current game window, retaining its legacy gameplay-and-editor
layout rather than the main GameScreen layout. Neither route changes the world
coordinates or the 360×210 scene viewport.

`pygame.transform.scale`, never smoothscale, fits each complete logical canvas to
the available window while preserving aspect ratio. Fractional enlargement is
allowed: the main scene uses 2.6× scaling inside the default 1280×720 layout,
while the complete GameScreen canvas has a 1:1 fit at that window size.
Nearest-neighbor scaling keeps hard edges; fractional factors distribute original
pixels across adjacent output widths. Different aspect ratios use centered
letterboxing, and smaller windows downscale the complete canvas.

Rendering and hit testing share the exact output rectangle. Character content
clicks invert the fitted workspace transform, then its pane offset and 2× scale.
World and camera positions round only during presentation; simulation coordinates
remain floating point. Main gameplay pointer coordinates invert the window fit,
scene rectangle offset and 2.6× scene scaling before applying the camera offset.
Sidebar, bottom controls and letterboxing cannot become world coordinates.
Detached coding uses its own native coordinates. HUD text remains outside camera
shake.

Mouse 2/3 gameplay bindings also require a press inside the scene, including
interaction, pickup, potions and target/aim controls. A press on the sidebar,
lower HUD, embedded editor or letterboxing cannot trigger a world action.
Dragging that held button into the scene still requires a release and fresh
press; Mouse 1 keeps the displayed HUD buttons and pointer selection.

## Palette and silhouettes

Shared near-black outlines and subdued backgrounds support brighter characters,
bone/metal highlights, teal player cues and restrained gold UI accents.
Ashen Catacombs uses blue-gray stone and pale bones. Infernal Crypt uses warm
charcoal, rust stone and ember accents. Decorations are nonblocking artwork.
Unknown tiles stay near-black. Wall seams and a strong door silhouette identify
collision; wall artwork never defines collision.

Nine independent class atlases cover Warrior, Ranger, Mage, Rogue, Martial Artist,
Summoner, Knight, Barbarian and Assassin. Their silhouettes differ in all four
idle directions: Warrior shoulders, Ranger bow/quiver, Mage hat/staff, Rogue
hood/daggers, Martial Artist fists/wraps, Summoner bone headdress, Knight helmet
and kite shield, Barbarian axe/broad arms and Assassin mask/scarf. These are class
identity cues; artwork does not claim to preview the current equipment inventory.
Skeletons use pale skulls, robe casters use hoods/staves and demons use horns.
Hellhounds keep a horizontal quadruped profile facing left/right and distinct
front/rear views. Bosses retain larger crowned sprites. These are small original
pixel assets; final artistic polish still requires human review.

## Asset layout and naming

Assets live inside the installable package at `src/scriptfall/assets/`:

- `characters/`: nine independent playable-class atlases.
- `monsters/`: sixteen independent non-boss atlases. Crypt Mauler has a hammer,
  Ember Cantor a halo and flared robe, Bone Skirmisher a bow and scarf, Ossuary
  Brute broad ribs/fists, Cinder Hexer a forked staff and Crypt Keeper a tower shield.
- `bosses/`: grave_warden, ash_tyrant atlases.
- `tiles/`: theme_floor_N / theme_wall_N, doors, chests, shrines, portals.
- `items/`: item_TYPE icons.
- `ui/`: icon_SKILL sprites and shared/fallback icons for the skill roster.
- `audio/`: short synthesized SFX and four placeholder ambient loops.
- `manifest.json`: paths, dimensions, states, directions, clip timing and sounds.

Rebuild with `.venv/bin/python tools/generate_assets.py`. Generation does not run
in the game. Assets caches decoded images, cropped animation frames and sounds.
Missing manifests, keys or files raise `AssetError` with an actionable name/path.
The domain/headless runner never loads graphical or audio assets.

Identical placeholder tiles, item icons and skill icons retain their semantic
filenames so they can receive individual artwork without changing runtime keys.
Skill aliases in the manifest intentionally reuse existing files. Training
targets, minions, event markers and combat VFX are drawn
procedurally by the presentation layer.

## Animation conventions

Normal actors use 16×24 frames; bosses use 24×32 frames. Feet anchor at world
position; sprite bodies extend upward. Atlases have eight state rows: idle,
walk, attack, cast, hit, death, dash and charge. Each row has down/up/left/right,
three frames each. Idle runs at 6 fps; other clips at 10 fps. Idle/walk loop;
other clips clamp to their final frame. Walking is observed displacement; events
select attacks/casts/hits, and death events retain bounded corpses for 45 ticks.
Accepted directional casts turn the actor and facing VFX toward the event's
explicit direction. Targeted and positioned casts use their recorded aim;
self-centered casts preserve the actor's facing. Presentation never rewrites
the accepted command or its event payload.
Animation timing never gates a cast, hit, movement or death.

## VFX conventions

Visuals represent already authoritative facts and are drawn procedurally by the
presentation layer. Arrow, fire and cold attack feedback draws an immediate
origin-to-impact trace for the first six ticks, plus a shrinking impact ring.
These cues describe resolved hits; there is no travelling projectile or later
projectile collision. Lightning uses angular links. Slash uses a short facing
arc, Whirlwind a rotating ring, Charge/Dash trails, War Cry a warm pulse,
Multishot a spread of immediate traces, Rain impact arrows, Fireball an immediate
impact/explosion, Frost Nova a cold ring and Teleport two bursts.
Gold secondary strikes identify actual Legendary damage events. Cast powers and
active status timers show buffs/chain extensions without predicting damage.

Elite modifiers use large enough shapes to read: speed lines, shield outline,
pink drain/aura, fire triangles, frost ticks and violet teleport rings. Elite
names retain modifier names. Native scene labels retain tactical role and active
combat state names, including Warden arming/guard, Pursuer windup/rush, phase
changes, Chant/Haste and Keeper protection. Warden shield outlines, Pursuer
chevrons, phase rings and chant arcs remain visible if a crowded cluster prevents
placing every label. Ground hazards and active warnings have label priority over
role names; text stays clipped to the scene and avoids other spatial labels.
Ground loot placement reserves those world-label rectangles. The same placement
drives click targets. Dense stacks use overflow entries where a label fits;
keyboard inspection remains available even when warnings fill a lane. Draw item
connector lines behind all text so they cannot cross over
another label's lettering.
Boss ground warnings use a circle, filling progress, a cross and BLAST label;
Grave Warden summons use an event-driven casting pulse.

Damage text floats upward; critical hits add `!` and gold. Healing uses green `+`.
Impacts use short bounded pixel bursts. Effects freeze on paused simulation ticks,
expire by tick age, and cap at 128; corpses cap at 32 and notices at three. No
presentation RNG touches the simulation. Floor variation is a coordinate hash.
Scene transitions discard outgoing effects, actor reactions and combat sounds
using event order as well as tick age. A skill immediately followed by a portal
or retreat must not replay at old coordinates in the new scene. New-scene casts
remain visible; character-level notices can survive the transition. A voluntary
return says the run was abandoned without completion rewards, while actual death
retains its failure context and one death cue.

## UI and comfort

The Character workspace exposes Overview, Inventory, Skills, Attributes, Presets,
Paragon and Talents as one row of directly accessible sections. I opens Inventory;
B opens Skills. From another section, either shortcut selects its destination
without resuming world or Python; the same shortcut closes its own section.
Overview keeps equipment, stats and skill slots visible together;
selecting any row updates full details on that same page. Nine gear slots show
empty/occupied/selected states. C compares candidate and
current item with the exact shared final-stat calculation; J/K choose ring slots.
There is no item score or forecast of Legendary procs. Stats are grouped into
Core, Offense, Defense and Utility; percentages are formatted as percentages.
Ground labels use three vertical lanes; V hides labels but retains markers.
Live ground-item inspection uses Enter to pick up the selected item and
Shift+Enter to open or cycle inspection. Ctrl/Cmd/Alt-modified keys retain the
gameplay shortcut exclusion: they cannot pick up an item, change its inspection
selection or scroll, or close the inspector. Ordinary Esc closes inspection while
the world remains live.

F4 opens/focuses the Programming Window; F10 selects API and backtick selects Console. Clicking the game or a
coding panel chooses keyboard ownership. Ctrl+S saves code only in editor focus;
outside coding focus it saves the character. The editor has adaptive visible rows,
scrolling and a fixed monospace font. Stdout, errors, combat and system output have
separate colors; F12 opens Events. Compact errors retain filename, line,
exception and message; the full traceback remains in the scrollable console.

F3 changes master/music/effects/UI volume, shake, damage text, reduced flashes,
camera smoothing, window size and fullscreen. Changes persist in existing SQLite
settings rows, with defaults for old saves and no schema migration. Reduced flashes
omit hit flashes/pixel bursts and shake; hazards remain visible. Audio is optional;
`--no-audio` never initializes the mixer, and unavailable audio devices degrade to
silent play. A missing/corrupt clip is muted and logged once while valid clips
remain available. Mixer setup/playback failure disables audio for the host session.
Channel 0 belongs only to ambience; effects use a bounded pool of channels 1–15.
The per-update sound budget counts played cues, so unrelated simulation events
cannot suppress impact sounds. Melee and ranged skill cues follow the current
skill metadata across all classes. Ambient loops are simple placeholders, not a
completed soundtrack.

Management panels share outlined focus, inset pixel buttons and exact logical hit rectangles.
Tab/Shift+Tab traverses focus areas; [ / ] changes sections in Character and pages
in other owners. Search, naming and pending confirmations retain ownership and
block section changes until completed or cancelled. Selected controls carry
a text marker as well as color. Full skill, equipment and confirmation text is
wrapped and scrollable; HUD ellipses are summaries with full details in the Character workspace and World details.
Arrow movement is fixed. Combat uses a visible selected target; keyboard aim and
evade remain independent of the pointer. Pointer aiming is explicit with Shift+skill.

Programming chrome uses compact readable labels inside the content column.
Editor visible columns follow measured font/rectangle width; cursor movement and
Shift+wheel/horizontal wheel expose complete long lines and filenames.

The main scene carries only spatial information: necessary object labels, damage,
loot and target/aim markers. Fixed controls and status text stay outside it. The
right sidebar contains location/class/level, minimap, target/boss or town options,
and a wrapped status/objective region. Wheel scrolling over that region reveals
the complete status, effects, feedback and objective text while gameplay remains
live. M opens paused complete World details and the discovered map.

A strip below the scene holds interaction guidance; Gold and Python runtime state
sit to its right. HP/resource bars, four skill cards and distinct Potion/Evade
cards occupy the bottom. Measured wrapping, clipping and shared hit rectangles
keep neighboring controls separate; do not place fixed Evade, target-cycle or Gold
text over the scene.
