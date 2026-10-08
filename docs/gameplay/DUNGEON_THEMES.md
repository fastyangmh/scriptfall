# Dungeon themes and spawn composition

All themes use the same seeded rejected-room/L-corridor generator, four-neighbor
navigation, ordinary openable doors and existing enemy/object placement. Select
an unlocked ID through `world.enter_dungeon(theme=...)`, the town theme control,
or the existing challenge entry command. The public theme catalog includes all
four IDs; map observations still include only discovered terrain and content.

| Stable ID | Name | Unlock | Default rooms | Room width/height | Connections | Art family / boss |
| --- | --- | --- | --- | --- | --- | --- |
| `ashen_catacombs` | Ashen Catacombs | 1 | 8–10 | 6–9 tiles | Placement-order chain | Catacombs / Grave Warden |
| `infernal_crypt` | Infernal Crypt | 10 | 8–10 | 6–9 tiles | Placement-order chain | Infernal / Ash Tyrant |
| `winding_ossuary` | Winding Ossuary | 10 | 10–12 | 6–7 tiles | Nearest-earlier-room tree + 1 extra link | Catacombs / Grave Warden |
| `ember_halls` | Ember Halls | 10 | 7–9 | 9–11 tiles | Nearest-earlier-room tree + 4 extra links | Infernal / Ash Tyrant |

Winding Ossuary has more small rooms with narrow connections and side branches.
Ember Halls has larger open rooms and more short alternative connections. Both
retain the existing one-tile corridors, entity clearance and two-tile room spacing.
Nearest connections use Manhattan distance, then room IDs; extra links choose
shortest unused pairs in stable distance/ID order. L-shaped carving can merge
links, so a planned extra link does not guarantee a physically independent loop.
Room generation imposes no dead-end quota.

Default maps remain 64×48 at 16 units/tile. Themes replace only the four default
room constraints. An explicit host fixture with changed room constraints retains
its own constraints; dimensions, tile size, objective override and placement
attempt bound are always retained. Existing configuration validation sets minimum
room count 4, minimum room size 5, tile size 12 and dimensions at least maximum
room size + 4. There is no hard maximum map size.

Room placement makes at most `DungeonConfig.attempts` proposals (default 2,000),
accepts at most the desired room count and permits fewer than desired if the
minimum fits. It raises the existing clear error if fewer than minimum fit. There
is no whole-map regeneration/retry policy. Each accepted room connects to the
existing component before extra links; mandatory locations need no relocation.
The generator uses the existing A* room-center checks to choose the farthest boss
room; navigation validates reachable destinations against current known geometry.

Geometry owns `Random(seed ^ 0xA11CE)`. Selecting a profile
changes its room draws and subsequent corridor orientation draws in this stream;
theme geometry uses that stream. Same seed/theme/tier/objective
configuration repeats topology and placements exactly. Monster substitutions are described below. Population,
levels, affixes, encounter composition, density, challenges, events and objectives
retain their separate seeded streams; combat/loot RNG is unaffected by generation.

All profiles support [Boss Hunt, Purge and Seal Breaker](DUNGEON_OBJECTIVES.md)
with unchanged 60/25/15 selection, completion and initial-hostile accounting.
Default maps place three seals in separate ordinary rooms; they avoid occupied
cells and remain hidden by fog. [Events and optional encounters](DUNGEON_EVENTS.md)
use existing legal interior-room placement and remain optional. Ossuary uses the
Catacombs monster pool and optional compositions; Halls uses Infernal equivalents.
Before tactical substitutions, Winding Ossuary and Ember Halls cycle their
five-member pools; Ashen Catacombs and Infernal Crypt use their tier-gated paired
encounter catalogs.

Navigation uses deterministic A* ordering, a .25-second retry for unchanged
failed searches, route cleanup and bounded entity state. Enemies and Guard/Spirit use the same routes and
collision sweeps. Evade remains optional positioning, never a required way
across geometry. Ground hazards, protection/pursuit windows and boss phases retain
existing placement and combat rules; warnings do not change topology.

Ossuary reuses the Catacombs tile/ambience family and Halls reuses Infernal.
They differ in layout rather than having bespoke artwork. Registry color
metadata is not itself a rendered palette.

Theme IDs in run history are validated through the theme registry. Active
dungeon maps, objectives and AI are transient; loading restores the character
in town without resuming a run.

## Tactical encounter substitutions

The five-member pools and paired encounters are generated first. After
existing density placement, `Random(seed ^ 0xF180 ^ (tier << 16))` makes one draw
out of ten per eligible nonintroductory ordinary room. On a selected ticket it
replaces one uniformly chosen original encounter slot, including an Elite slot when present.
Density additions remain unchanged and are excluded from replacement choices.
Skirmisher tickets exclude slots carrying the teleporting affix.
Rooms containing Crypt Mauler or Ember Cantor are retained verbatim. At most one
tactical archetype appears per eligible room alongside its ordinary roster.
No enemy is added; positions, counts, levels, affixes, boss, objects, objective
selection and every existing generation RNG stream are preserved.

| Theme | Skirmisher tickets | Brute tickets | Hexer tickets | Keeper tickets | Retain room tickets |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ashen Catacombs | 1 | 1 | 1 | 1 | 6 |
| Infernal Crypt | 1 | 1 | 2 | 1 | 5 |
| Winding Ossuary | 2 | 1 | 1 | 2 | 4 |
| Ember Halls | 1 | 2 | 2 | 1 | 4 |

Weights apply at every available tier. The first ordinary room is excluded.
These are room substitution probabilities, not percentages of all monsters;
special-room exclusions and room sizes affect observed frequencies. All four
are accessible in every theme. Ossuary favors spacing/support, while Halls
favors warned melee/ground pressure. Substitution leaves geometry, positions and roster count intact. Changed monster
roles can change subsequent combat outcomes and reward RNG consumption.
