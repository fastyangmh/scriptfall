"""C1 observed facts versus commands, lifecycle and bounded presentation."""
from dataclasses import fields
import pygame
import pytest
from scriptfall.application import Application
from scriptfall.game.commands import CastSkill, UseConsumable, BuyItem, EnterDungeon, RespecSkills, UnequipSkill
from scriptfall.game.combat.actions import cast_skill
from scriptfall.game.simulation import Simulation
from scriptfall.game.stats import Stats, StatModifier
from scriptfall.ui.app import potion_hud, draw, POTION_HUD_Y
from scriptfall.ui.bindings import KEYMAP, Keymap
from scriptfall.ui.items import STAT_GROUPS, stat_value, ItemPanel
from scriptfall.ui.builds import BuildPanel
from scriptfall.ui.presentation import Presentation
from scriptfall.ui.fonts import ui_font
from tools.build_fixtures import prepare
from tools.set_measurements import setup_set


@pytest.mark.parametrize('hp,count,cd,reason', [
    (0, 0, 2, 'player is dead'), (1, 0, 0, 'consumable not owned'),
    (1, 1, 2, 'consumable on cooldown'), (None, 1, 0, 'health is full'),
    (1, 1, 0, '')])
def test_potion_observation_matches_authoritative_rejection(hp, count, cd, reason):
    game = Simulation('warrior', start='town')
    game.player.hp = game.player.max_hp if hp is None else hp
    game.consumables.quantities['health_potion'] = count
    game.consumables.cooldowns['health_potion'] = cd
    before = (game.player.hp, game.rng.getstate(), game.events.views())
    view = game.snapshot().consumables[0]
    assert (view.rejection_reason, view.ready) == (reason, not reason)
    assert before == (game.player.hp, game.rng.getstate(), game.events.views())
    game.consumables.execute(game, UseConsumable('health_potion'))
    event = game.events.views()[-1]
    assert event.type == ('consumable_rejected' if reason else 'consumable_used')
    if reason:
        assert event.data['message'] == reason
    else:
        assert game.snapshot().consumables[0].quantity == count - 1
        assert game.snapshot().consumables[0].remaining_cooldown == 30


def test_potion_purchase_expiry_death_load_and_character_isolation(tmp_path):
    app = Application.open(tmp_path / 'isolated.db', new=True, log=lambda _: None)
    game = app.simulation
    game.economy.wallet.gain(100)
    from scriptfall.game.town import NPCS
    game.player.x, game.player.y = NPCS['town:merchant'].position
    game.economy.execute(game, BuyItem('health_potion', game.economy.sequence))
    assert game.snapshot().consumables[0].quantity == 1
    game.economy.execute(game, BuyItem('health_potion', game.economy.sequence))
    game.player.hp = 1
    observed = game.snapshot().consumables[0]
    game.player.hp = game.player.max_hp
    game.consumables.execute(game, UseConsumable('health_potion'))
    assert observed.ready and game.snapshot().consumables[0].rejection_reason == 'health is full'
    game.player.hp = 1
    game.consumables.execute(game, UseConsumable('health_potion'))
    game.consumables.advance(30)
    assert game.snapshot().consumables[0].remaining_cooldown == 0
    assert game.snapshot().consumables[0].ready
    game.player.x, game.player.y = 184, 136
    game.commands.submit(EnterDungeon(123, 1)); app.tick()
    assert game.world.kind == 'dungeon'
    game.player.hp = 0; game.recover_from_death()
    assert game.snapshot().consumables[0].quantity == 1
    assert game.snapshot().consumables[0].rejection_reason == 'health is full'
    assert app.save()
    character = app.state.character_id
    app.close()
    app = Application.open(tmp_path / 'isolated.db', character_id=character, log=lambda _: None)
    assert app.simulation.snapshot().consumables[0].quantity == 1
    app.close()
    second = Application.open(tmp_path / 'isolated.db', class_id='mage', new=True, log=lambda _: None)
    assert second.simulation.snapshot().consumables[0].quantity == 0
    second.close()


def test_binding_and_complete_stats(monkeypatch):
    import scriptfall.ui.app as ui
    monkeypatch.setattr(ui, 'KEYMAP', Keymap({'use_health_potion': ('h',), 'regroup_minions': ('j',)}))
    game = Simulation('mage', start='town')
    game.player.stats.recalculate((StatModifier('poison_damage', flat=.125),
                                   StatModifier('lightning_damage', flat=.25),
                                   StatModifier('armor', flat=12)))
    state = game.snapshot()
    assert potion_hud(state.consumables[0])[0].startswith('H Potion')
    assert set(name for _, group in STAT_GROUPS for name in group) == {f.name for f in fields(Stats)}
    assert stat_value(state.stats, 'poison_damage') == '12.5%'
    assert stat_value(state.stats, 'lightning_damage') == '25.0%'
    assert stat_value(state.stats, 'cold_damage') == '0.0%'
    assert stat_value(state.stats, 'armor') == f'{state.stats.armor:.3g}'
    assert stat_value(Stats(), 'critical_damage') == '150.0%'


