"""Reproduce this review's declared, initialized level-40 endgame samples.

From any working directory, using an environment with Scriptfall's dependencies:
    python /path/to/scriptfall/reviews/2026-10-12/verify_endgame.py \
        --output /new/path/endgame.json

Use --classes summoner to run only its Tier 10 and Trial 15 samples. This appendix
does not measure natural leveling or establish human acceptance of game balance.
"""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT)]

import scriptfall
from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import (AllocateAttribute, EnterDungeon, EquipItem,
    EquipSkill, LearnSkill, UpgradeSkill)
from scriptfall.game.enhancement import enhanced_item
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime
from tools import natural_progression as policy_module
from tools.natural_progression import FOCUSED, Policy
from tools.set_economy_scenarios import equipment_fixture
from tools.source_identity import environment_identity, source_identity

MAX_TICKS = 40000
FIXTURE = {
    'initialized': True,
    'level': 40,
    'seed': 123,
    'equipment': 'Nine generated Rare item-level-57 items, each enhanced to +5; '
                 'base IDs from tools.set_economy_scenarios.equipment_fixture; '
                 'each item generated with Random(100 + its zero-based index).',
    'skills': 'Four tools.natural_progression.FOCUSED skills at rank 5, learned '
              'and equipped through commands.',
    'attributes': '39 class-primary Attribute Points, allocated through commands.',
    'talents_and_paragon': 'No allocated Talents or Paragon.',
    'consumables_and_vitals': 'Five initial Health Potions; health and resource '
                              'refilled after initialization.',
    'prior_completions': 'Normal Tier 7 and Trials 1 through challenge - 1 are '
                         'declared completed to unlock the measured endpoint.',
    'endpoints': [
        {'tier': 10, 'challenge': 0, 'theme': 'ashen_catacombs'},
        {'tier': 7, 'challenge': 15, 'theme': 'infernal_crypt'},
    ],
    'policy': 'Maintained tools.natural_progression.Policy(class, mechanic), '
              'executed through production ScriptRuntime every six ticks. '
              'The policy may equip ordinary positive loot upgrades.',
    'limits': '40000 ticks per case; production damage, loot, AI, fixed-step '
              'simulation and callback deadlines unchanged. One worker. '
              'These are endpoint fixtures, not natural leveling runs or '
              'human acceptance of balance, sound or feel.',
}


