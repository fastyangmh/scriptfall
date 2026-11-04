"""Phase 2 geometry, timing, bounded support and population contracts."""
from dataclasses import FrozenInstanceError
import pytest
from tests.support.dungeon import arena, terrain, apis
from scriptfall.game.dungeon.generation import DungeonGenerator, MonsterPlacement
from scriptfall.game.dungeon.themes import ENCOUNTERS, DUNGEON_THEMES
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.monsters.ai import SLAM_WARNING, SUPPORT_WARNING, SUPPORT_DURATION
from scriptfall.game.combat.effects import StatusEffect, advance_effects
from scriptfall.game.skills import DamageType


def add(game, kind, cell, identity=101):
    enemy = spawn_monster(identity, MonsterPlacement(kind, cell, 0), game.world.terrain)
    game.enemies.append(enemy)
    return enemy


def advance(game, seconds):
    for _ in range(round(seconds * 60)):
        game.ai.update(game, 1 / 60)


@pytest.mark.parametrize('dodge', [False, True])
def test_slam_locks_area_and_warns_before_central_damage(dodge):
    game = arena()
    enemy = add(game, 'crypt_mauler', (3, 2))
    hp = game.player.hp
    calls = []
    damage = game.enemy_damage
    def record(*args):
        calls.append(args)
        return damage(*args)
    game.enemy_damage = record
    game.ai.update(game, 1 / 60)
    warning = game.snapshot().hazards[0]
    assert warning.position == (enemy.x, enemy.y)
    assert warning.radius == enemy.reach == 26
    assert warning.duration == warning.remaining == SLAM_WARNING
    assert warning.label == 'SLAM' and warning.damage_type == DamageType.PHYSICAL
    with pytest.raises(FrozenInstanceError):
        warning.radius = 100
    advance(game, SLAM_WARNING - 1 / 60)
    assert game.player.hp == hp and not calls
    if dodge:
        game.player.x, game.player.y = game.world.terrain.center((1, 4))
    game.ai.update(game, 1 / 60)
    assert bool(calls) is not dodge
    assert (game.player.hp < hp) is not dodge
    assert not game.snapshot().hazards
    assert game.ai.brains[enemy.id].special_cooldown == 4
    advance(game, 3.9)
    assert not game.ai.hazards(game)
    assert warning.remaining == SLAM_WARNING  # Detached historical snapshot.


def test_door_blocks_slam_and_new_role_acquisition():
    game = arena()
    game.world.terrain = terrain(('########', '#......#', '#..D...#', '#......#', '#......#', '########'))
    from scriptfall.game.dungeon.world import WorldObject
    game.world.objects['door'] = WorldObject('door', 'door', 'Door', (3, 2), 'closed')
    enemy = add(game, 'crypt_mauler', (4, 2))
    advance(game, 2)
    assert game.ai.brains[enemy.id].special_position is None
    game.world.objects['door'].state = 'open'
    game.player.x, game.player.y = game.world.terrain.center((3, 2))
    game.ai.update(game, 1 / 60)
    hp = game.player.hp
    game.world.objects['door'].state = 'closed'
    advance(game, SLAM_WARNING)
    assert game.player.hp == hp


@pytest.mark.parametrize('kind', ['crypt_mauler', 'ember_cantor'])
def test_source_death_and_transition_cancel_preparation(kind):
    game = arena()
    enemy = add(game, kind, (3, 2))
    game.ai.update(game, 1 / 60)
    enemy.hp = 0
    hp = game.player.hp
    advance(game, 2)
    assert game.player.hp == hp
    assert not game.snapshot().hazards
    assert game.ai.brains[enemy.id].special_position is None
    live = add(game, kind, (3, 2), 102)
    game.ai.update(game, 1 / 60)
    assert game.ai.brains[live.id].special_position is not None
    game.player.hp = 0
    game.recover_from_death()
    assert game.world.kind == 'town'
    assert not game.ai.brains and not game.ai.hazards(game)
    assert not game.enemies


def test_support_is_bounded_nonstacking_expiring_and_has_no_hidden_source_id():
    game = arena()
    cantor = add(game, 'ember_cantor', (3, 2))
    allies = [add(game, 'imp', cell, 102+i) for i, cell in enumerate(((3, 3), (4, 2), (4, 3)))]
    add(game, 'ash_tyrant', (4, 4), 110)
    game.ai.update(game, 1 / 60)
    assert any(e.id == 'ember_chant' for e in cantor.view().effects)
    advance(game, SUPPORT_WARNING - 1 / 60)
    assert not any(e.effects for e in allies)
    advance(game, 1 / 60)
    affected = [e for e in allies if e.effects]
    assert [e.id for e in affected] == [102, 103]
    assert not game.enemies[-1].effects
    for ally in affected:
        effect = ally.effects[0]
        assert effect.id == 'ember_haste' and effect.remaining == SUPPORT_DURATION
        assert effect.source == 'ember_chant'
        base = ally.stats.base
        # Force a second completed chant: refresh one ID instead of stacking.
        brain = game.ai.brains[cantor.id]
        brain.special_cooldown = 0
        game.ai.update(game, 1 / 60)
        advance(game, SUPPORT_WARNING)
        assert len(ally.effects) == 1 and ally.stats.base == base
        cantor.hp = 0
        advance_effects(ally, SUPPORT_DURATION)
        assert not ally.effects and ally.stats.base == base


