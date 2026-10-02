"""F1.1 complete build recipes and lifecycle contracts."""
from dataclasses import FrozenInstanceError, asdict, replace
from pathlib import Path
from random import Random
from uuid import uuid4
import json
import sqlite3
import subprocess
import sys
import pytest
import pygame
import scriptfall
from scriptfall.application import Application
from scriptfall.game.attributes import ZERO_ALLOCATIONS
from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import (SaveBuildPreset, RenameBuildPreset, OverwriteBuildPreset,
    ApplyBuildPreset, DeleteBuildPreset, AllocateAttribute, ResetAttributes,
    LearnSkill, UpgradeSkill, EquipSkill, RespecSkills, CommandQueue)
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.presets import (BuildPreset, preset_name, preview_preset, resolve_build,
    validate_records, PRESET_LIMIT)
from scriptfall.game.progression import Progression, XP_TABLE
from scriptfall.game.simulation import Simulation
from scriptfall.game.stats import StatModifier
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.mappers import logical_snapshot
from scriptfall.scripting.api import PlayerAPI
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.ui.builds import BuildPanel


def game_for(class_id='warrior', level=20):
    return Simulation(class_id, 123, start='town', progression=Progression(level))


def active(game):
    return (game.attributes.allocations, tuple(sorted(game.skills.ranks.items())),
            tuple(game.skills.slots), game.skills.skill_points, game.player.stats.derived)


def save(game, name='Build A'):
    game._command(SaveBuildPreset(name))
    assert game.events.views()[-1].type == 'preset_changed', tuple(game.logs)
    return game.presets.records[-1]


def two_recipes(game):
    game._command(AllocateAttribute(game.class_definition.primary_stat, 8))
    passive = next(s.id for s in game.skills.catalog_views() if s.category == 'passive')
    game._command(LearnSkill(passive))
    game._command(UpgradeSkill(passive))
    game._command(EquipSkill(passive, 3))
    unequipped = next(s.id for s in game.skills.catalog_views() if s.category == 'passive' and s.id != passive)
    game._command(LearnSkill(unequipped))
    game._command(UpgradeSkill(unequipped))
    a = save(game)
    a_state = active(game)
    game._command(ResetAttributes())
    game._command(RespecSkills())
    game._command(AllocateAttribute('strength', 6))
    b = save(game, 'Build B')
    return a, b, a_state, active(game)


@pytest.mark.parametrize('class_id', CLASSES)
def test_five_class_complete_investments_a_b_a_and_preview(class_id):
    game = game_for(class_id)
    a, b, a_state, b_state = two_recipes(game)
    assert any(id not in a.skill_slots and rank > 1 for id, rank in a.skill_ranks)
    for recipe, expected in [(a, a_state), (b, b_state), (a, a_state)]:
        old = game.snapshot()
        before = active(game), game.rng.getstate(), game.items.rng.getstate() if hasattr(game.items,'rng') else None, game.events.views()
        preview = preview_preset(old, recipe.id)
        assert preview.valid
        assert before == (active(game), game.rng.getstate(), game.items.rng.getstate() if hasattr(game.items,'rng') else None, game.events.views())
        game._command(ApplyBuildPreset(recipe.id))
        assert active(game) == expected
        assert game.player.stats.derived == preview.after
        assert game.skills.skill_points == preview.skill_points
        assert game.snapshot().build_presets[0 if recipe == a else 1].matches_current
        assert old.stats == preview.before
    with pytest.raises(FrozenInstanceError):
        a.name = 'mutated'
    with pytest.raises(FrozenInstanceError):
        preview.valid = False


@pytest.mark.parametrize('class_id', CLASSES)
def test_free_grants_level_one(class_id):
    game = game_for(class_id, 1)
    recipe = save(game, 'Free grants')
    before = active(game)
    game._command(ApplyBuildPreset(recipe.id))
    assert active(game) == before
    assert resolve_build(recipe, game.character_id, class_id, 1).skill_points == 2
    assert set(dict(recipe.skill_ranks)) == set(CLASSES[class_id].skills)


