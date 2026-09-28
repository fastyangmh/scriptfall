"""One fixed-window measurement using ordinary attacks."""
from scriptfall import player, world
started = False
reported = False


def update():
    global started, reported
    if not world.in_town():
        return
    if not started:
        world.start_training()
        started = True
        return
    dummy = world.training_dummy()
    if dummy and world.training_results().active:
        player.attack(dummy)
    elif not reported:
        print(world.training_results())
        reported = True