@pytest.mark.parametrize('kind', ['crypt_mauler', 'ember_cantor'])
def test_hidden_special_has_no_hazards_events_or_enemy_view(kind):
    game = arena()
    enemy = add(game, kind, (5, 2))
    game.world.discovered.clear()
    game.world.terrain = terrain(('########', '#..#...#', '#..#...#', '#..#...#', '#..#...#', '########'))
    game.ai.update(game, 1 / 60)
    player, world = apis(game)
    assert not world.enemies() and not world.hazards()
    assert not game.events.views()
    assert game.ai.brains[enemy.id].special_position is None


@pytest.mark.parametrize('theme', tuple(DUNGEON_THEMES))
@pytest.mark.parametrize('tier', [1, 2, 3, 6, 10])
@pytest.mark.parametrize('seed', [7, 123, 12345])
def test_encounter_population_eligibility_geometry_and_determinism(theme, tier, seed):
    layout = DungeonGenerator(seed, tier=tier, theme=theme).generate()
    assert layout == DungeonGenerator(seed, tier=tier, theme=theme).generate()
    allowed = set(DUNGEON_THEMES[theme].spawn_pool) | {id for e in ENCOUNTERS
        if e.theme == theme and e.minimum_tier <= tier for id in e.members}
    rooms = [r for r in layout.rooms if r.id not in (layout.start_room, layout.boss_room)]
    for room in rooms:
        members = [m for m in layout.monsters if m.room_id == room.id]
        assert 2 <= len(members) <= (4 if tier >= 8 else 3)
        assert len({m.cell for m in members}) == len(members)
        assert all(layout.terrain.can_stand(*layout.terrain.center(m.cell), frozenset()) for m in members)
        assert all(m.monster_id in allowed for m in members)
        assert sum(m.monster_id in ('crypt_mauler', 'ember_cantor') for m in members) <= 1
        assert all(m.monster_id not in ('crypt_mauler', 'ember_cantor') for m in members if m.elite)
    assert not any(m.room_id == layout.start_room for m in layout.monsters)
    assert not any(m.monster_id in ('crypt_mauler', 'ember_cantor') for m in layout.monsters if m.room_id == rooms[0].id)


def test_slam_uses_counter_without_recursive_rewards():
    from scriptfall.game.combat.damage import DamageRequest
    from scriptfall.game.combat.actions import apply_damage
    game = arena('martial_artist')
    enemy = add(game, 'crypt_mauler', (3, 2))
    enemy.hp = 1
    game.player.effects.append(StatusEffect('counter_ready', 2, 0, 2, 1))
    game.ai.update(game, 1 / 60)
    advance(game, SLAM_WARNING)
    assert enemy.hp == 0
    assert enemy.id in game._rewarded_monsters
    assert enemy.id in game._processed_deaths
    assert len([e for e in game.events.views() if e.type == 'counter_triggered']) == 1
    gold = tuple(game.items.ground)
    xp = game.progression.xp
    event = apply_damage(DamageRequest(0, enemy.id, DamageType.PHYSICAL, 999), game.player, enemy, game.rng)
    game._record_damage(event)
    advance(game, 10)
    assert tuple(game.items.ground) == gold and game.progression.xp == xp
    assert len([e for e in game.events.views() if e.type == 'enemy_died']) == 1


def test_haste_moves_through_collision_and_slow_takes_precedence():
    game = arena()
    ally = add(game, 'imp', (3, 2))
    ally.effects.append(StatusEffect('ember_haste', 3, 'ember_chant', 3, 1.25))
    ally.effects.append(StatusEffect('poison', 3, 0, 3, 1))
    ally.effects.append(StatusEffect('burn', 3, 0, 3, 1))
    x = ally.x
    game._move(ally, 100, 0, .1)
    assert ally.x - x == pytest.approx(ally.speed * 1.25 * .1)
    ally.effects.append(StatusEffect('frost_slow', 2, 0, 2, .5))
    x = ally.x
    game._move(ally, 100, 0, .1)
    assert ally.x - x == pytest.approx(ally.speed * .5 * .1)
    for _ in range(100):
        game._move(ally, 100, 0, .1)
    assert game.world.terrain.can_stand(ally.x, ally.y, game.world.closed_doors)


@pytest.mark.parametrize('class_id,skill', [('ranger', 'dash'), ('rogue', 'shadowstep')])
def test_mobility_can_leave_fixed_slam(class_id, skill):
    from scriptfall.game.commands import CastSkill
    game = arena(class_id)
    from scriptfall.game.combat.actions import SkillBook
    game.skills = SkillBook(game.class_definition.skills, class_id=class_id)
    enemy = add(game, 'crypt_mauler', (3, 2))
    from scriptfall.game.commands import LearnSkill, EquipSkill
    game.grant_xp(5000, 'declared mobility fixture')
    if skill not in game.skills.ranks:
        game.skills.execute(LearnSkill(skill), in_town=True)
    game.skills.execute(EquipSkill(skill, 0), in_town=True)
    game.player.stats.resource = game.player.stats.derived.max_resource
    game.ai.update(game, 1 / 60)
    warning = game.ai.hazards(game)[0]
    if skill == 'dash':
        game._cast(CastSkill(skill, position=game.world.terrain.center((1, 4))))
    else:
        target = add(game, 'skeleton', (1, 4), 102)
        target.cooldown = 100  # Isolate the avoided slam from the mobility target's attack.
        game._cast(CastSkill(skill, target_id=target.id))
    assert game.player.distance(enemy) > warning.radius
    hp = game.player.hp
    advance(game, SLAM_WARNING)
    assert game.player.hp == hp
