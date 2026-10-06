"""Disposable F24 controlled switches and bounded final-ownership timings."""
import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter
from scriptfall.game.commands import (SaveBuildPreset, ApplyBuildPreset, EquipItem, AllocateAttribute,
    ResetAttributes, RespecSkills, LearnSkill, UpgradeSkill, EquipSkill)
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.powers import LEGENDARY_POWERS
from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece
from scriptfall.game.paragon import Paragon
from scriptfall.game.presets import preview_preset
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation


def facts(g):
    ids = [i.id for i in g.items.inventory.items()+g.items.stash.items()] + [i.id for _, i in g.items.equipment.items()]
    assert len(ids) == len(set(ids))
    return dict(ranks=tuple(sorted(g.skills.ranks.items())), slots=tuple(g.skills.slots),
        attributes=g.attributes.allocations, equipment=tuple((str(s), i.id) for s, i in g.items.equipment.items()),
        inventory=tuple((p, i.id) for p, i in g.items.inventory.slots()), stash=tuple((p, i.id) for p, i in g.items.stash.slots()),
        sets=tuple(b.id for b in g.sets.active), powers=tuple(p.id for p in g.powers.active),
        vitals=(g.player.hp, g.player.stats.resource), cooldowns=dict(g.skills.cooldowns),
        paragon=asdict(g.paragon.view()), stats=asdict(g.player.stats.derived), owned_ids=sorted(ids))


def controlled_switch(cls):
    g = Simulation(cls, 123, start='town', progression=Progression(40))
    g.paragon = Paragon(3, 123, (('max_health', 1), ('armor', 1), ('max_resource', 0), ('resource_regeneration', 1)))
    g.player.stats.set_paragon_modifiers(g.paragon.modifiers())
    def equip(value, slot=None):
        g.items.inventory.add(value); g._command(EquipItem(value.id, slot))
        assert any(i.id == value.id for _, i in g.items.equipment.items()), g.logs
    definition = next(s for s in EQUIPMENT_SETS.values() if s.class_id == cls)
    for n, piece in enumerate(definition.pieces):
        equip(generate_set_piece(definition.id, piece.id, 40, Random(100+n)))
    power = next(p.id for p in LEGENDARY_POWERS.values() if p.class_id == cls)
    for n, slot in enumerate(('ring_1', 'ring_2')):
        equip(generate_item('copper_ring', Rarity.LEGENDARY, 40, Random(200+n), class_id=cls,
                            power_weights=((power, 1),)), slot)
    passive = next(s.id for s in g.skills.catalog_views() if s.category == 'passive')
    g._command(LearnSkill(passive)); g._command(UpgradeSkill(passive)); g._command(EquipSkill(passive, 3))
    g._command(AllocateAttribute(g.class_definition.primary_stat, 9))
    g._command(SaveBuildPreset('A', True)); a = g.presets.records[-1]
    a_configuration = facts(g)
    g._command(ResetAttributes()); g._command(RespecSkills())
    g._command(AllocateAttribute('dexterity' if g.class_definition.primary_stat != 'dexterity' else 'intelligence', 13))
    from scriptfall.game.skills import F19_SKILLS
    extra = F19_SKILLS[cls][0]
    g._command(LearnSkill(extra)); g._command(UpgradeSkill(extra)); g._command(EquipSkill(extra, 3))
    for n, base in enumerate(('leather_hood', 'padded_chest', 'duelist_gloves', 'travel_boots',
                             'balanced_sword', 'warding_focus', 'flow_amulet', 'guard_ring', 'guard_ring')):
        equip(generate_item(base, Rarity.RARE, 40, Random(300+n)), 'ring_2' if n == 8 else 'ring_1' if n == 7 else None)
    # Move A pieces to stash; both sources participate in A->B->A.
    for value in g.items.inventory.items()[::2]:
        g.items.stash.add(g.items.inventory.remove(value.id))
    g._command(SaveBuildPreset('B', True)); b = g.presets.records[-1]
    b_configuration = facts(g)
    assert len(g.items.equipment.items()) == 9 and not g.powers.active and not g.sets.active
    g.skills.cooldowns.update({s: 7.5 for s in g.skills.catalog})
    g.player.hp = 19; g.player.stats.resource = 2
    ids = facts(g)['owned_ids']; paragon = g.paragon.view(); cooldowns = dict(g.skills.cooldowns)
    switches = []
    for recipe, expected in ((a, a_configuration), (b, b_configuration), (a, a_configuration)):
        before = facts(g)
        preview = preview_preset(g.snapshot(), recipe.id)
        assert preview.valid, preview.reason
        g._command(ApplyBuildPreset(recipe.id))
        after = facts(g)
        assert g.events.views()[-1].type == 'preset_changed', g.logs
        for key in ('ranks', 'slots', 'attributes', 'equipment', 'sets', 'powers', 'stats'):
            assert after[key] == expected[key], (cls, key, after[key], expected[key])
        assert g.player.stats.derived == preview.after, (cls, g.player.stats.derived, preview.after)
        assert g.paragon.view() == paragon and g.skills.cooldowns == cooldowns
        assert after['owned_ids'] == ids and after['vitals'] == (19, 2)
        assert len(g.powers.active) == len({p.id for p in g.powers.active})
        switches.append(dict(target=recipe.name, before=before, preview=asdict(preview), after=after))
    return dict(class_id=cls, starting_a=a_configuration, starting_b=b_configuration,
                switches=switches, a_b_a_exact=True)


