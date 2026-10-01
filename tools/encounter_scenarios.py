"""Bounded Phase 2 initialized campaigns; existing fixtures and public runtime."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import scriptfall
from scriptfall.scripting.runtime import ScriptRuntime
from tools.build_fixtures import prepare

BUILDS = ('warrior_burst', 'ranger_mobility', 'mage_frost', 'rogue_trap', 'martial_spirit')
THEMES = ('ashen_catacombs', 'infernal_crypt')


def scenario(name, theme, seed, *, equipment_set=None):
    game, _, _ = prepare(name)
    if equipment_set:
        from random import Random
        from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece
        from scriptfall.game.commands import EquipItem
        for index, piece in enumerate(EQUIPMENT_SETS[equipment_set].pieces):
            item = generate_set_piece(equipment_set, piece.id, 20, Random(100 + index))
            game.items.inventory.add(item)
            game.commands.submit(EquipItem(item.id))
            game.tick()
        game.player.hp = game.player.max_hp
        game.player.stats.resource = game.player.stats.derived.max_resource
    # Only the layout seed changes; fixture combat/loot streams remain explicit.
    game.seed = seed
    scriptfall.bind(game)
    source = Path('scripts/examples', name+'.py').read_text().replace(
        'world.enter_dungeon(tier=max(world.available_dungeon_tiers()))',
        f'world.enter_dungeon(tier=3,theme="{theme}")')
    if equipment_set:
        source = source.replace('if equip_upgrade():', 'if False:  # Retain the declared Set fixture equipment.')
    target_runs = game.world.completed_runs + 1
    damage = received = deaths = gold = scrap = dust = kills = 0
    item_levels = []
    mechanics = {}
    roles = set()
    haste_seconds = 0
    from scriptfall.game.progression import XP_TABLE
    initial_xp = sum(XP_TABLE[:game.progression.level-1]) + game.progression.xp
    minimum_resource = game.player.stats.resource
    resource_spent = 0
    preparations = {'crypt_mauler': 0, 'ember_cantor': 0}
    previous_preparing = set()
    last_event = game.events.views()[-1].id if game.events.views() else 0
    started = time.perf_counter()
    with TemporaryDirectory(prefix='scriptfall-encounters-') as directory:
        path = Path(directory)/'strategy.py'
        path.write_text(source)
        runtime = ScriptRuntime(path, game.logs.append)
        for tick in range(60000):
            before_resource = game.player.stats.resource
            if tick % 6 == 0:
                runtime.update()
            game.tick()
            resource_spent += max(0, before_resource - game.player.stats.resource)
            minimum_resource = min(minimum_resource, game.player.stats.resource)
            roles.update(e.monster_id for e in game.enemies)
            haste_seconds += sum(any(s.id == 'ember_haste' for s in e.effects) for e in game.enemies) / 60
            current = {e.id for e in game.enemies if e.id in game.ai.brains
                and game.ai.brains[e.id].state == 'preparing'}
            for e in game.enemies:
                if e.id in current - previous_preparing and e.monster_id in preparations:
                    preparations[e.monster_id] += 1
            previous_preparing = current
            for event in game.events.views():
                if event.id <= last_event:
                    continue
                last_event = event.id
                kind = event.type
                if kind == 'enemy_damaged': damage += event.data['amount']
                if kind == 'player_damaged': received += event.data['amount']
                if kind == 'player_died': deaths += 1
                if kind == 'enemy_died': kills += 1
                if kind == 'gold_dropped': gold += event.data['item'].amount
                if kind == 'item_dropped': item_levels.append(event.data['item'].item_level)
                if kind == 'material_dropped':
                    item = event.data['item']
                    if item.material_id == 'scrap': scrap += item.quantity
                    if item.material_id == 'arcane_dust': dust += item.quantity
                if kind in ('skill_cast', 'counter_triggered', 'poison_applied', 'burn_applied',
                            'trap_triggered', 'retaliation_triggered', 'flow_changed', 'passive_triggered'):
                    mechanics[kind] = mechanics.get(kind, 0) + 1
            if game.world.completed_runs >= target_runs or game.world.failed_run_number or runtime.last_error:
                break
    result = dict(build=name, theme=theme, layout_seed=seed, tier=3, initialized_level=20,
        equipment_item_level=37, fixture=True, completed=game.world.completed_runs >= target_runs,
        ticks=tick+1, damage=damage, damage_received=received, deaths=deaths, kills=kills,
        resource_minimum=minimum_resource, net_resource_spent=resource_spent,
        mechanics=mechanics, preparations=preparations, roles=sorted(roles),
        gold_dropped=gold, gold_picked_up=game.economy.wallet.gold,
        scrap_dropped=scrap, dust_dropped=dust, item_levels=item_levels,
        haste_recipient_seconds=haste_seconds, xp_earned=sum(XP_TABLE[:game.progression.level-1]) + game.progression.xp - initial_xp,
        final_level=game.progression.level, final_xp=game.progression.xp,
        script_error=runtime.last_error, seconds=time.perf_counter()-started)
    if equipment_set:
        result['equipment_set'] = equipment_set
        result['active_set_thresholds'] = [b.pieces for b in scriptfall.player.active_set_bonuses()]
        assert result['active_set_thresholds'] == [2, 3, 4]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('build/validation/encounters/encounters.json'))
    parser.add_argument('--set', action='store_true', help='Two additional Stormforged encounter fixtures')
    args = parser.parse_args()
    results = []
    for seed in ((123,) if args.set else (7, 123)):
        for theme in THEMES:
            for name in (('warrior_whirlwind',) if args.set else BUILDS):
                result = scenario(name, theme, seed, equipment_set='stormforged' if args.set else None)
                results.append(result)
                print(name, theme, seed, result['completed'], result['ticks'], flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, indent=2)+'\n')
    assert all(r['completed'] and not r['script_error'] for r in results), results


if __name__ == '__main__':
    main()