def test_limit_names_management_and_stable_id():
    game = game_for()
    first = save(game, ' 防禦 ')
    assert first.name == '防禦'
    before = active(game)
    game._command(RenameBuildPreset(first.id, 'Café'))
    assert game.presets.records[0].id == first.id
    game._command(SaveBuildPreset('Cafe\u0301'))
    assert len(game.presets.records) == 1 and game.events.views()[-1].type == 'preset_rejected'
    save(game, '二'); save(game, 'Three')
    game._command(SaveBuildPreset('Four'))
    assert len(game.presets.records) == PRESET_LIMIT
    assert active(game) == before
    game._command(AllocateAttribute('dexterity', 3))
    changed = active(game)
    game._command(OverwriteBuildPreset(first.id))
    assert game.presets.records[0].id == first.id and game.presets.records[0].name == 'Café'
    assert game.presets.records[0].attribute_allocations == game.attributes.allocations
    game._command(DeleteBuildPreset(first.id))
    assert len(game.presets.records) == 2 and active(game) == changed


@pytest.mark.parametrize('name', ['', ' '*5, 'x'*25, 'a\nb', 'a\x00b', 'a\tb', 'a\u202eb', 4, None, True])
def test_bad_names(name):
    game = game_for()
    game._command(SaveBuildPreset(name))
    assert not game.presets.records
    with pytest.raises(ValueError):
        preset_name(name)


@pytest.mark.parametrize('kind,hp', [('dungeon', 20), ('training', 20), ('town', 0)])
@pytest.mark.parametrize('operation', ['save', 'rename', 'overwrite', 'apply', 'delete'])
def test_all_mutations_require_living_town(kind, hp, operation):
    game = game_for()
    recipe = save(game)
    before = active(game), game.presets.records
    game.world.kind, game.player.hp = kind, hp
    command = {'save': SaveBuildPreset('New'), 'rename': RenameBuildPreset(recipe.id, 'New'),
               'overwrite': OverwriteBuildPreset(recipe.id), 'apply': ApplyBuildPreset(recipe.id),
               'delete': DeleteBuildPreset(recipe.id)}[operation]
    game._command(command)
    assert (active(game), game.presets.records) == before
    assert game.events.views()[-1].type == 'preset_rejected'
    assert preview_preset(game.snapshot(), recipe.id).valid


@pytest.mark.parametrize('change,reason', [
    ({'skill_ranks': (('unknown_skill', 1),)}, 'Unknown'),
    ({'skill_slots': ('slash','slash',None,None)}, 'Invalid skill build'),
    ({'skill_slots': ('iron_skin',None,None,None)}, 'not learned'),
    ({'format_version': 2}, 'version'),
    ({'attribute_allocations': (('vitality',1),('dexterity',0),('intelligence',0))}, 'Unknown attribute'),
    ({'attribute_allocations': (('strength',30),('dexterity',0),('intelligence',0))}, 'budget'),
    ({'skill_ranks': (('slash', 11),('whirlwind',1),('charge',1),('war_cry',1))}, 'rank'),
    ({'skill_ranks': (('slash', 1),('whirlwind',1),('charge',1))}, 'free starter'),
    ({'character_id': '00000000-0000-0000-0000-000000000001'}, 'ownership'),
    ({'class_id': 'mage'}, 'ownership'),
])
def test_invalid_recipe_preview_rejects_atomically(change, reason):
    game = game_for()
    recipe = replace(save(game), **change)
    game.presets.records = (recipe,)
    before = active(game), game.presets.records
    preview = preview_preset(game.snapshot(), recipe.id)
    assert not preview.valid and reason.lower() in preview.reason.lower()
    assert preview.after is None
    game._command(ApplyBuildPreset(recipe.id))
    assert (active(game), game.presets.records) == before
    assert game.events.views()[-1].type == 'preset_rejected'


def test_unlock_and_spent_budget_revalidation():
    game = game_for()
    a, _, _ , _ = two_recipes(game)
    game.progression = Progression(1)
    assert not preview_preset(game.snapshot(), a.id).valid
    game._command(ApplyBuildPreset(a.id))
    assert game.events.views()[-1].type == 'preset_rejected'
    game = game_for(level=1)
    recipe = save(game)
    ranks = dict(recipe.skill_ranks); ranks['iron_skin'] = 3
    recipe = replace(recipe, skill_ranks=tuple(sorted(ranks.items())))
    game.presets.records = (recipe,)
    assert not preview_preset(game.snapshot(), recipe.id).valid
    ranks.pop('iron_skin')
    ranks['charge'] = 2
    recipe = replace(recipe, skill_ranks=tuple(sorted(ranks.items())))
    game.presets.records = (recipe,)
    # Free Charge rank one exists at level one, but upgrades require its unlock.
    assert 'requires level' in preview_preset(game.snapshot(), recipe.id).reason


