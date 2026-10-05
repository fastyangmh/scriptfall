"""F12 fixed equipment comparisons; initialized fixtures, not progression balance."""
import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path
from random import Random
from scriptfall.game.commands import CastSkill, EquipItem, FocusMinions, RegroupMinions
from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece
from scriptfall.game.skills import DamageType
from tools.f11_measurements import fixture as base_fixture, POWERS, SEED, TICKS

SETS = {'summoner': 'concordant', 'knight': 'vigilant',
        'barbarian': 'tempered', 'assassin': 'wayfarer'}


def fixture(class_id, power=None, count=0):
    g = base_fixture(class_id, power)
    definition = EQUIPMENT_SETS[SETS[class_id]]
    # Identical four Rare bases/rolls/modifiers in every arm; only membership differs.
    for index, piece in enumerate(definition.pieces):
        item = generate_set_piece(definition.id, piece.id, 20, Random(100+index))
        if index >= count:
            item = replace(item, set_id=None, set_piece_id=None)
        g.items.inventory.add(item)
        g._command(EquipItem(item.id, piece.slot))
    g.player.hp = g.player.max_hp
    g.player.stats.resource = g.player.stats.derived.max_resource
    return g


def run(class_id, power=None, count=0):
    g = fixture(class_id, power, count)
    initial = dict(level=g.skills.level, ranks=dict(g.skills.ranks), slots=list(g.skills.slots),
                   attributes=g.attributes.allocations, paragon=asdict(g.paragon.view()),
                   equipment=[dict(base=i.base_id, affixes=[asdict(a) for a in i.affixes],
                                   modifiers=[asdict(m) for m in i.modifiers])
                              for _, i in g.items.equipment.items()])
    casts = []; speeds = []; attack_speeds = []; minion_damage = 0; last_event = 0
    regeneration = bonus_regeneration_seconds = berserk_seconds = 0
    sanctuary_seconds = guard_seconds = 0
    for tick in range(TICKS):
        phase = tick % 240
        commands = []
        if class_id == 'summoner':
            if tick == 0: commands.append(CastSkill('summon_guard'))
            if tick == 1: commands.append(CastSkill('summon_spirit'))
            if phase == 12: commands.append(FocusMinions(1))
            if phase == 120: commands.append(RegroupMinions())
            if phase == 180: commands.append(FocusMinions(1))
            if tick % 60 == 30: commands.append(CastSkill('spirit_bolt', target_id=1))
        elif class_id == 'knight':
            if tick == 0: commands.append(CastSkill('shield_guard', direction=(1, 0)))
            if phase == 30: commands.append(CastSkill('judgment', target_id=1))
            if tick == 60: commands.append(CastSkill('sanctuary'))
            if phase == 90: commands.append(CastSkill('knight_strike', target_id=1))
        elif class_id == 'barbarian':
            if tick == 30: commands.append(CastSkill('heavy_swing', target_id=1))
            if tick == 60: commands.append(CastSkill('berserk'))
            if phase == 120: commands.append(CastSkill('heavy_swing', target_id=1))
            if phase == 180: commands.append(CastSkill('ground_slam'))
            if phase in (0, 40, 80, 160, 220): commands.append(CastSkill('fury_strike', target_id=1))
        else:
            phase = tick % 360
            if phase == 0: commands.append(CastSkill('patient_mark', target_id=1))
            if phase == 30:
                commands.append(CastSkill('measured_step', position=(g.player.x, g.player.y)))
            if phase == 72: commands.append(CastSkill('assassin_cut', target_id=1))
            if phase == 120:
                commands.append(CastSkill('measured_step', position=(g.player.x, g.player.y+(8 if tick < 360 else -8))))
            if phase == 180: commands.append(CastSkill('precision_strike', target_id=1))
        for command in commands:
            g._command(command)
        if class_id == 'knight' and tick in (12, 13, 72):
            g.enemy_damage(g.enemies[0], DamageType.PHYSICAL)
        resource_before_tick = g.player.stats.resource
        bonus_regeneration_seconds += sum(e.remaining > 1e-9 and e.id in
            ('power:bound_concord', 'power:measured_reserves') for e in g.player.effects)/60
        berserk_seconds += int(any(e.id == 'berserk' and e.remaining > 1e-9 for e in g.player.effects))/60
        sanctuary_seconds += int(any(e.id == 'sanctuary' and e.remaining > 1e-9 for e in g.player.effects))/60
        guard_seconds += int(any(e.id == 'shield_guard' and e.remaining > 1e-9 for e in g.player.effects))/60
        g.tick()
        # No casts or direct resource rewards run inside these scripted ticks.
        regeneration += max(0, g.player.stats.resource-resource_before_tick)
        attack_speeds.append(max((m.actor.stats.derived.attack_speed for m in g.minions.owned), default=0))
        speeds.append(max((m.actor.stats.derived.movement_speed for m in g.minions.owned), default=0))
        for event in g.events.views():
            if event.id <= last_event: continue
            last_event = event.id
            if event.type == 'skill_cast': casts.append(event.data['skill_id'])
            if event.type == 'training_hit' and event.source_id < -100:
                minion_damage += event.data['amount']
    facts = asdict(g.training.view)
    return dict(class_id=class_id, power=power, set_id=SETS[class_id], pieces=count, seed=SEED, initial=initial,
                fixture='initialized rank-one level-40; fixed 12s immortal-dummy encounter; not natural progression',
                completion=g.player.hp > 0, failure=None if g.player.hp > 0 else 'death',
                duration_seconds=TICKS/60, damage_dealt=facts['damage'],
                damage_received=facts['damage_taken'], deaths=g.events.count('player_died'),
                potions_used=0, resource_remaining=g.player.stats.resource,
                casts=casts, mechanic_facts=facts, minion_damage=minion_damage,
                peak_minion_speed=max(speeds), peak_minion_attack_speed=max(attack_speeds), capped_regeneration=regeneration,
                bonus_regeneration_seconds=bonus_regeneration_seconds, berserk_seconds=berserk_seconds, sanctuary_seconds=sanctuary_seconds, guard_seconds=guard_seconds, qualifying_guards=g.events.count('knight_guarded'),
                focus_regroup_orders=g.events.count('minion_order'),
                set_triggers=[dict(e.data) for e in g.events.views() if e.type == 'set_bonus_triggered'],
                step_remaining=g.skills.cooldowns.get('measured_step', 0),
                rejections=g.events.count('skill_rejected'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError('Refusing existing evidence')
    cases = [run(cls, power, count) for cls, powers in POWERS.items()
             for power in (None, *powers) for count in (0, 2, 4)]
    assert cases == [run(cls, power, count) for cls, powers in POWERS.items()
                     for power in (None, *powers) for count in (0, 2, 4)]
    for cls in POWERS:
        arms = [c for c in cases if c['class_id'] == cls]
        assert all(c['initial'] == arms[0]['initial'] for c in arms)
        assert all(c['completion'] and c['deaths'] == c['potions_used'] == 0 for c in arms)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(cases=cases, exact_replay=True), indent=2)+'\n')
    for c in cases:
        print(c['class_id'], c['power'], c['pieces'], c['damage_dealt'],
              c['mechanic_facts']['resource_spent'], c['berserk_seconds'],
              c['peak_minion_attack_speed'], len(c['set_triggers']), flush=True)


if __name__ == '__main__':
    main()
