"""Public end-to-end loot/crafting/challenge/reload scenarios with actual combat."""
from dataclasses import replace
from pathlib import Path
from random import Random
import sys
import pytest
import scriptfall
from scriptfall.application import Application
from scriptfall.game.items.loot import LOOT_PROFILES, LootTable
from scriptfall.game.items.models import Rarity
from scriptfall.persistence.database import Database
from scriptfall.persistence.mappers import logical_snapshot
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.scripting.runtime import ScriptRuntime
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from balance_report import benchmark_state


def application(path,class_id,power=None):
    database=Database(path,log=lambda _:None)
    SaveRepository(database).save(benchmark_state(class_id,power))
    database.close()
    return Application.open(path,log=lambda _:None)


def run(app, tmp_path, entry):
    game=app.simulation
    scriptfall.bind(game)
    source=Path('scripts/examples/08_full_bot.py').read_text().replace('RUN_LIMIT = 3','RUN_LIMIT = 1').replace(
        'world.enter_dungeon(tier=max(world.available_dungeon_tiers()))',entry)
    script=tmp_path/'run.py';script.write_text(source)
    runtime=ScriptRuntime(script,game.logs.append)
    target=game.world.completed_runs+1
    last=0;drops=[];powers=set()
    for tick in range(30000):
        if tick%6==0:
            runtime.update(game.ticks)
            assert not runtime.last_error, runtime.last_error
        app.tick()
        for event in scriptfall.events.after(last):
            last=event.id
            if event.type=='item_dropped':drops.append(event.item)
            if event.data.get('legendary_power_id'):powers.add(event.data['legendary_power_id'])
        if game.world.completed_runs>=target:break
        assert not game.world.failed_run_number,tuple(game.logs)
    assert game.world.completed_runs==target,tuple(game.logs)
    return drops,powers


def test_loot_campaign_reports_script_failure_before_advancing(tmp_path, monkeypatch):
    app = application(tmp_path / 'failure.db', 'warrior')
    def fail(runtime, tick):
        runtime.last_error = 'fixture script failure'
    monkeypatch.setattr(ScriptRuntime, 'update', fail)
    ticks = app.simulation.ticks
    try:
        with pytest.raises(AssertionError, match='fixture script failure'):
            run(app, tmp_path, 'world.enter_dungeon(tier=7)')
        assert app.simulation.ticks == ticks
    finally:
        app.close()


def test_full_loot_chase_dungeon_salvage_reroll_equip_challenge_reload(tmp_path):
    path=tmp_path/'chase.db'
    app=application(path,'warrior')
    normal,_=run(app,tmp_path,'world.enter_dungeon(tier=7)')
    rare=[i for i in scriptfall.player.inventory() if i.rarity=='Rare']
    assert len(rare)>=2
    discarded,retained=rare[:2]
    before=dict(scriptfall.player.materials())
    app.simulation.player.x, app.simulation.player.y = (120, 104)
    scriptfall.player.salvage(discarded);app.tick()
    assert discarded.id not in {i.id for i in scriptfall.player.inventory()}
    assert scriptfall.player.materials()['scrap']==before['scrap']+2
    choices=scriptfall.player.reroll_options(retained,0)
    scriptfall.player.reroll(retained,0,choices[0].choice,sequence=choices[0].sequence);app.tick()
    changed=next(i for i in scriptfall.player.inventory() if i.id==retained.id)
    assert changed.reroll_count==1 and changed.reroll_slot==0
    scriptfall.player.equip(changed,'ring_1' if changed.item_type=='ring' else changed.slot);app.tick()
    challenge,_=run(app,tmp_path,'world.enter_challenge(1)')
    assert max(i.item_level for i in challenge)>max(i.item_level for i in normal)
    assert scriptfall.world.highest_completed_challenge()==1
    assert scriptfall.world.available_challenges()==(1,2)
    saved=app.capture();app.close();del app
    app=Application.open(path,log=lambda _:None);scriptfall.bind(app.simulation)
    assert logical_snapshot(app.capture())==logical_snapshot(saved)
    all_items=scriptfall.player.inventory()+tuple(i for i in scriptfall.player.equipment().values() if i)
    assert next(i for i in all_items if i.id==retained.id).reroll_count==1
    assert scriptfall.world.highest_completed_challenge()==1
    app.close()


def test_natural_legendary_drop_extract_replace_activate_reload(tmp_path):
    path=tmp_path/'powers.db';app=application(path,'mage','frozen_heart')
    # Deterministic test-only loot profile. Drops, kills, pickups and crafting all
    # execute through the ordinary simulation; no item insertion after startup.
    profiles=dict(LOOT_PROFILES)
    profiles['normal']=(LootTable(.4,(('oak_staff',1),),((Rarity.LEGENDARY,1),),(1,1),(('twin_flame',1),)),1)
    profiles['boss']=(LootTable(1,(('oak_staff',1),),((Rarity.LEGENDARY,1),),(1,1),(('frozen_heart',1),)),3)
    app.simulation.loot_profiles=profiles
    drops,_=run(app,tmp_path,'world.enter_dungeon(tier=7)')
    inventory=scriptfall.player.inventory()
    source=next(i for i in inventory if i.legendary_power and i.legendary_power.id=='twin_flame')
    target=next(i for i in inventory if i.legendary_power and i.legendary_power.id=='frozen_heart')
    assert source.id in {i.id for i in drops} and target.id in {i.id for i in drops}
    app.simulation.player.x, app.simulation.player.y = (120, 104)
    scriptfall.player.salvage(source);app.tick()
    assert 'twin_flame' in {p.id for p in scriptfall.player.legendary_powers()}
    for slot, equipped in scriptfall.player.equipment().items():
        if equipped and equipped.legendary_power and equipped.legendary_power.id=='twin_flame':
            scriptfall.player.unequip(slot);app.tick()
    assert not any(i and i.legendary_power and i.legendary_power.id=='twin_flame'
                   for i in scriptfall.player.equipment().values())
    scriptfall.player.apply_legendary_power(target,'twin_flame');app.tick()
    scriptfall.player.equip(target);app.tick()
    twin_items=[i for i in scriptfall.player.equipment().values() if i and i.legendary_power and i.legendary_power.id=='twin_flame']
    assert len(twin_items)==1 and twin_items[0].id==target.id
    assert app.save()
    def measure():
        app.simulation.player.x, app.simulation.player.y = (120, 168)
        scriptfall.world.start_training();app.tick()
        scriptfall.player.cast('fireball',scriptfall.world.training_dummy());app.tick()
        return scriptfall.world.training_results(),[e for e in scriptfall.events.recent() if e.type=='training_hit' and e.data.get('legendary_power_id')=='twin_flame']
    first,hits=measure();assert hits and first.hits==2
    saved=app.capture();app.close();del app
    app=Application.open(path,log=lambda _:None);scriptfall.bind(app.simulation)
    assert logical_snapshot(app.capture())==logical_snapshot(saved)
    second,hits=measure();assert hits and second==first
    app.close()