def test_apply_needs_no_spare_points_and_has_no_partial_persist():
    game = game_for(level=5)
    for s in ('slash', 'whirlwind'):
        for _ in range(4): game._command(UpgradeSkill(s))
    game._command(LearnSkill('iron_skin'))
    game._command(UpgradeSkill('iron_skin'))
    assert game.skills.skill_points == 0
    game._command(AllocateAttribute('strength', 4))
    a = save(game)
    game._command(RespecSkills()); game._command(ResetAttributes())
    for s in ('slash', 'whirlwind'):
        for _ in range(4): game._command(UpgradeSkill(s))
    game._command(LearnSkill('iron_skin'))
    game._command(UpgradeSkill('iron_skin'))
    game._command(AllocateAttribute('dexterity', 4))
    assert game.skills.skill_points == 0
    calls = []
    def persist():
        calls.append(active(game))
        assert game.attributes.allocations == a.attribute_allocations
        assert tuple(sorted(game.skills.ranks.items())) == a.skill_ranks
        return True
    game.presets.persist = persist
    game._command(ApplyBuildPreset(a.id))
    assert len(calls) == 1 and game.skills.skill_points == 0


def test_vitals_cooldowns_effects_rng_and_hooks_preserved():
    game = game_for()
    a, b, _, _ = two_recipes(game)
    game.player.effects.append(StatusEffect('retained', 50, 0, 50, 1, stat_modifiers=(StatModifier('max_health', flat=30),)))
    game.sync_effect_stats()
    game.skills.cooldowns.update(slash=5, whirlwind=9, iron_skin=11)
    game.player.hp = 15
    game.player.stats.resource = 7
    effects, cooldowns = list(game.player.effects), dict(game.skills.cooldowns)
    game.skills.mechanics.combo_points = 2
    rng = game.rng.getstate()
    for recipe in (a,b,a,b,a):
        preview = preview_preset(game.snapshot(), recipe.id)
        game._command(ApplyBuildPreset(recipe.id))
        assert game.player.stats.derived == preview.after
        assert (game.player.hp, game.player.stats.resource) == (15,7)
        assert game.player.effects == effects and game.skills.cooldowns == cooldowns
        assert game.rng.getstate() == rng
        assert game.skills.mechanics.combo_points == 2
    game.player.hp = game.player.max_hp
    preview = preview_preset(game.snapshot(), b.id)
    hp = game.player.hp
    game._command(ApplyBuildPreset(b.id))
    assert game.player.hp == min(hp,preview.after.max_health)


@pytest.mark.parametrize('operation', ['save','rename','overwrite','apply','delete'])
@pytest.mark.parametrize('failure', ['false','raise'])
def test_all_operation_rollback(operation, failure):
    game = game_for()
    a, _, _, _ = two_recipes(game)
    game.player.hp = 17; game.player.stats.resource = 9
    old = active(game), game.presets.records, game.player.hp, game.player.stats.resource
    def persist():
        if failure == 'raise': raise RuntimeError('injected')
        return False
    game.presets.persist = persist
    command = {'save': SaveBuildPreset('New'), 'rename': RenameBuildPreset(a.id, 'New'),
               'overwrite': OverwriteBuildPreset(a.id), 'apply': ApplyBuildPreset(a.id),
               'delete': DeleteBuildPreset(a.id)}[operation]
    game._command(command)
    assert (active(game), game.presets.records, game.player.hp, game.player.stats.resource) == old
    assert game.events.views()[-1].type == 'preset_rejected'