def run(class_id, challenge):
    game = Simulation(class_id, seed=123, start='town', progression=Progression(40))
    game.world.normal_completed.add(7)
    game.world.challenges_completed.update(range(1, challenge))
    game.consumables.quantities['health_potion'] = 5
    for index, (slot, original) in enumerate(equipment_fixture(class_id)):
        item = generate_item(original.base_id, Rarity.RARE, 57,
                             Random(100 + index), class_id=class_id)
        for _ in range(5):
            item = enhanced_item(item)
        game.items.inventory.add(item)
        game.commands.submit(EquipItem(item.id, slot))
    for slot, skill in enumerate(FOCUSED[class_id]):
        if skill not in game.skills.ranks:
            game.commands.submit(LearnSkill(skill))
        game.commands.submit(EquipSkill(skill, slot))
        for _ in range(4):
            game.commands.submit(UpgradeSkill(skill))
    game.commands.submit(AllocateAttribute(CLASSES[class_id].primary_stat, 39))
    game.flush_management()
    game.skills.validate_build()
    if (tuple(game.skills.slots) != FOCUSED[class_id]
            or any(game.skills.ranks[skill] != 5 for skill in FOCUSED[class_id])
            or game.items.inventory.items()):
        raise RuntimeError('Declared equipment/skill fixture did not initialize')
    game.player.hp = game.player.max_hp
    game.player.stats.resource = game.player.stats.derived.max_resource
    equipment = [dict(slot=str(slot), base=item.base_id, level=item.item_level,
        rarity=str(item.rarity), enhancement=item.enhancement_level,
        affixes=[asdict(affix) for affix in item.affixes])
        for slot, item in game.items.equipment.items()]
    scriptfall.bind(game)
    policy_module.ACTIVE_GAME = game
    policy_module.ACTIVE_POLICY = Policy(class_id, 'mechanic')
    theme = 'infernal_crypt' if challenge else 'ashen_catacombs'
    game.commands.submit(EnterDungeon(tier=7 if challenge else 10,
                                     challenge=challenge, theme=theme, seed=123))
    game.tick()
    if game.world.kind != 'dungeon':
        raise RuntimeError('Declared endpoint did not unlock/enter')
    peak_population = len(game.enemies)
    started = perf_counter()
    with TemporaryDirectory(prefix='scriptfall-review-campaign-') as directory:
        controller = Path(directory) / 'controller.py'
        controller.write_text(
            'from tools.natural_progression import ACTIVE_POLICY, ACTIVE_GAME\n'
            'def update():\n'
            '    ACTIVE_POLICY.update(ACTIVE_GAME)\n', encoding='utf-8')
        runtime = ScriptRuntime(controller, game.logs.append)
        for tick in range(MAX_TICKS):
            if tick % 6 == 0:
                runtime.update(game.ticks)
            if runtime.last_error:
                break
            game.tick()
            peak_population = max(peak_population, len(game.enemies))
            if game.world.completed_runs or game.world.failed_run_number:
                break
    reason = ('runtime_error' if runtime.last_error else
              'completed' if game.world.completed_runs else
              'death' if game.world.failed_run_number else 'tick_limit')
    result = dict(class_id=class_id, level=40, tier=7 if challenge else 10,
        challenge=challenge, theme=theme, seed=123, initialized=True,
        equipment=equipment, slots=list(game.skills.slots), ranks=dict(game.skills.ranks),
        attributes=list(game.attributes.allocations),
        completed=bool(game.world.completed_runs), deaths=game.events.count('player_died'),
        ticks=tick + 1, simulation_seconds=(tick + 1) / 60,
        script_error=runtime.last_error, stop_reason=reason,
        peak_population=peak_population, wall_seconds=perf_counter() - started,
        kills=game.events.count('enemy_died'), skills=game.events.count('skill_cast'),
        potions=game.events.count('consumable_used'))
    if reason != 'completed':
        from tools.failure_context import failure_context
        result['failure_context'] = failure_context(game, runtime)
        result['recent_logs'] = list(game.logs)[-20:]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True,
                        help='New JSON receipt path; an existing path is refused.')
    parser.add_argument('--classes', nargs='+', choices=tuple(CLASSES),
                        help='Classes to sample; default is all nine classes.')
    args = parser.parse_args()
    classes = list(dict.fromkeys(args.classes or CLASSES))
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        stream = output.open('x', encoding='utf-8')
    except FileExistsError:
        parser.error(f'Output already exists: {output}')
    started = perf_counter()
    receipt = dict(schema_version=1, status='running', command=sys.argv,
        started_utc=datetime.now(timezone.utc).isoformat(),
        driver_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
        source_identity=source_identity(ROOT), environment=environment_identity(ROOT),
        fixture=FIXTURE, classes=classes, expected_cases=len(classes) * 2, results=[])
    interrupted = False
    with stream:
        def save():
            stream.seek(0)
            json.dump(receipt, stream, indent=2)
            stream.write('\n')
            stream.truncate()
            stream.flush()

        save()
        try:
            for class_id in classes:
                for challenge in (0, 15):
                    try:
                        result = run(class_id, challenge)
                    except Exception as error:
                        result = dict(class_id=class_id, challenge=challenge,
                            completed=False, stop_reason='exception',
                            error=f'{type(error).__name__}: {error}')
                    receipt['results'].append(result)
                    save()
                    print(class_id, 'Trial 15' if challenge else 'Tier 10',
                          result['stop_reason'], result.get('ticks', 0),
                          f"{result.get('wall_seconds', 0):.2f}s", flush=True)
        except KeyboardInterrupt:
            interrupted = True
        receipt['final_source_identity'] = source_identity(ROOT)
        receipt['source_unchanged'] = (
            receipt['final_source_identity'] == receipt['source_identity'])
        receipt['final_driver_sha256'] = sha256(Path(__file__).read_bytes()).hexdigest()
        receipt['driver_unchanged'] = (
            receipt['final_driver_sha256'] == receipt['driver_sha256'])
        passed = (not interrupted and receipt['source_unchanged']
            and receipt['driver_unchanged']
            and len(receipt['results']) == receipt['expected_cases']
            and all(row['stop_reason'] == 'completed' and row['completed']
                    and not row.get('deaths', 0) and not row.get('script_error')
                    for row in receipt['results']))
        receipt.update(status='passed' if passed else 'failed',
            interrupted=interrupted, wall_seconds=perf_counter() - started,
            finished_utc=datetime.now(timezone.utc).isoformat())
        save()
    print(f"{receipt['status']}: {output}", flush=True)
    return 0 if passed else 130 if interrupted else 1


if __name__ == '__main__':
    raise SystemExit(main())
