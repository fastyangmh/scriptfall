"""Second wave contracts through real action preparation and commitment."""
from random import Random
import pytest
from tests.support.sets import socket_skills
from scriptfall.game.items.sets import EQUIPMENT_SETS, SECOND_SET_ROUTES, generate_set_piece, equipped_sets
from scriptfall.game.combat.actions import prepare_skill
from scriptfall.game.combat.effects import advance_effects
from scriptfall.game.commands import UnequipItem
from tests.support.sets import arena, cast


@pytest.mark.parametrize('id', SECOND_SET_ROUTES)
@pytest.mark.parametrize('arm', ('zero', 'A', 'B', 'mixed'))
@pytest.mark.parametrize('power_index', (None, 0, 1))
def test_sequence_cost_gate_consumption_cleanup(id, arm, power_index):
    definition = EQUIPMENT_SETS[id]
    g = arena(definition.class_id, id)
    from tools.f25_measurements import allocations
    from scriptfall.game.progression import Progression
    from scriptfall.game.commands import AllocateTalent
    from scriptfall.game.talents import NODES
    g.progression = Progression(40)
    g.player.level = g.skills.level = 40
    for node in sorted((NODES[key] for key,_ in allocations(definition.class_id,arm)),key=lambda n:n.tier):
        g._command(AllocateTalent(node.id))
        assert g.events.views()[-1].type == 'talents_changed'
    assert g.skills.talent_allocations == allocations(definition.class_id,arm)
    if power_index is not None:
        from scriptfall.game.items.powers import LEGENDARY_POWERS
        from scriptfall.game.items.generation import generate_item
        from scriptfall.game.items.models import Rarity
        from scriptfall.game.commands import EquipItem
        powers = [p.id for p in LEGENDARY_POWERS.values() if p.class_id == definition.class_id]
        item = generate_item('copper_ring', Rarity.LEGENDARY, 20, Random(900), class_id=definition.class_id, power_weights=((powers[power_index],1),))
        g.items.inventory.add(item); g._command(EquipItem(item.id,'ring_1'))
    primer, followup, _ = SECOND_SET_ROUTES[id]
    g.player.stats.resource = 100
    if definition.class_id == 'rogue': g.skills.mechanics.combo_points = 3
    if id == 'patientedge':
        cast(g, 'patient_mark')
    # Summon and Ward callbacks are owned by Simulation; use its command path.
    if id == 'wardcaller':
        from scriptfall.game.commands import CastSkill
        g.skills.ranks[primer] = g.skills.ranks[followup] = 1
        socket_skills(g, primer, followup)
        g._command(CastSkill(primer))
    else:
        cast(g, primer)
    key = 'set:' + id + ':4'
    assert any(e.id == key for e in g.player.effects)
    g.skills.ranks[followup] = 1
    if id == 'returninghand': g.skills.mechanics.flow = 3
    before = prepare_skill(g.skills.definition(followup), g.player, g.skills, sets=g.sets).resource_cost
    g.player.effects[:] = [e for e in g.player.effects if e.id != key]
    normal = prepare_skill(g.skills.definition(followup), g.player, g.skills, sets=g.sets).resource_cost
    assert before == pytest.approx(normal * .7)
    g.sets._effect(g.player, key, 3)
    g.player.stats.resource = 100
    if id == 'wardcaller':
        socket_skills(g, primer, followup)
        g._command(CastSkill(followup))
    else:
        cast(g, followup)
    assert not any(e.id == key for e in g.player.effects)
    consumed = [e for e in g.events.views() if e.type == 'set_bonus_triggered' and e.data.get('bonus_id') == id + ':4' and e.data.get('phase') == 'consumed']
    assert len(consumed) == 1
    g.sets.committed(g.skills.definition(followup),g.player,[],g.skills,False)
    assert len([e for e in g.events.views() if e.type == 'set_bonus_triggered' and e.data.get('bonus_id') == id + ':4' and e.data.get('phase') == 'consumed']) == 1
    # Gate survives, so another accepted primer cannot refresh the opportunity.
    g.skills.cooldowns[primer] = 0; g.player.stats.resource = 100
    if id not in ('wardcaller', 'patientedge'):
        cast(g, primer)
        assert not any(e.id == key for e in g.player.effects)
    if id == 'returninghand': g.skills.mechanics.flow = 3
    if id == 'duelistweave': g.skills.mechanics.combo_points = 3
    g.sets._effect(g.player, key, 3)
    advance_effects(g.player, 3)
    base = prepare_skill(g.skills.definition(followup), g.player, g.skills).resource_cost
    assert prepare_skill(g.skills.definition(followup), g.player, g.skills, sets=g.sets).resource_cost == pytest.approx(base * .9)
    g.sets._effect(g.player, key, 3)
    g._command(UnequipItem('boots'))
    assert not any(e.id.startswith('set:' + id + ':4') for e in g.player.effects)