def timings():
    g = Simulation('mage', 7, start='town', progression=Progression(40))
    target = generate_item('copper_ring', Rarity.RARE, 40, Random(1))
    g.items.inventory.add(target); g._command(EquipItem(target.id, 'ring_1'))
    g._command(SaveBuildPreset('A', True)); a = g.presets.records[-1]
    replacement = generate_item('guard_ring', Rarity.RARE, 40, Random(2))
    g.items.inventory.add(replacement); g._command(EquipItem(replacement.id, 'ring_1'))
    g.items.stash.add(g.items.inventory.remove(target.id))
    for n in range(g.items.inventory.capacity):
        g.items.inventory.add(generate_item('copper_ring', Rarity.COMMON, 1, Random(1000+n)))
    for n in range(g.items.stash.capacity-1):
        g.items.stash.add(generate_item('copper_ring', Rarity.COMMON, 1, Random(2000+n)))
    g._command(SaveBuildPreset('B', True)); b = g.presets.records[-1]
    state = g.snapshot()
    def sample(fn, repetitions=100):
        results = []
        for _ in range(repetitions):
            started = perf_counter(); fn(); results.append((perf_counter()-started)*1000)
        return dict(median_ms=median(results), max_ms=max(results), repetitions=len(results))
    preview = sample(lambda: preview_preset(state, a.id))
    apply = sample(lambda: (g._command(ApplyBuildPreset(a.id)), g._command(ApplyBuildPreset(b.id))))
    from tempfile import TemporaryDirectory
    from scriptfall.application import Application
    with TemporaryDirectory(prefix='scriptfall-f24-durable-') as directory:
        app = Application.open(Path(directory)/'isolated.db', class_id='mage', new=True, log=lambda _: None)
        g.character_id = app.state.character_id
        g.presets.records = tuple(replace(p, character_id=g.character_id) for p in g.presets.records)
        app.simulation = g
        g.presets.persist = lambda: app.save(transaction=True)
        assert app.save()
        def durable_switch():
            for recipe in (a, b):
                g._command(ApplyBuildPreset(recipe.id))
                assert g.events.views()[-1].type == 'preset_changed'
        durable = sample(durable_switch, 20)
        expected = facts(g)
        app.database.close()
        reader = Application.open(Path(directory)/'isolated.db', log=lambda _: None)
        for key in ('equipment', 'inventory', 'stash', 'owned_ids'):
            assert facts(reader.simulation)[key] == expected[key]
        reader.database.close()
    g.presets.persist = lambda: True
    g.items.stash.remove(target.id) if target.id in {i.id for i in g.items.stash.items()} else g.items.inventory.remove(target.id)
    missing_state = g.snapshot()
    missing = sample(lambda: preview_preset(missing_state, a.id))
    assert not preview_preset(missing_state, a.id).valid
    return dict(full_inventory_stash_preview=preview, full_inventory_stash_apply_roundtrip=apply,
                missing_item_preview=missing, durable_full_inventory_stash_apply_roundtrip=durable, capacities=(30, 60), policy='100 core samples / 20 SQLite samples; apply is two complete switches; durable samples include two authoritative saves and independent-reader ownership validation')


def main():
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): raise SystemExit('Refusing to overwrite receipt')
    result = dict(scenarios=[controlled_switch(cls) for cls in ('warrior', 'mage', 'summoner', 'knight', 'barbarian', 'assassin')], performance=timings())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as stream: json.dump(result, stream, indent=2)
    print(json.dumps(dict(controlled_switches=18, a_b_a_exact=6, performance=result['performance'])))


if __name__ == '__main__': main()
