"""Persist every current affix and exercise every power's crafting/round trip."""
import scriptfall
from dataclasses import replace
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from scriptfall.application import Application
from scriptfall.game.commands import ApplyLegendaryPower, EquipItem, SalvageItem
from scriptfall.game.items.affixes import AFFIXES
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.generation import generate_item, item_modifiers
from scriptfall.game.items.models import Rarity, RolledAffix
from scriptfall.game.items.powers import LEGENDARY_POWERS
from scriptfall.game.skills import SKILLS
from scriptfall.game.town import NPCS
from tools.economy_scenarios import approach


def main():
    Path('build/validation').mkdir(parents=True, exist_ok=True)
    results = []
    with TemporaryDirectory(prefix='scriptfall-validation-catalog-') as directory:
        for key, definition in AFFIXES.items():
            path = Path(directory)/f'affix-{key}.db'
            app = Application.open(path, log=lambda _:None)
            base = next(b for b in BASE_ITEMS.values() if b.item_type in definition.allowed_item_types)
            tier, values = definition.eligible_tier(37)
            item = generate_item(base.id, Rarity.MAGIC, 37, Random(5))
            rolls = (RolledAffix(key, tier, values.min_value),)
            item = replace(item, affixes=rolls, modifiers=item_modifiers(base.id, rolls))
            app.simulation.items.inventory.add(item)
            assert app.close(), list(app.simulation.logs)[-3:]
            app = Application.open(path, log=lambda _:None)
            assert app.simulation.items.inventory.get(item.id) == item
            app.close()
            results.append(dict(affix=key, persisted=True))
        for key, definition in LEGENDARY_POWERS.items():
            assert not definition.skill_id or definition.skill_id in SKILLS
            assert not definition.required_tag or any(definition.required_tag in s.tags for s in SKILLS.values())
            path = Path(directory)/f'power-{key}.db'
            app = Application.open(path, class_id=definition.class_id, log=lambda _:None)
            game = app.simulation
            scriptfall.bind(game)
            approach(app, NPCS['town:blacksmith'])
            source = generate_item('copper_ring', Rarity.LEGENDARY, 37, Random(5), class_id=definition.class_id, power_weights=((key,1),))
            assert source.legendary_power_id == key
            game.items.inventory.add(source)
            game.commands.submit(SalvageItem(source.id)); app.tick()
            assert key in game.crafting.unlocked
            other = next(p.id for p in LEGENDARY_POWERS.values() if p.class_id==definition.class_id and p.id!=key)
            target = generate_item('copper_ring', Rarity.LEGENDARY, 37, Random(6), class_id=definition.class_id, power_weights=((other,1),))
            game.items.inventory.add(target)
            game.commands.submit(ApplyLegendaryPower(target.id,key)); app.tick()
            assert game.items.inventory.get(target.id).legendary_power_id == key
            game.commands.submit(EquipItem(target.id,'ring_1')); app.tick()
            assert app.close(), list(app.simulation.logs)[-3:]
            app = Application.open(path, log=lambda _:None)
            assert key in {p.id for p in app.simulation.powers.active}
            assert key in app.simulation.crafting.unlocked
            app.close()
            results.append(dict(power=key, extracted_applied_equipped_persisted=True, references_resolve=True))
    Path('build/validation/catalog.json').write_text(json.dumps(results, indent=2)+'\n')
    print(f'{len(AFFIXES)} affixes and {len(LEGENDARY_POWERS)} powers passed')


if __name__ == '__main__':
    main()
