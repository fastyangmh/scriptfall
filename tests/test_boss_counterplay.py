"""Existing Boss contracts: committed warning, bounded summons, death ownership."""
from dataclasses import FrozenInstanceError

import pytest
from tests.support.dungeon import arena, apis, terrain
from scriptfall.game.combat.actions import apply_damage
from scriptfall.game.combat.damage import DamageRequest
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.dungeon.generation import MonsterPlacement
from scriptfall.game.dungeon.world import WorldObject
from scriptfall.game.monsters.ai import Brain
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.skills import DamageType


def boss_fixture(kind='ash_tyrant', class_id='warrior', level=1, tier=1, challenge=0):
    game = arena(class_id)
    boss = spawn_monster(101, MonsterPlacement(kind,(3,2),0,level=level,tier=tier,challenge=challenge),game.world.terrain)
    boss.cooldown = 100  # Isolate specials; no simulation cooldown advance below.
    game.enemies.append(boss)
    game.world.objects['exit']=WorldObject('exit','exit','Exit',(6,4),'locked')
    brain = Brain((boss.x,boss.y),ground_timer=0)
    game.ai.brains[boss.id] = brain
    return game,boss,brain


def advance(game,ticks):
    for _ in range(ticks):
        game.ai.update(game,1/60)


@pytest.mark.parametrize('level,tier,challenge',[(1,1,0),(51,10,0),(66,7,15)])
def test_blast_commits_public_aim_and_timer_at_every_selected_difficulty(level,tier,challenge):
    game,boss,brain = boss_fixture(level=level,tier=tier,challenge=challenge)
    aim = game.player.x,game.player.y
    advance(game,1)
    _,world = apis(game)
    warning = world.hazards()[0]
    assert warning.position == aim == brain.blast_position
    assert (warning.radius,warning.duration,warning.label,warning.remaining)==(32,1,'BLAST',1)
    with pytest.raises(FrozenInstanceError): warning.radius=100
    game.player.x,game.player.y = game.world.terrain.center((6,4))
    hp = game.player.hp
    advance(game,59)
    assert brain.blast_position == aim and brain.blast_remaining == pytest.approx(1/60)
    advance(game,1)
    assert brain.blast_position is None and game.player.hp == hp
    assert warning.remaining == 1  # Previously detached facts remain unchanged.
    assert world.hazards()==()


@pytest.mark.parametrize('offset,hit',[(0,True),(32,True),(32.01,False)])
def test_blast_radius_boundary_and_twice_ordinary_fire_damage(offset,hit):
    game,boss,brain = boss_fixture()
    game.player.x,game.player.y = game.world.terrain.center((2,2))
    advance(game,1)
    origin=brain.blast_position
    # Force only the final tick of an already committed warning.
    game.player.x,game.player.y = origin[0]+offset,origin[1]
    brain.blast_remaining=1/60
    hp=game.player.hp
    advance(game,1)
    assert hp-game.player.hp == pytest.approx(2*boss.damage if hit else 0)


def test_closed_door_blocks_committed_blast_without_moving_its_center():
    game,boss,brain = boss_fixture()
    game.world.terrain=terrain(('########','#..D...#','########'))
    game.world.objects={'door':WorldObject('door','door','Door',(3,1),'closed')}
    boss.x,boss.y=game.world.terrain.center((2,1))
    game.player.x,game.player.y=game.world.terrain.center((4,1))
    brain.blast_position=game.world.terrain.center((2,1))
    brain.blast_remaining=1/60
    brain.state='attack'  # An acquired warning is already active, not idle.
    hp=game.player.hp
    advance(game,1)
    assert game.player.hp==hp and brain.blast_position is None


def test_blast_has_five_seconds_after_resolution_and_allows_ordinary_attacks():
    game,boss,brain=boss_fixture()
    boss.cooldown=0
    hp=game.player.hp
    advance(game,1)
    assert game.player.hp<hp and brain.blast_position is not None
    boss.cooldown=100
    advance(game,60)
    assert brain.blast_position is None and brain.ground_timer==5
    advance(game,299)
    assert brain.blast_position is None
    advance(game,1)
    assert brain.blast_position is not None


