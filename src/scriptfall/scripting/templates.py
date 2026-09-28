"""Small opt-in learning templates. Existing files are never replaced on startup."""
from pathlib import Path

STARTER = '''from scriptfall import player, world


def update():
    enemy = world.nearest_enemy()
    if enemy:
        player.attack(enemy)
'''

TEMPLATES = {
    'Empty': 'def update():\n    pass\n',
    'Basic Combat': STARTER,
    'Loot Hunter': '''from scriptfall import player, world


def update():
    item = world.nearest_item()
    if item:
        if world.distance(player.position, item) <= player.pickup_range:
            player.pickup(item)
        else:
            player.move_to(*item.position)
''',
    'Dungeon Explorer': '''from scriptfall import player, world


def update():
    # Exploration stops when enemies are visible. Add your combat policy!
    door = world.nearest_door()
    if door and door.state == "closed" and world.can_interact(door):
        player.interact(door)
    elif world.in_dungeon():
        player.explore()
''',
}


def ensure_starter(path: Path) -> bool:
    """Exclusive creation protects existing code, including a concurrent writer."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open('x', encoding='utf-8') as file:
            file.write(STARTER)
    except FileExistsError:
        return False
    return True