def test_rollback_clamped_vitals_and_unrelated_autosave(tmp_path,monkeypatch):
    app = Application.open(tmp_path/'x.db',new=True,log=lambda _:None)
    game=app.simulation
    game.grant_xp(sum(XP_TABLE[:19]),'fixture')
    a,b,_,_=two_recipes(game)
    app.save()
    game.player.hp=game.player.max_hp
    game.economy.wallet.gain(18)
    app._revision += 1
    old = active(game), game.presets.records, game.player.hp, game.player.stats.resource
    save_state=app.repository.save
    def fail(state): raise PersistenceError('injected failure')
    monkeypatch.setattr(app.repository,'save',fail)
    game._command(ApplyBuildPreset(a.id))
    assert (active(game),game.presets.records,game.player.hp,game.player.stats.resource)==old
    assert app.pending_save
    monkeypatch.setattr(app.repository,'save',save_state)
    assert app.save()
    id=app.state.character_id;app.database.close()
    reader=Application.open(tmp_path/'x.db',character_id=id,log=lambda _:None)
    assert reader.state.gold == 18 and reader.state.attribute_allocations == b.attribute_allocations
    assert reader.state.build_presets == (a,b)
    reader.simulation._command(ApplyBuildPreset(a.id))
    assert reader.simulation.events.views()[-1].type == 'preset_changed'
    reader.database.close()
    fresh=Application.open(tmp_path/'x.db',character_id=id,log=lambda _:None)
    assert fresh.state.attribute_allocations == a.attribute_allocations
    fresh.database.close()


@pytest.mark.parametrize('class_id', CLASSES)
def test_save_reload_migration_and_character_isolation(tmp_path,class_id):
    from tools.historical_save_fixture import historical_fixture
    path=tmp_path/'x.db'
    app=Application.open(path,new=True,class_id=class_id,log=lambda _:None)
    app.simulation.grant_xp(sum(XP_TABLE[:19]),'fixture')
    app.simulation._command(AllocateAttribute('strength',4))
    app.close();old=app.state
    historical_fixture(path,12)
    app=Application.open(path,character_id=old.character_id,log=lambda _:None)
    assert app.state == old and not app.simulation.presets.records
    a,b,a_state,_=two_recipes(app.simulation)
    app.database.close()
    other=Application.open(path,new=True,class_id=class_id,log=lambda _:None)
    assert not other.simulation.presets.records
    other.simulation._command(ApplyBuildPreset(a.id))
    assert other.simulation.events.views()[-1].type == 'preset_rejected'
    other.database.close()
    reader=Application.open(path,character_id=old.character_id,log=lambda _:None)
    assert reader.simulation.presets.records == (a,b)
    assert reader.simulation.attributes.allocations == b.attribute_allocations
    reader.simulation._command(ApplyBuildPreset(a.id))
    assert active(reader.simulation) == a_state
    reader.close()


def test_future_invalid_content_preserved_on_load_and_resave(tmp_path):
    app=Application.open(tmp_path/'x.db',new=True,log=lambda _:None)
    a=save(app.simulation)
    unknown=replace(a,skill_ranks=a.skill_ranks+(('removed_content',3),))
    app.simulation.presets.records=(unknown,)
    assert app.save()
    app.database.close()
    reader=Application.open(tmp_path/'x.db',log=lambda _:None)
    before=active(reader.simulation)
    view,=reader.simulation.snapshot().build_presets
    assert not view.valid and 'removed_content' in view.reason
    reader.simulation._command(ApplyBuildPreset(a.id))
    assert active(reader.simulation)==before and reader.simulation.presets.records==(unknown,)
    assert reader.close()
    fresh=Application.open(tmp_path/'x.db',log=lambda _:None)
    assert fresh.state.build_presets==(unknown,)
    fresh.database.close()


