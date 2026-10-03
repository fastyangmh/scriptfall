"""Inspect stash; optionally transfer one explicitly chosen ID once in town."""
from scriptfall import player, world

# Inspect player.inventory() / player.stash() in the Programming Window first.
ITEM_ID = None  # Set a stable item ID; leaving None only permits inspection.
ACTION = 'deposit'  # Or 'withdraw'; never selects equipment on your behalf.
requested = False


def update():
    global requested
    stored, capacity = player.stash(), player.stash_capacity
    if ITEM_ID is None or requested or not world.in_town() or player.hp <= 0:
        return
    chest = next(n for n in world.town_npcs() if 'stash' in n.services)
    if world.distance(player.position, chest.position) > chest.interaction_range:
        player.move_to(*chest.position)
        return
    if ACTION == 'deposit':
        player.deposit(ITEM_ID)
    elif ACTION == 'withdraw':
        player.withdraw(ITEM_ID)
    requested = True  # Inspect events for success/rejection; no bulk loop or retry.
