"""F2 costs, live gates, old effects, high-rank recipes and pure observations."""
import pytest
from scriptfall.game.skills import SKILLS, EXPANSION_ACTIVES, F19_SKILLS, rank_point_cost
from scriptfall.game.classes import CLASSES
from scriptfall.game.combat.actions import SkillBook
from scriptfall.game.commands import UpgradeSkill, RespecSkills
from scriptfall.game.presets import BuildPreset, resolve_build
from uuid import uuid4

@pytest.mark.parametrize('skill', SKILLS.values(), ids=lambda s:s.id)
def test_all_rank_steps_bounded_and_meaningful(skill):
    previous = skill.at_rank(5)
    for rank in range(6,11):
        current = skill.at_rank(rank)
        assert current != previous
        assert current.resource_cost >= 0 and current.cooldown >= 0
        assert current.hits == previous.hits and current.chain_jumps == previous.chain_jumps
        assert current.counter_window <= 1.75
        assert current.passive_value >= previous.passive_value
        previous = current

@pytest.mark.parametrize('class_id', CLASSES)
@pytest.mark.parametrize('rank,level,cost', [(6,21,2),(7,25,2),(8,30,3),(9,35,3),(10,40,4)])
def test_gate_cost_atomic_and_refund(class_id,rank,level,cost):
    starter = CLASSES[class_id].skills
    s = starter[0]
    ranks = dict.fromkeys(starter,1); ranks[s] = rank-1
    spent = sum(rank_point_cost(n) for n in range(2,rank))
    book = SkillBook(starter,level=level-1,class_id=class_id,ranks=ranks,
                     skill_points=2*(level-1)-spent)
    before = (dict(book.ranks), book.skill_points)
    with pytest.raises(ValueError, match='requires level'):
        book.execute(UpgradeSkill(s),in_town=True)
    assert before == (book.ranks,book.skill_points)
    book.level = level; book.skill_points += 2
    available = book.skill_points
    book.execute(UpgradeSkill(s),in_town=True)
    assert book.skill_points == available-cost
    book.validate_build()
    book.execute(RespecSkills(),in_town=True)
    assert book.skill_points == 2*level and book.ranks[s] == 1

@pytest.mark.parametrize('class_id', CLASSES)
def test_four_rank_ten_build_and_recipe(class_id):
    starter = CLASSES[class_id].skills
    ranks = dict.fromkeys(starter,1)
    for s in starter[:4]: ranks[s] = 10
    remaining = 80-18*len(starter[:4])
    book = SkillBook(starter,level=40,class_id=class_id,ranks=ranks,skill_points=remaining)
    owner=str(uuid4())
    recipe=BuildPreset(str(uuid4()),'High',owner,class_id,(('strength',0),('dexterity',0),('intelligence',0)),tuple(ranks.items()),tuple(starter[:4])+ (None,)*max(0,4-len(starter)))
    assert resolve_build(recipe,owner,class_id,40).skill_points == remaining
    with pytest.raises(ValueError,match='requires level 40'):
        resolve_build(recipe,owner,class_id,39)
    book.skill_points = 0
    view=book.catalog_views()[0]
    assert view.next_rank is None and view.upgrade_reason == 'Maximum skill rank'


def test_insufficient_new_cost_and_preview_updates():
    book=SkillBook(CLASSES['warrior'].skills,level=21,class_id='warrior')
    book.ranks['slash']=5; book.skill_points=1
    view=book.catalog_views()[0]
    assert (view.next_rank_level,view.next_rank_cost,view.upgrade_reason)==(21,2,'Insufficient skill points')
    with pytest.raises(ValueError,match='Insufficient'):
        book.execute(UpgradeSkill('slash'),in_town=True)
    assert book.ranks['slash']==5 and book.skill_points==1
    book.skill_points=2
    assert book.catalog_views()[0].upgrade_reason==''

@pytest.mark.parametrize('power_id', ['binding_cover','pulse_reserves'])
@pytest.mark.parametrize('rank', [1,5,10])
def test_new_power_trigger_refresh_no_recursion(power_id,rank):
    from scriptfall.game.items.powers import LEGENDARY_POWERS
    from scriptfall.game.combat.legendary import LegendaryEffects
    from scriptfall.game.commands import CastSkill
    from scriptfall.game.simulation import Simulation
    power=LEGENDARY_POWERS[power_id]
    game=Simulation(power.class_id,start='town')
    effects=LegendaryEffects(power.class_id); effects.active=(power,)
    skill=SKILLS[power.skill_id].at_rank(rank)
    target=game.player
    assert effects.after_cast(CastSkill(skill.id),skill,target,(target,),[target])==()
    assert not target.effects
    for _ in range(2):
        assert effects.after_cast(CastSkill(skill.id),skill,target,(target,target),[target])==()
        assert len(target.effects)==1
        assert target.effects[0].remaining==power.duration
    assert effects.prepare(skill,target)==skill
    before=tuple(target.effects)
    other=SKILLS[CLASSES[power.class_id].skills[0]]
    effects.after_cast(CastSkill(other.id),other,target,(target,target),[target])
    assert tuple(target.effects)==before