@pytest.mark.parametrize('operation', ['save','rename','overwrite','apply','delete'])
def test_manual_python_command_parity_and_cancellation(operation):
    game=game_for();recipe=save(game)
    panel=BuildPanel(open=True,presets_tab=True)
    api=PlayerAPI(game.snapshot,game.commands.submit)
    def key(k): panel.handle(pygame.event.Event(pygame.KEYDOWN,key=k),game.snapshot(),game.commands.submit)
    if operation in ('save','rename'):
        key(pygame.K_n if operation=='save' else pygame.K_F2)
        panel.name_text='New'
        key(pygame.K_ESCAPE)
        assert not game.commands.pending()
        key(pygame.K_n if operation=='save' else pygame.K_F2)
        panel.name_text='New'
        key(pygame.K_RETURN)
    else:
        key({'overwrite':pygame.K_o,'apply':pygame.K_RETURN,'delete':pygame.K_DELETE}[operation])
        assert not game.commands.pending()
        key(pygame.K_ESCAPE)
        assert not game.commands.pending()
        key({'overwrite':pygame.K_o,'apply':pygame.K_RETURN,'delete':pygame.K_DELETE}[operation]);key(pygame.K_RETURN)
    manual,=game.commands.drain()
    if operation=='save': api.save_build_preset('New')
    elif operation=='rename': api.rename_build_preset(recipe.id,'New')
    else: getattr(api,operation+'_build_preset')(recipe.id)
    assert game.commands.drain()==(manual,)


@pytest.mark.parametrize('class_id',CLASSES)
def test_panel_render_tabs_and_unicode_input(class_id):
    pygame.font.init()
    game=game_for(class_id);two_recipes(game)
    panel=BuildPanel(open=True)
    key=lambda k:pygame.event.Event(pygame.KEYDOWN,key=k)
    panel.handle(key(pygame.K_TAB),game.snapshot(),game.commands.submit)
    assert panel.attributes_tab
    panel.handle(key(pygame.K_TAB),game.snapshot(),game.commands.submit)
    assert panel.presets_tab
    panel.handle(key(pygame.K_n),game.snapshot(),game.commands.submit)
    panel.handle(pygame.event.Event(pygame.TEXTINPUT,text='防禦'),game.snapshot(),game.commands.submit)
    panel.handle(key(pygame.K_b),game.snapshot(),game.commands.submit)
    assert panel.naming and panel.name_text=='防禦'
    panel.draw(pygame.Surface((480,270)),game.snapshot(),pygame.font.Font(None,12))
    panel.handle(key(pygame.K_ESCAPE),game.snapshot(),game.commands.submit)
    assert not panel.naming
    surface=pygame.Surface((480,270));font=pygame.font.Font(None,12)
    panel.handle(key(pygame.K_RETURN),game.snapshot(),game.commands.submit)
    for _ in range(12):
        panel.draw(surface,game.snapshot(),font)
        panel.handle(key(pygame.K_DOWN),game.snapshot(),game.commands.submit)
    assert not game.commands.pending()
    panel.handle(key(pygame.K_ESCAPE),game.snapshot(),game.commands.submit)
    panel.handle(key(pygame.K_o),game.snapshot(),game.commands.submit);panel.draw(surface,game.snapshot(),font)
    panel.handle(key(pygame.K_ESCAPE),game.snapshot(),game.commands.submit)
    panel.handle(key(pygame.K_DELETE),game.snapshot(),game.commands.submit);panel.draw(surface,game.snapshot(),font)


def test_public_runtime_snapshot_reuse_and_held_old_views(tmp_path):
    game=game_for();a,b,_,_=two_recipes(game)
    snapshot=game.snapshot;reads=[0]
    def counted(): reads[0]+=1;return snapshot()
    game.snapshot=counted;scriptfall.bind(game)
    source=tmp_path/'f1_1.py'
    source.write_text(f'''from scriptfall import player
old = None
def update():
    global old
    if old is None:
        old = player.build_presets()
        assert not old[0].matches_current
        preview = player.preview_build_preset("{a.id}")
        assert preview.valid
        player.apply_build_preset("{a.id}")
        assert not player.build_presets()[0].matches_current
    else:
        assert not old[0].matches_current
        assert player.build_presets()[0].matches_current
''')
    runtime=ScriptRuntime(source,game.logs.append)
    runtime.update();assert not runtime.last_error and reads[0]==1
    game.tick();runtime.update();assert not runtime.last_error and reads[0]==2


def test_preview_current_equipment_and_no_persistence_or_revision(tmp_path):
    app=Application.open(tmp_path/'x.db',new=True,log=lambda _:None)
    game=app.simulation;game.grant_xp(sum(XP_TABLE[:19]),'fixture')
    a,b,_,_=two_recipes(game)
    game.player.stats.set_equipment_modifiers((StatModifier('strength',flat=20),StatModifier('max_health',percent=.3)))
    state=game.snapshot()
    before=(active(game),app._revision,app.pending_save,game.events.views(),game.rng.getstate())
    for _ in range(4):
        preview=preview_preset(state,a.id)
    assert (active(game),app._revision,app.pending_save,game.events.views(),game.rng.getstate())==before
    game._command(ApplyBuildPreset(a.id))
    assert game.player.stats.derived==preview.after
    app.database.close()


