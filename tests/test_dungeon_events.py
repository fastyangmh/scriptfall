"""F5.1 choices, seeded placement, costs, completion and manual/API parity."""
from dataclasses import FrozenInstanceError
import pytest
from scriptfall.game.commands import ChooseDungeonEvent, EnterDungeon, Interact
from scriptfall.game.dungeon.events import DUNGEON_EVENTS, update_events
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.api import PlayerAPI, WorldAPI
from scriptfall.ui.dungeon_events import ACCEPT, LEAVE, event_click


def event_game(effect='blood_altar', seed=123):
    game = Simulation(start='town', seed=seed)
    game.commands.submit(EnterDungeon(seed=seed))
    game.tick()
    obj = next(o for o in game.world.objects.values() if o.kind == 'event')
    obj.effect = effect
    obj.name = DUNGEON_EVENTS[effect].name
    game.enemies.clear()
    game.player.x, game.player.y = game.world.terrain.center(obj.cell)
    game.world.discovered.add(obj.cell)
    game.world.changed()
    return game, obj


def decide(game, obj, choice):
    # Exercise authoritative world routing without advancing buff/combat time.
    game._command(ChooseDungeonEvent(obj.id, choice))


def test_seeded_placement_is_bounded_safe_varied_and_repeatable():
    kinds = set()
    for seed in range(30):
        game, _ = event_game(seed=seed)
        other, _ = event_game(seed=seed)
        layout = game.world.layout
        events = [o for o in layout.objects if o.kind == 'event']
        assert 1 <= len([o for o in events if o.effect not in ('elite_hunt', 'trial_chamber')]) <= 2
        assert len([o for o in events if o.effect in ('elite_hunt', 'trial_chamber')]) <= 1
        assert layout == other.world.layout
        occupied = {o.cell for o in layout.objects if o.kind != 'event'} | {m.cell for m in layout.monsters}
        for obj in events:
            kinds.add(obj.effect)
            assert obj.cell not in occupied
            room = next(r for r in layout.rooms if r.contains(obj.cell))
            assert room.id not in (layout.start_room, layout.boss_room)
            assert layout.terrain.walkable(obj.cell)
    assert kinds == set(DUNGEON_EVENTS)


def test_inspection_decline_and_replay_never_charge_or_reward():
    game, obj = event_game()
    hp = game.player.hp
    game._command(Interact(obj.id))
    assert obj.state == 'unused' and game.player.hp == hp and not game.items.ground
    decide(game, obj, 'leave')
    assert obj.state == 'used'
    decide(game, obj, 'accept')
    assert game.player.hp == hp and not game.items.ground
    assert game.events.count('dungeon_event_declined') == 1


def test_blood_cost_buff_reward_and_duplicate_guard():
    from math import ceil
    game, obj = event_game()
    hp, attack = game.player.hp, game.player.stats.derived.attack_power
    decide(game, obj, 'accept')
    assert game.player.hp == hp - ceil(game.player.max_hp * .25)
    assert game.player.stats.derived.attack_power > attack
    assert len(game.items.ground) == 2
    assert obj.state == 'used'
    first = (game.player.hp, tuple(game.items.ground))
    decide(game, obj, 'accept')
    assert (game.player.hp, tuple(game.items.ground)) == first
    assert game.events.count('dungeon_event_completed') == 1


@pytest.mark.parametrize('failure', ['health', 'range', 'undiscovered', 'dead', 'choice'])
def test_rejected_choices_leave_everything_untouched(failure):
    game, obj = event_game()
    choice = 'accept'
    if failure == 'health':
        game.player.hp = 1
    elif failure == 'dead':
        game.player.hp = 0
    elif failure == 'range':
        game.player.x += 100
    elif failure == 'undiscovered':
        game.world.discovered.remove(obj.cell)
    elif failure == 'choice':
        choice = 'maybe'
    hp = game.player.hp
    decide(game, obj, choice)
    assert obj.state == 'unused' and game.player.hp == hp
    assert not game.items.ground and not game.player.effects
    assert game.events.count('dungeon_event_started') == 0


def test_wager_insufficient_funds_determinism_and_single_charge():
    game, obj = event_game('gold_wager')
    decide(game, obj, 'accept')
    assert obj.state == 'unused' and game.economy.wallet.gold == 0
    outcomes = []
    for seed in range(12):
        pair = []
        for _ in range(2):
            game, obj = event_game('gold_wager', seed)
            game.economy.wallet.gain(100)
            decide(game, obj, 'accept')
            gold = game.economy.wallet.gold
            assert gold in (80, 140)
            decide(game, obj, 'accept')
            assert game.economy.wallet.gold == gold
            pair.append(gold)
        assert pair[0] == pair[1]
        outcomes.append(pair[0])
    assert set(outcomes) == {80, 140}


