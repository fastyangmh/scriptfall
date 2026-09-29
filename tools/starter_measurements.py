"""Six public strategies, deterministic dummy and incoming-hit measurements."""
from dataclasses import asdict
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import scriptfall
from scriptfall.game.models import Entity
from scriptfall.game.stats import CharacterStats, Stats
from scriptfall.game.commands import UpgradeSkill
from scriptfall.persistence.mappers import restore
from scriptfall.scripting.runtime import ScriptRuntime
from tools.balance_report import benchmark_state

BUILDS = {
    'rogue_crit': ('rogue', 'assassins_edge'),
    'rogue_poison': ('rogue', 'lingering_venom'),
    'rogue_trap': ('rogue', 'prepared_ambush'),
    'martial_flurry': ('martial_artist', 'flowing_fists'),
    'martial_counter': ('martial_artist', 'counter_rhythm'),
    'martial_spirit': ('martial_artist', 'spirit_crescendo'),
}


def measure(name, *, group=False, reactive=False):
    class_id, power = BUILDS[name]
    game = restore(benchmark_state(class_id, power))
    scriptfall.bind(game)
    runtime = ScriptRuntime(Path('scripts/examples') / (name + '_starter.py'), game.logs.append)
    runtime.update()
    game.tick()
    # Authoritative rank commands after the public script selects its build.
    for skill in tuple(game.skills.slots):
        for _ in range(2):
            game.commands.submit(UpgradeSkill(skill))
        game.tick()
    game.start_training()
    if group:
        for offset in (-10, 10):
            game.enemies.append(Entity(game.next_enemy_id(), 'Training Dummy', game.player.x + 16,
                game.player.y + offset, CharacterStats(Stats(max_health=1e9, attack_power=0, movement_speed=0)),
                monster_id='training_dummy'))
    if reactive:
        # Declared incoming-hit fixture: ordinary enemy attack on simulation time.
        game.enemies.append(Entity(game.next_enemy_id(), 'Sparring Partner', game.player.x + 12, game.player.y,
            CharacterStats(Stats(max_health=1e9, attack_power=10, movement_speed=0))))
    for tick in range(600):
        if tick % 6 == 0:
            runtime.update()
        game.tick()
    assert not any('Traceback' in line for line in game.logs), tuple(game.logs)[-10:]
    return dict(build=name, class_id=class_id, power=power, loadout=list(game.skills.slots),
        ranks=dict(game.skills.ranks), scenario='incoming-hit dummy' if reactive else 'three dummies' if group else 'single dummy',
        **asdict(game.training.view), dps=game.training.view.dps)


def main():
    Path('build/validation').mkdir(parents=True, exist_ok=True)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('build/validation/starter-measurements.json'))
    args = parser.parse_args()
    results = [measure(name, group=name in ('rogue_trap', 'martial_spirit'), reactive=name == 'martial_counter') for name in BUILDS]
    assert results == [measure(name, group=name in ('rogue_trap', 'martial_spirit'), reactive=name == 'martial_counter') for name in BUILDS]
    args.output.write_text(json.dumps(results, indent=2) + '\n')
    print(json.dumps([{k: r[k] for k in ('build', 'damage', 'hits', 'combo_spent', 'poison_applications', 'trap_triggers', 'flow_gained', 'flow_consumed', 'counters_triggered')} for r in results], indent=2))


if __name__ == '__main__':
    main()