@pytest.mark.parametrize('payload', [
    '{}', '[]', '{"version":1,"version":1,"allocations":[],"ranks":[],"slots":[]}',
    '{"version":1,"allocations":[],"ranks":[["slash",true]],"slots":[null,null,null,null]}',
    '{"version":1,"allocations":[],"ranks":[["slash",1],["slash",2]],"slots":[null,null,null,null]}',
])
def test_structurally_corrupt_payload_rejected(tmp_path,payload):
    path=tmp_path/'x.db'
    app=Application.open(path,new=True,log=lambda _:None);save(app.simulation);app.database.close()
    with sqlite3.connect(path) as db: db.execute('UPDATE build_presets SET payload_json=?',(payload,))
    with pytest.raises(PersistenceError): Application.open(path,log=lambda _:None)


@pytest.mark.parametrize('command', [SaveBuildPreset(None),RenameBuildPreset(1,'Name'),
    OverwriteBuildPreset(None),ApplyBuildPreset([]),DeleteBuildPreset(True)])
def test_malformed_transport(command):
    with pytest.raises(TypeError): CommandQueue().submit(command)


def test_stale_preview_after_delete_and_rename_conflicts():
    game=game_for();a=save(game);b=save(game,'Other')
    old=game.snapshot();assert preview_preset(old,a.id).valid
    game._command(RenameBuildPreset(b.id,'BUILD A'))
    assert game.presets.records==(a,b)
    game._command(DeleteBuildPreset(a.id))
    before=active(game)
    game._command(ApplyBuildPreset(a.id))
    assert active(game)==before and game.presets.records==(b,)
    assert preview_preset(old,a.id).valid


def test_unlock_duplicate_and_overbudget_specific_rejections():
    game=game_for(level=1);original=save(game)
    for change,reason in [
        ({'skill_ranks':tuple(sorted(dict(original.skill_ranks,slash=4).items()))},'budget'),
        ({'skill_slots':('charge','slash','whirlwind','war_cry')},'requires level'),
        ({'skill_slots':('slash','slash',None,None)},'Invalid skill build')]:
        invalid=replace(original,**change);game.presets.records=(invalid,)
        assert reason in preview_preset(game.snapshot(),invalid.id).reason
        old=active(game);game._command(ApplyBuildPreset(invalid.id));assert active(game)==old


@pytest.mark.parametrize('class_id',CLASSES)
def test_three_character_fresh_process_roundtrip(tmp_path,class_id):
    path=tmp_path/'x.db'
    ids=[]
    for _ in range(3):
        app=Application.open(path,new=True,class_id=class_id,log=lambda _:None)
        app.simulation.grant_xp(sum(XP_TABLE[:19]),'fixture')
        a,b,_,_=two_recipes(app.simulation)
        ids.append((app.state.character_id,a.id,b.id))
        app.close()
    code='''import sys,json
from scriptfall.application import Application
from scriptfall.scripting.api import PlayerAPI
for identity,a_id,b_id in json.loads(sys.argv[2]):
    app=Application.open(sys.argv[1],character_id=identity,log=lambda _:None)
    game=app.simulation
    assert tuple(p.id for p in game.presets.records)==(a_id,b_id)
    api=PlayerAPI(game.snapshot,game.commands.submit)
    preview=api.preview_build_preset(a_id)
    api.apply_build_preset(a_id)
    app.tick()
    assert game.presets.records[0].attribute_allocations==game.attributes.allocations
    assert game.player.stats.derived==preview.after
    assert app.close()
'''
    subprocess.run([sys.executable,'-c',code,str(path),json.dumps(ids)],check=True)
    for identity,a_id,_ in ids:
        app=Application.open(path,character_id=identity,log=lambda _:None)
        assert app.simulation.snapshot().build_presets[0].matches_current
        app.database.close()