@pytest.mark.parametrize('name,set_id,skill_id,combo,flow', [
    ('warrior_whirlwind', 'stormforged', 'whirlwind', 0, 0),
    ('ranger_aoe', 'volleyguard', 'multishot', 0, 0),
    ('mage_fire', 'ashwalker', 'fireball', 0, 0),
    ('rogue_poison', 'venomknife', 'venom_burst', 3, 0),
    ('martial_flurry', 'flowweaver', 'flurry', 0, 3)])
def test_effective_preview_matches_successful_cast_without_side_effects(name, set_id, skill_id, combo, flow):
    game, _, _ = prepare(name)
    setup_set(game, set_id, 4)
    game.skills.mechanics.combo_points = combo
    game.skills.mechanics.flow = flow
    game.player.stats.resource = game.player.stats.derived.max_resource
    game.skills.cooldowns.clear()
    before = (game.rng.getstate(), game.events.views(), tuple(game.logs), game.player.hp,
              game.player.stats.resource, dict(game.skills.cooldowns), tuple(game.player.effects),
              game.skills.mechanics.combo_points, game.skills.mechanics.flow)
    state = game.snapshot()
    assert before == (game.rng.getstate(), game.events.views(), tuple(game.logs), game.player.hp,
              game.player.stats.resource, dict(game.skills.cooldowns), tuple(game.player.effects),
              game.skills.mechanics.combo_points, game.skills.mechanics.flow)
    view = next(v for v in state.skills if v.id == skill_id)
    assert view.effective_definition and view.rank > 1
    assert view.effective_resource_cost <= view.resource_cost
    spent = [0.]
    game.skills.mechanics.measure = lambda metric, amount: spent.__setitem__(0, spent[0] + amount) if metric == 'resource_spent' else None
    dummy = game.enemies[0]
    dummy.x, dummy.y = game.player.x + 10, game.player.y
    cast_skill(CastSkill(skill_id) if view.definition.targeting in ('around_player', 'self') else CastSkill(skill_id, target_id=dummy.id), game.player, [dummy], game.skills,
               game.rng, powers=game.powers, sets=game.sets)
    assert spent[0] == view.effective_resource_cost
    assert game.skills.cooldowns[skill_id] == view.effective_cooldown
    old_countdown = game.skills.cooldowns[skill_id]
    game.player.stats.recalculate(game.player.stats.modifiers + (StatModifier('attack_speed', flat=1),))
    updated = next(v for v in game.snapshot().skills if v.id == skill_id)
    assert updated.remaining_cooldown == old_countdown
    if updated.effective_cooldown is not None:
        assert updated.effective_cooldown < view.effective_cooldown
    assert view.remaining_cooldown == 0


def test_conditional_passive_respec_unequip_and_load(tmp_path):
    game, _, state = prepare('rogue_poison')
    original = game.snapshot()
    game.skills.mechanics.combo_points = 0
    view = next(v for v in game.snapshot().skills if v.id == 'venom_burst')
    assert view.effective_definition is None and 'Combo Points' in view.preview_reason
    passive = next(v for v in game.snapshot().skills if v.category == 'passive')
    assert passive.effective_definition is None and passive.effective_cooldown is None
    game.skills.mechanics.combo_points = 2
    old = next(v for v in game.snapshot().skills if v.id == 'venom_burst')
    game.skills.execute(UnequipSkill(passive.slot), in_town=True)
    new = next(v for v in game.snapshot().skills if v.id == 'venom_burst')
    assert old.effective_definition.poison_duration >= new.effective_definition.poison_duration
    game.skills.execute(RespecSkills(), in_town=True)
    assert all(v.rank == 1 for v in game.snapshot().skills)
    from scriptfall.persistence.mappers import restore
    loaded = restore(state)
    assert [(v.id, v.resource_cost, v.effective_resource_cost) for v in loaded.snapshot().skills] == [
        (v.id, v.resource_cost, v.effective_resource_cost) for v in original.skills]


@pytest.fixture
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy'); monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    pygame.display.init(); pygame.font.init(); pygame.display.set_mode((960, 540))
    yield
    pygame.quit()