def test_ambush_reward_waits_for_all_guardians_and_only_once():
    game, obj = event_game('cursed_cache')
    decide(game, obj, 'accept')
    assert obj.state == 'active' and len(game.enemies) == 3
    assert len(set(obj.guardian_ids)) == 3 and not game.items.ground
    game.enemies[0].hp = 0
    update_events(game)
    assert obj.state == 'active' and not game.items.ground
    for enemy in game.enemies:
        enemy.hp = 0
    update_events(game)
    assert obj.state == 'used'
    ground = tuple(game.items.ground)
    update_events(game)
    assert tuple(game.items.ground) == ground
    assert game.events.count('dungeon_event_completed') == 1


def test_public_views_manual_and_api_submit_same_explicit_choices():
    game, obj = event_game()
    api = WorldAPI(game.snapshot, game.commands.submit)
    view = next(v for v in api.dungeon_events() if v.id == obj.id)
    assert view.description and tuple(c for c, _ in view.choices) == ('accept', 'leave')
    with pytest.raises(FrozenInstanceError):
        view.state = 'used'
    PlayerAPI(game.snapshot, game.commands.submit).choose_event(view, 'accept')
    consumed, manual = event_click(game.snapshot(), *ACCEPT.center)
    assert consumed and manual == game.commands.drain()[0]
    assert event_click(game.snapshot(), *LEAVE.center)[1] == ChooseDungeonEvent(obj.id, 'leave')
    decide(game, obj, 'leave')
    assert view.state == 'unused'  # Detached old snapshot.
    assert not next(v for v in api.dungeon_events() if v.id == obj.id).choices


def test_unknown_target_and_transport_types_are_rejected():
    game, obj = event_game()
    game._command(ChooseDungeonEvent('unknown', 'accept'))
    assert obj.state == 'unused'
    door = next(o for o in game.world.objects.values() if o.kind == 'door')
    game.player.x, game.player.y = game.world.terrain.center(door.cell)
    game.world.discovered.add(door.cell)
    game._command(ChooseDungeonEvent(door.id, 'accept'))
    assert door.state == 'closed'
    with pytest.raises(TypeError):
        game.commands.submit(ChooseDungeonEvent(obj.id, 1))


def test_blocked_diagonal_rejects_without_charge():
    from scriptfall.game.dungeon.maps import Tile, TileMap
    game, obj = event_game()
    game.world.terrain = TileMap(4, 4, 16, (
        (Tile.WALL,) * 4,
        (Tile.WALL, Tile.FLOOR, Tile.WALL, Tile.WALL),
        (Tile.WALL, Tile.WALL, Tile.FLOOR, Tile.WALL),
        (Tile.WALL,) * 4))
    obj.cell = (2, 2)
    game.world.discovered.add(obj.cell)
    game.player.x, game.player.y = game.world.terrain.center((1, 1))
    hp = game.player.hp
    decide(game, obj, 'accept')
    assert obj.state == 'unused' and game.player.hp == hp


def test_wager_overflow_is_atomic():
    from scriptfall.game.economy import MAX_GOLD
    from scriptfall.game.dungeon.events import event_rng
    for seed in range(30):
        game, obj = event_game('gold_wager', seed)
        if event_rng(game, obj).random() < .5:
            break
    else:
        pytest.fail('expected a seeded winning wager')
    game.economy.wallet.gain(MAX_GOLD)
    decide(game, obj, 'accept')
    assert game.economy.wallet.gold == MAX_GOLD and obj.state == 'unused'


def test_trial_guardians_use_trial_scaling_and_complete_via_tick():
    from scriptfall.game.difficulty import DUNGEON_TIERS
    game, _ = event_game()
    game.player.x, game.player.y = game.world.enter(123, game.dungeon_config, 7, challenge=15)
    obj = next(o for o in game.world.objects.values() if o.kind == 'event')
    obj.effect, obj.name = 'cursed_cache', 'Cursed Cache'
    game.enemies.clear()
    game.player.x, game.player.y = game.world.terrain.center(obj.cell)
    game.world.discovered.add(obj.cell)
    decide(game, obj, 'accept')
    assert len(game.enemies) == 3
    assert all(e.level == DUNGEON_TIERS[7].monster_levels[1] + 30 for e in game.enemies)
    for enemy in game.enemies:
        enemy.hp = 0
    game.tick()
    assert obj.state == 'used' and game.events.count('dungeon_event_completed') == 1


@pytest.mark.parametrize('effect', ['blood_altar', 'cursed_cache'])
def test_death_discards_run_event_state_and_buff(effect):
    game, obj = event_game(effect)
    decide(game, obj, 'accept')
    game.player.hp = 0
    game.tick()
    assert game.world.kind == 'town' and not game.player.effects
    assert not any(o.kind == 'event' for o in game.world.objects.values())
    before = game.events.count('dungeon_event_completed')
    update_events(game)
    assert game.events.count('dungeon_event_completed') == before


def test_decision_panel_renders_each_event_from_public_snapshot():
    import pygame
    from scriptfall.ui.dungeon_events import draw_event_choices, PANEL
    pygame.font.init()
    surface = pygame.Surface((480, 270))
    font = pygame.font.Font(None, 14)
    for effect in DUNGEON_EVENTS:
        game, _ = event_game(effect)
        draw_event_choices(surface, game.snapshot(), font)
        assert surface.get_at(PANEL.topleft)[:3] == (200, 130, 190)
