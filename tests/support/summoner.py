"""Reusable setup and drivers for summoner tests."""
from scriptfall.game.simulation import Simulation
from scriptfall.game.progression import Progression
from scriptfall.game.commands import CastSkill


def game(level=1, town=False):
    return Simulation('summoner', start='town' if town else 'training', progression=Progression(level))


def summon(g, skill='summon_guard'):
    previous_ids = {m.actor.id for m in g.minions.owned}
    g._command(CastSkill(skill))
    created = [m for m in g.minions.owned if m.actor.id not in previous_ids]
    assert len(created) == 1, tuple(g.logs)[-1:]
    assert created[0].type == {'summon_guard': 'guard', 'summon_spirit': 'spirit'}[skill]
    return created[0]