@pytest.mark.parametrize('class_id', CLASSES)
def test_high_rank_save_fresh_reader_and_atomic_preset(tmp_path,class_id):
    from scriptfall.application import Application
    from scriptfall.game.progression import XP_TABLE
    from scriptfall.game.commands import SaveBuildPreset, ApplyBuildPreset
    app=Application.open(tmp_path/'f2.db',new=True,class_id=class_id,log=lambda _:None)
    game=app.simulation
    game.grant_xp(sum(XP_TABLE[:39]),'fixture')
    s=game.skills.skill_ids[0]
    for _ in range(9): game._command(UpgradeSkill(s))
    assert game.skills.ranks[s]==10
    game._command(SaveBuildPreset('Ten'))
    recipe=game.presets.records[0]
    game._command(RespecSkills())
    game.player.hp=17; game.player.stats.resource=9
    game.presets.persist=lambda:False
    game._command(ApplyBuildPreset(recipe.id))
    assert game.skills.ranks[s]==1 and game.player.hp==17 and game.player.stats.resource==9
    game.presets.persist=lambda:app.save(transaction=True)
    # Fresh reader uses the successfully persisted recipe and high-rank snapshot.
    app.save()
    loaded=Application.open(tmp_path/'f2.db',log=lambda _:None)
    loaded.simulation._command(ApplyBuildPreset(recipe.id))
    assert loaded.simulation.skills.ranks[s]==10
    loaded.save()
    reader=Application.open(tmp_path/'f2.db',log=lambda _:None)
    assert reader.simulation.skills.ranks[s]==10 and reader.simulation.skills.skill_points==62
    import subprocess, sys
    subprocess.run([sys.executable,'-c',
        'from scriptfall.application import Application; import sys; '
        'a=Application.open(sys.argv[1],log=lambda _:None); '
        'assert a.simulation.skills.ranks[sys.argv[2]]==10; '
        'assert a.simulation.skills.skill_points==62; a.close()',str(tmp_path/'f2.db'),s],check=True)

@pytest.mark.parametrize('power_id,base', [('binding_cover','short_bow'),('pulse_reserves','oak_staff')])
def test_new_library_item_roundtrip_and_invalid_target(tmp_path,power_id,base):
    from random import Random
    from scriptfall.application import Application
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.items.models import Rarity
    from scriptfall.game.items.powers import LEGENDARY_POWERS
    from scriptfall.game.commands import SalvageItem, ApplyLegendaryPower
    app=Application.open(tmp_path/'powers.db',new=True,class_id=LEGENDARY_POWERS[power_id].class_id,log=lambda _:None)
    game=app.simulation
    game.player.x,game.player.y=(120,104)
    items=[generate_item(base,Rarity.LEGENDARY,30,Random(n),power_weights=((power_id,1),)) for n in (1,2)]
    for item in items: game.items.inventory.add(item)
    game._command(SalvageItem(items[0].id))
    assert power_id in game.crafting.unlocked
    before=(dict(game.crafting.balances),game.items.inventory.get(items[1].id))
    game._command(ApplyLegendaryPower('missing-item',power_id))
    assert before==(game.crafting.balances,game.items.inventory.get(items[1].id))
    app.save()
    reader=Application.open(tmp_path/'powers.db',log=lambda _:None)
    assert power_id in reader.simulation.crafting.unlocked
    assert reader.simulation.items.inventory.get(items[1].id)==items[1]


def test_capped_passive_preview_pure_and_countdown_separate():
    from scriptfall.game.simulation import Simulation
    from scriptfall.game.progression import Progression
    from scriptfall.game.commands import LearnSkill, EquipSkill
    from scriptfall.game.stats import StatModifier
    game=Simulation('ranger',start='town',progression=Progression(40))
    book=game.skills
    book.execute(LearnSkill('keen_eye'),in_town=True)
    book.execute(EquipSkill('keen_eye',1),in_town=True)
    for _ in range(4): book.execute(UpgradeSkill('keen_eye'),in_town=True)
    game.player.stats.recalculate((StatModifier('critical_chance',flat=1),))
    game.sync_effect_stats()
    for _ in range(4): book.execute(UpgradeSkill('basic_shot'),in_town=True)
    book.cooldowns['basic_shot']=1.23
    before=(dict(book.ranks),book.skill_points,game.player.hp,game.player.stats.resource,
            tuple(game.events.views()),game.rng.getstate())
    view=next(v for v in book.catalog_views(game.player,game.powers,game.sets) if v.id=='keen_eye')
    assert view.next_effective_stats.critical_chance==1
    assert view.capped_stat_fields==('critical_chance',)
    assert before==(book.ranks,book.skill_points,game.player.hp,game.player.stats.resource,
                    tuple(game.events.views()),game.rng.getstate())
    active=book.catalog_views(game.player,game.powers,game.sets)[0]
    assert active.remaining_cooldown==1.23 and active.next_effective_cooldown<active.effective_cooldown

