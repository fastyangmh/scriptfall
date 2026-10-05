"""F11 fixed three-way mechanic comparisons; initialized fixtures, not progression."""
import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path
from random import Random
from scriptfall.game.commands import CastSkill, LearnSkill, EquipSkill, EquipItem, FocusMinions, RegroupMinions
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.models import Entity
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.skills import DamageType
from scriptfall.game.stats import CharacterStats, Stats

POWERS = {
    'summoner': ('bound_concord', 'regrouping_stride'),
    'knight': ('guarded_rebuke', 'sanctified_advance'),
    'barbarian': ('berserk_economy', 'measured_slam'),
    'assassin': ('patient_followthrough', 'measured_reserves'),
}
EXTRAS = {'summoner': ('summon_spirit', 'spirit_ward'),
          'knight': ('judgment', 'sanctuary'),
          'barbarian': ('ground_slam', 'berserk'),
          'assassin': ('precision_strike', 'measured_step')}
SEED, TICKS = 7, 720


def fixture(class_id, power=None):
    g = Simulation(class_id, SEED, start='town', progression=Progression(40))
    for slot, skill in enumerate(EXTRAS[class_id], 2):
        g._command(LearnSkill(skill))
        g._command(EquipSkill(skill, slot))
    g.skills.validate_build()
    # Exactly the same Legendary base and affixes in every arm; only power varies.
    item = generate_item('copper_ring', Rarity.LEGENDARY, 20, Random(19),
                         class_id=class_id if power else 'mage',
                         power_weights=(((power or 'twin_flame'), 1),))
    item = replace(item, legendary_power_id=power)
    g.items.inventory.add(item)
    g._command(EquipItem(item.id, 'ring_1'))
    g.start_training()
    g.training.start(permanent=True)
    g.world.visible = lambda *args: True
    g.enemies = [Entity(1, 'F11 controlled dummy', g.player.x+16, g.player.y,
                        CharacterStats(Stats(max_health=1e9, attack_power=12,
                                             movement_speed=0, critical_chance=0)),
                        monster_id='training_dummy')]
    g.skills.mechanics.emit = g.emit
    return g


def run(class_id, power=None):
    g = fixture(class_id, power)
    initial = dict(level=g.skills.level, ranks=dict(g.skills.ranks), slots=list(g.skills.slots),
                   attributes=g.attributes.allocations, paragon=asdict(g.paragon.view()),
                   equipment=[dict(base=i.base_id, affixes=[asdict(a) for a in i.affixes],
                                   modifiers=[asdict(m) for m in i.modifiers])
                              for _, i in g.items.equipment.items()])
    casts = []; speeds = []; minion_damage = 0; last_event = 0
    regeneration = bonus_regeneration_seconds = berserk_seconds = 0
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
            if tick == 60: commands.append(CastSkill('berserk'))
            if phase == 120: commands.append(CastSkill('heavy_swing', target_id=1))
            if phase == 180: commands.append(CastSkill('ground_slam'))
            if phase in (0, 40, 80, 160, 220): commands.append(CastSkill('fury_strike', target_id=1))
        else:
            phase = tick % 360
            if phase == 0: commands.append(CastSkill('patient_mark', target_id=1))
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
        g.tick()
        # No casts or direct resource rewards run inside these scripted ticks.
        regeneration += max(0, g.player.stats.resource-resource_before_tick)
        speeds.append(max((m.actor.stats.derived.movement_speed for m in g.minions.owned), default=0))
        for event in g.events.views():
            if event.id <= last_event: continue
            last_event = event.id
            if event.type == 'skill_cast': casts.append(event.data['skill_id'])
            if event.type == 'training_hit' and event.source_id < -100:
                minion_damage += event.data['amount']
    facts = asdict(g.training.view)
    return dict(class_id=class_id, power=power, seed=SEED, initial=initial,
                fixture='initialized rank-one level-40; fixed 12s immortal-dummy encounter; not natural progression',
                completion=g.player.hp > 0, failure=None if g.player.hp > 0 else 'death',
                duration_seconds=TICKS/60, damage_dealt=facts['damage'],
                damage_received=facts['damage_taken'], deaths=g.events.count('player_died'),
                potions_used=0, resource_remaining=g.player.stats.resource,
                casts=casts, mechanic_facts=facts, minion_damage=minion_damage,
                peak_minion_speed=max(speeds), capped_regeneration=regeneration,
                bonus_regeneration_seconds=bonus_regeneration_seconds, berserk_seconds=berserk_seconds, qualifying_guards=g.events.count('knight_guarded'),
                focus_regroup_orders=g.events.count('minion_order'),
                rejections=g.events.count('skill_rejected'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): raise ValueError('Refusing existing evidence')
    cases = [run(cls, power) for cls, powers in POWERS.items() for power in (None, *powers)]
    assert cases == [run(cls, power) for cls, powers in POWERS.items() for power in (None, *powers)]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(cases=cases, exact_replay=True), indent=2)+'\n')
    for case in cases:
        print(case['class_id'], case['power'], case['damage_dealt'], case['damage_received'],
              case['resource_remaining'], case['peak_minion_speed'], flush=True)


if __name__ == '__main__': main()