def test_boss_death_cancels_warning_and_rewards_once():
    game,boss,brain=boss_fixture()
    advance(game,1)
    event=apply_damage(DamageRequest(0,boss.id,DamageType.PHYSICAL,10000),game.player,boss,game.rng)
    game._record_damage(event)
    hp,xp,ground=game.player.hp,game.progression.xp,tuple(game.items.ground)
    advance(game,600)
    game._record_damage(event)
    assert brain.blast_position is None and game.ai.hazards(game)==()
    assert (game.player.hp,game.progression.xp,tuple(game.items.ground))==(hp,xp,ground)
    assert game.events.count('enemy_died')==game.events.count('boss_killed')==1


def test_resolving_blast_can_kill_source_via_counter_without_duplicate_death():
    game,boss,brain=boss_fixture(class_id='martial_artist')
    advance(game,1)
    boss.hp=1
    game.player.x,game.player.y=brain.blast_position
    game.player.effects.append(StatusEffect('counter_ready',2,0,2,1))
    brain.blast_remaining=1/60
    advance(game,1)
    assert boss.hp==0 and game.events.count('counter_triggered')==1
    assert game.events.count('player_damaged')==1
    advance(game,1)
    assert brain.blast_position is None
    assert game.events.count('boss_killed')==game.events.count('enemy_died')==1


def test_counter_kill_during_blast_cancels_ready_ordinary_attack_in_same_update():
    game,boss,brain=boss_fixture(class_id='martial_artist')
    boss.hp=1
    boss.cooldown=0
    brain.state='attack'
    brain.blast_position=game.player.x,game.player.y
    brain.blast_remaining=1/60
    game.player.effects.append(StatusEffect('counter_ready',2,0,2,1))
    advance(game,1)
    assert boss.hp==0
    assert game.events.count('counter_triggered')==1
    assert game.events.count('player_damaged')==1
    assert boss.cooldown==0
    assert brain.blast_position is None


def test_counter_kill_during_warden_attack_cancels_due_summons_in_same_update():
    game,boss,brain=boss_fixture('grave_warden',class_id='martial_artist')
    boss.hp=1
    boss.cooldown=0
    # Isolate ordinary Phase-2 combat from transition/cleave preparation.
    brain.phase=2
    brain.phase_strike_timer=100
    brain.summon_timer=0
    game.player.effects.append(StatusEffect('counter_ready',2,0,2,1))
    advance(game,1)
    assert boss.hp==0 and game.events.count('counter_triggered')==1
    assert brain.summons==0 and game.enemies==[boss]
    assert not any(e.type=='boss_ability' and e.data.get('ability')=='summon'
                   for e in game.events.views())


def test_warden_lifetime_summon_cap_includes_dead_adds_and_source_death_stops_spawning():
    game,boss,brain=boss_fixture('grave_warden')
    # Test clocks independently of ordinary attacks by observing AI directly.
    advance(game,119)
    assert brain.summons==0
    advance(game,1)
    assert brain.summons==2
    for enemy in game.enemies[1:]: enemy.hp=0
    advance(game,600)
    assert brain.summons==6
    for enemy in game.enemies[1:]: enemy.hp=0
    advance(game,600)
    assert brain.summons==6 and len(game.enemies)==7
    boss.hp=0
    advance(game,600)
    assert brain.summons==6


def test_hidden_warning_not_exposed_and_reading_does_not_advance_ai():
    game,boss,brain=boss_fixture()
    advance(game,1)
    game.world.terrain=terrain(('########','#..#...#','#..#...#','########'))
    game.player.x,game.player.y=game.world.terrain.center((1,1))
    brain.blast_position=game.world.terrain.center((5,1))
    remaining=brain.blast_remaining
    _,world=apis(game)
    for _ in range(20): assert world.hazards()==()
    assert brain.blast_remaining==remaining
