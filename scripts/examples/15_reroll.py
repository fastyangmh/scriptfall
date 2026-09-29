"""Teach a specific stat preference, not a universal crafting policy."""
from scriptfall import player, world
attempted = set()


def update():
    if not world.in_town():
        return
    smith = next(n for n in world.town_npcs() if n.role == 'blacksmith')
    if world.distance(player.position, smith.position) > smith.interaction_range:
        player.move_to(*smith.position)
        return
    for item in player.inventory():
        if item.id in attempted or not item.affixes:
            continue
        slot = item.reroll_slot if item.reroll_slot is not None else 0
        options = player.reroll_options(item, slot)
        for candidate in options:
            if candidate.affix.stat == 'critical_chance' and all(
                    player.materials()[m] >= q for m, q in candidate.cost):
                print('Current:', item.affixes[slot], 'Candidate:', candidate.affix, 'Cost:', candidate.cost)
                player.reroll(item, slot, candidate.choice, sequence=candidate.sequence)
                attempted.add(item.id)
                return