@pytest.mark.parametrize('id', SECOND_SET_ROUTES)
@pytest.mark.parametrize('count', range(5))
def test_thresholds_distinct_slots_and_offclass(id, count):
    s = EQUIPMENT_SETS[id]
    items = [(p.slot, generate_set_piece(id, p.id, 20, Random(n))) for n,p in enumerate(s.pieces[:count])]
    views = equipped_sets(items, s.class_id)
    assert [b.pieces for v in views for b in v.bonuses if b.active] == [n for n in (2,3,4) if n <= count]
    other = 'mage' if s.class_id != 'mage' else 'warrior'
    assert not any(b.active for v in equipped_sets(items, other) for b in v.bonuses)


@pytest.mark.parametrize('id', SECOND_SET_ROUTES)
def test_fresh_process_identity_and_full_set_presets(tmp_path, id):
    import os
    import subprocess
    import sys
    from pathlib import Path
    from scriptfall.application import Application
    from scriptfall.game.commands import EquipItem, SaveBuildPreset, ApplyBuildPreset
    from scriptfall.game.items.sets import EQUIPMENT_SETS
    s = EQUIPMENT_SETS[id]
    app = Application.open(tmp_path/'save.db', class_id=s.class_id, new=True, log=lambda _: None)
    g = app.simulation
    g.world.kind = 'town'
    old = next(d for d in EQUIPMENT_SETS.values() if d.class_id == s.class_id)
    configurations = []
    for label,definition in (('A',old),('B',s)):
        for n,p in enumerate(definition.pieces):
            item = generate_set_piece(definition.id,p.id,20,Random(n + (100 if label == 'B' else 0)))
            g.items.inventory.add(item);g._command(EquipItem(item.id,p.slot))
        g._command(SaveBuildPreset(label,True))
        configurations.append(tuple((str(slot),i.id) for slot,i in g.items.equipment.items()))
    paragon = g.paragon.view()
    for index in (0,1,0,1):
        g.sets._effect(g.player,'set:'+id+':4',3)
        g._command(ApplyBuildPreset(g.presets.records[index].id))
        assert g.events.views()[-1].type == 'preset_changed', list(g.logs)[-2:]
        assert tuple((str(slot),i.id) for slot,i in g.items.equipment.items()) == configurations[index]
        assert not any(e.id.startswith('set:') for e in g.player.effects)
        assert g.paragon.view() == paragon
        owned=[i.id for i in g.items.inventory.items()+g.items.stash.items()]+[i.id for _,i in g.items.equipment.items()]
        assert len(owned)==len(set(owned))
    assert app.close()
    code='''import sys
from scriptfall.application import Application
app=Application.open(sys.argv[1],log=lambda _:None)
g=app.simulation
assert all(i.set_id==sys.argv[2] for _,i in g.items.equipment.items())
assert [b.pieces for b in g.sets.active]==[2,3,4]
assert not any(e.id.startswith('set:') for e in g.player.effects)
assert app.close()
'''
    env=dict(os.environ,PYTHONPATH=str(Path(__file__).resolve().parents[1]/'src'))
    subprocess.run([sys.executable,'-c',code,str(tmp_path/'save.db'),id],env=env,check=True,capture_output=True)


@pytest.mark.parametrize('id', SECOND_SET_ROUTES)
def test_lifecycle_rollback_transition_death(id):
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.items.models import Rarity
    from scriptfall.game.commands import EnterDungeon
    from scriptfall.game.skills import DamageType
    g=arena(EQUIPMENT_SETS[id].class_id,id);key='set:'+id+':4'
    g.sets._effect(g.player,key,3)
    fillers=[]
    while not g.items.inventory.full:
     item=generate_item('copper_ring',Rarity.COMMON,1,Random(1000+len(fillers)));g.items.inventory.add(item);fillers.append(item)
    g._command(UnequipItem('boots'))
    assert len(g.sets.active)==3 and any(e.id==key for e in g.player.effects)
    for i in fillers:g.items.inventory.remove(i.id)
    g._command(UnequipItem('boots'))
    assert len(g.sets.active)==2 and not any(e.id==key for e in g.player.effects)
    g.sets._effect(g.player,key,3);g.reset_mechanics()
    assert not any(e.id==key for e in g.player.effects)
    g=arena(EQUIPMENT_SETS[id].class_id,id);g.sets._effect(g.player,key,3)
    entrance=next(o for o in g.world.object_views() if o.kind=='entrance');g.player.x,g.player.y=entrance.position
    g._command(EnterDungeon(tier=1));assert g.world.kind=='dungeon'
    assert len(g.sets.active)==3 and not any(e.id==key for e in g.player.effects)
    g=arena(EQUIPMENT_SETS[id].class_id,id);g.sets._effect(g.player,key,3);g.player.hp=1
    g.enemy_damage(g.enemies[0],DamageType.PHYSICAL,multiplier=10000)
    # The fixture target has no attack power; request explicit lethal base damage.
    if g.player.hp:
     g.enemies[0].stats.base=__import__('dataclasses').replace(g.enemies[0].stats.base,attack_power=100000)
     g.enemies[0].stats.recalculate(())
     g.enemy_damage(g.enemies[0],DamageType.PHYSICAL)
    assert g.player.hp==0 and not any(e.id==key for e in g.player.effects)