def test_death_feedback_once_bounded_normal_return_and_reload(display):
    game = Simulation('warrior', start='town')
    presentation = Presentation(audio=False)
    presentation.update(game.snapshot())
    assert presentation.failure is None
    for index in range(8):
        game.player.x, game.player.y = 184, 136
        game.commands.submit(EnterDungeon(index, 1)); game.tick()
        game.player.hp = 0; game.recover_from_death()
        presentation.update(game.snapshot())
        feedback = presentation.failure
        assert feedback and 'unknown' in feedback[1][1]
        assert 'XP and items retained' in feedback[1][2]
        presentation.update(game.snapshot())
        assert presentation.failure is feedback
        assert len(presentation.notices) <= 3
        assert not game.enemies and not game._processed_deaths
    assert game.events.count('run_failed') == 8
    presentation.update(Simulation('warrior', start='town').snapshot())
    assert presentation.failure is None


@pytest.mark.parametrize('scale', [1, 2, 3])
def test_headless_panels_and_hud_render(display, scale, tmp_path):
    game, _, _ = prepare('mage_lightning')
    surface = pygame.Surface((480, 270)); font = ui_font()
    presentation = Presentation(audio=False)
    presentation.update(game.snapshot())
    draw(surface, game, font, False, False, presentation=presentation)
    ItemPanel(open=True, stats_page=True).draw(surface, game.snapshot(), font)
    assert font.size('lightning damage: 100.0%')[0] < 220
    from dataclasses import replace
    for reason, count, cd in [('', 1, 0), ('health is full', 1, 0),
                              ('consumable not owned', 0, 0), ('consumable on cooldown', 1, 30),
                              ('consumable not owned', 0, 30)]:
        view = replace(game.snapshot().consumables[0], rejection_reason=reason, quantity=count, remaining_cooldown=cd)
        assert font.size(potion_hud(view)[1])[0] <= 110
    assert POTION_HUD_Y[1] + font.render('Ready', False, 'white').get_bounding_rect().bottom <= 210
    BuildPanel(open=True).draw(surface, game.snapshot(), font)
    from scriptfall.ui.display import DisplayTransform
    window = pygame.Surface((480 * scale, 270 * scale))
    transform = DisplayTransform((480, 270), window.get_size())
    transform.draw(surface, window)
    assert transform.scale == scale


def test_observation_reuses_views_and_preserves_pending_save(tmp_path):
    app = Application.open(tmp_path / 'isolated.db', new=True, log=lambda _: None)
    before = (app._revision, app._persisted_revision, app._retry_at,
              app.simulation.rng.getstate(), app.simulation.events.views(),
              app.simulation.commands.pending())
    first, second = app.simulation.snapshot(), app.simulation.snapshot()
    assert all(a is b for a, b in zip(first.skill_catalog, second.skill_catalog))
    assert before == (app._revision, app._persisted_revision, app._retry_at,
              app.simulation.rng.getstate(), app.simulation.events.views(),
              app.simulation.commands.pending())
    app.close()


def test_successful_return_has_no_failure_and_known_damage_feedback(display):
    from scriptfall.game.commands import ExitDungeon
    from scriptfall.game.combat.damage import DamageEvent
    from scriptfall.game.skills import DamageType
    game = Simulation('warrior', start='town')
    presentation = Presentation(audio=False)
    game.player.x, game.player.y = 184, 136
    game.commands.submit(EnterDungeon(123, 1)); game.tick()
    presentation.update(game.snapshot())
    portal = next(o for o in game.world.objects.values() if o.kind == 'exit')
    portal.state = 'active'
    game.player.x, game.player.y = game.world.terrain.center(portal.cell)
    game.world_actions.execute(ExitDungeon())
    presentation.update(game.snapshot())
    assert presentation.failure is None and game.events.count('run_failed') == 0
    game.player.x, game.player.y = 184, 136
    game.commands.submit(EnterDungeon(124, 1)); game.tick()
    game.player.hp = 0
    game._record_damage(DamageEvent(game.enemies[0].id, 0, DamageType.FIRE, 10000, False))
    game.recover_from_death()
    presentation.update(game.snapshot())
    assert 'damage: fire' in presentation.failure[1][1]
    game.ticks += 600
    presentation.update(game.snapshot())
    assert presentation.failure is None


def test_catalog_previews_share_context_without_retaining_stale_inputs(monkeypatch):
    game = Simulation('warrior')
    book = game.skills
    original = book._view_context
    calls = []
    def counted(*args):
        calls.append(1)
        return original(*args)
    monkeypatch.setattr(book, '_view_context', counted)
    before = book.catalog_views(game.player, game.powers, game.sets)
    assert len(calls) == 1
    again = book.catalog_views(game.player, game.powers, game.sets)
    assert len(calls) == 2 and all(a is b for a, b in zip(before, again))
    book.cooldowns['slash'] = 2
    after = book.catalog_views(game.player, game.powers, game.sets)
    assert next(v for v in after if v.id == 'slash').remaining_cooldown == 2
    assert before[0] is not after[0]