@pytest.mark.parametrize('power_id', ['binding_cover','pulse_reserves'])
@pytest.mark.parametrize('victims', [1,2])
@pytest.mark.parametrize('rank', [1,10])
def test_new_power_authoritative_cast_and_visibility(power_id,victims,rank):
    from scriptfall.game.items.powers import LEGENDARY_POWERS
    from scriptfall.game.simulation import Simulation
    from scriptfall.game.progression import Progression
    from scriptfall.game.commands import LearnSkill, EquipSkill, CastSkill
    from scriptfall.game.models import Entity
    from scriptfall.game.stats import Stats,CharacterStats
    from scriptfall.game.combat.actions import cast_skill
    power=LEGENDARY_POWERS[power_id]
    game=Simulation(power.class_id,start='town',progression=Progression(40))
    book=game.skills
    book.execute(LearnSkill(power.skill_id),in_town=True)
    for _ in range(rank-1):book.execute(UpgradeSkill(power.skill_id),in_town=True)
    book.execute(EquipSkill(power.skill_id,0),in_town=True)
    game.powers.active=(power,)
    enemies=[Entity(i+1,'Visible dummy',game.player.x+10,game.player.y+i,
            CharacterStats(Stats(max_health=100000))) for i in range(victims)]
    command=CastSkill(power.skill_id,target_id=1) if power_id=='binding_cover' else CastSkill(power.skill_id)
    events=cast_skill(command,game.player,enemies,book,game.rng,powers=game.powers)
    assert len(events)==victims
    assert any(e.id=='power:'+power_id for e in game.player.effects)==(victims==2)
    assert all(e.source_id!=power_id for e in events)



def test_historical_rank_one_to_five_definition_receipt():
    # Recorded from clean HEAD 709d8c7 before F2; no regenerated expected values.
    import hashlib,json
    from dataclasses import asdict
    later_fields = {'summon_type', 'summon_power', 'guard_duration', 'zone_duration', 'spacing_threshold'}
    later_skills = {skill_id for pair in F19_SKILLS.values() for skill_id in pair}
    later_skills.update(EXPANSION_ACTIVES.values())
    for class_id in ('summoner', 'knight', 'barbarian', 'assassin'):
        later_skills.update(CLASSES[class_id].active_skills)
        later_skills.update(CLASSES[class_id].passives)

    records = {}
    for skill_id, definition in SKILLS.items():
        if skill_id in later_skills:
            continue
        records[skill_id] = []
        for rank in range(1, 6):
            record = asdict(definition.at_rank(rank))
            # Historical rank definitions must not acquire later targeting or fork effects.
            for addition in ('extra_projectiles', 'inner_radius_ratio', 'close_range'):
                assert record.pop(addition) == 0
            records[skill_id].append({key: value for key, value in record.items() if key not in later_fields})

    # GP-07/08 and the retaliation visibility review authorize these prose corrections. Assert
    # their exact new contract, then retain the original historical checksum
    # for every other field and skill; do not regenerate the expected hash.
    descriptions = {
        'heavy_strike': (
            '35% more direct damage with a skill or environmental stat buff. Triggered legendary, mobility and passive effects are excluded. Rank 3/5 gain splash radius.',
            '35% more direct damage while a skill buff is active. Rank 3/5 gain splash radius.'),
        'spirit_discipline': (
            'Jab / Palm Strike gain extra Spirit on positive hits; Spirit Burst / Turning Sweep cost less (minimum 1 before other discounts). Bonus: 1 per rank through five, +0.5 per later rank.',
            'Per rank: Jab generates +1 Spirit; Spirit Burst costs 1 less.'),
        'bulwark': (
            'Armor window; Retaliatory Guard responds to living attackers within physical sight and range.',
            'Armor window; Retaliatory Guard punishes incoming visible attackers.'),
        'counter': (
            'Next incoming hit within the window deals 35% damage; surviving players retaliate against living attackers within physical sight and range.',
            'Next incoming hit within the window deals 35% damage; retaliate against a visible attacker.'),
        'retaliatory_guard': (
            'Per rank: retaliate for 15% attack damage during Bulwark or War Cry; living attackers within physical sight and range only.',
            'Per rank: retaliate for 15% attack damage during a defensive skill buff; visible attackers only.'),
    }
    for skill_id, (current, historical) in descriptions.items():
        for record in records[skill_id]:
            assert record['description'] == current
            record['description'] = historical
    assert hashlib.sha256(json.dumps(records,sort_keys=True).encode()).hexdigest()=='15c18126f6bebda7b22e88270b79d970f7781e34afb337c9748644c58b9cac51'
