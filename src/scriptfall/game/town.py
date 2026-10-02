"""Static functional town services, shared by input and domain validation."""
from dataclasses import dataclass
from math import dist
from types import MappingProxyType
from scriptfall.game.inventory import ItemError

@dataclass(frozen=True)
class TownNPC:
    id: str
    display_name: str
    role: str
    cell: tuple[int, int]
    services: tuple[str, ...]
    interaction_range: int = 26

    @property
    def position(self):
        return (self.cell[0] * 16 + 8, self.cell[1] * 16 + 8)

NPCS = MappingProxyType({npc.id: npc for npc in (
    TownNPC('town:blacksmith', 'Blacksmith', 'blacksmith', (7, 6), ('forge', 'enhance')),
    TownNPC('town:merchant', 'General Merchant', 'merchant', (16, 6), ('merchant',)),
    TownNPC('town:stash', 'Character Stash', 'stash', (12, 6), ('stash',)),
    TownNPC('town:dummy', 'Training Dummy', 'training', (7, 10), ('training',)),
)})

def require_service(game, service):
    if game.world.kind != 'town' or game.player.hp <= 0:
        raise ItemError('service requires town and a living player')
    npc = next(n for n in NPCS.values() if service in n.services)
    terrain = game.world.terrain
    position = terrain.center(npc.cell)
    if dist((game.player.x, game.player.y), position) > npc.interaction_range:
        raise ItemError('approach ' + npc.display_name)
    if not terrain.line_clear(terrain.cell(game.player.x, game.player.y), npc.cell, game.world.closed_doors):
        raise ItemError('service blocked by geometry')
    return npc
