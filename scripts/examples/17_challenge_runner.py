"""Full public dungeon loop with a deliberately chosen finite challenge level."""
from pathlib import Path
import runpy
from scriptfall import player, world

CHALLENGE = 1
THEME = 'ashen_catacombs'
_bot = runpy.run_path(str(Path(__file__).with_name('08_full_bot.py')))
_bot = _bot['update'].__globals__


def update():
    if not world.in_town():
        _bot['update']()
        return
    if CHALLENGE not in world.available_challenges():
        print('Challenge locked; requires level 20, Tier 7 and preceding challenge completion.')
        return
    entrance = world.entrance()
    if entrance and world.can_interact(entrance):
        world.enter_challenge(CHALLENGE, theme=THEME)
    elif entrance:
        player.move_to(*entrance.position)
