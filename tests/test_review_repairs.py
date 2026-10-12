"""Regressions for reproduced save, navigation and rendered guidance defects."""
from pathlib import Path
import pygame
import pytest
from scriptfall.application import Application
from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import EnterDungeon
from scriptfall.game.dungeon.generation import DungeonConfig
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.skills import SKILLS, SkillView
from scriptfall.persistence import PersistenceError
from scriptfall.scripting.runner import run_dungeon
from scriptfall.ui.bindings import Keymap
from scriptfall.ui.builds import BuildPanel, skill_detail_lines
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.fonts import ui_font
from scriptfall.ui.input import interaction_prompt
from scriptfall.ui.presentation import Presentation
from scriptfall.ui.world import draw_world


@pytest.fixture
def font():
    pygame.font.init()
    yield ui_font(14)
    pygame.font.quit()


class RecordingFont:
    """Retain text identities for assertions against actual blit geometry."""
    def __init__(self, font):
        self.font = font
        self.texts = {}

    def render(self, text, *args):
        image = self.font.render(text, *args)
        self.texts[id(image)] = (image, text)
        return image

    def size(self, text):
        return self.font.size(text)

    def get_linesize(self):
        return self.font.get_linesize()


class RecordingSurface(pygame.Surface):
    def __init__(self, font):
        super().__init__((480, 270))
        self.font = font
        self.labels = []

    def blit(self, image, position, *args, **kwargs):
        if id(image) in self.font.texts:
            self.labels.append((self.font.texts[id(image)][1], pygame.Rect(position, image.get_size())))
        return super().blit(image, position, *args, **kwargs)


def test_pending_save_retries_latest_state_while_management_freezes_ticks(tmp_path, monkeypatch):
    clock = [100.0]
    monkeypatch.setattr('scriptfall.application.monotonic', lambda: clock[0])
    app = Application.open(tmp_path / 'save.db', new=True, log=lambda _: None)
    save = app.repository.save
    attempts = []
    def failing_save(state, **kwargs):
        attempts.append(state)
        raise PersistenceError('injected save failure')
    monkeypatch.setattr(app.repository, 'save', failing_save)
    app.simulation.grant_xp(10, 'first reward')
    app.flush_management()
    assert app.pending_save and len(attempts) == 1
    clock[0] += .5
    app.simulation.grant_xp(10, 'latest reward')
    app.flush_management()
    assert app.pending_save and len(attempts) == 1
    monkeypatch.setattr(app.repository, 'save', save)
    clock[0] += .5
    app.flush_management()
    assert app.simulation.ticks == 0 and not app.pending_save
    assert app.repository.load().experience == 20
    app.database.close()


@pytest.mark.parametrize('kind,action', [('boss_hunt', 'Find and defeat the boss'),
                                      ('purge', 'Explore for remaining hostiles'),
                                      ('seal_breaker', 'Explore for seals')])
def test_locked_exit_guidance_matches_unfinished_objective(kind, action):
    game = Simulation(start='town', dungeon_config=DungeonConfig(objective=kind))
    game._command(EnterDungeon(seed=2))
    portal = next(o for o in game.world.objects.values() if o.kind == 'exit')
    game.player.x, game.player.y = game.world.terrain.center(portal.cell)
    game.world.discover((game.player.x, game.player.y))
    assert interaction_prompt(game.snapshot()) == action
    if kind == 'seal_breaker':
        game.world.objective.boss_defeated = True
        assert interaction_prompt(game.snapshot()) == 'Explore for seals'
        game.world.objective.progress = game.world.objective.required
        game.world.objective.boss_defeated = False
        assert interaction_prompt(game.snapshot()) == 'Find and defeat the boss'
    game.world.objective = None
    assert interaction_prompt(game.snapshot()) == 'Boss defeat unlocks exit'


@pytest.mark.parametrize('window', [(320, 200), (319, 173), (100, 300)])
def test_small_window_preserves_all_canvas_corners_and_pointer_inverse(window):
    transform = DisplayTransform((480, 270), window)
    assert pygame.Rect((0, 0), window).contains(transform.rect)
    canvas = pygame.Surface(transform.logical)
    colors = ((255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0))
    for color, rectangle in zip(colors, ((0, 0, 240, 135), (240, 0, 240, 135),
                                         (0, 135, 240, 135), (240, 135, 240, 135))):
        canvas.fill(color, rectangle)
    target = pygame.Surface(window)
    transform.draw(canvas, target)
    r = transform.rect
    corners = ((r.left, r.top), (r.right - 1, r.top),
               (r.left, r.bottom - 1), (r.right - 1, r.bottom - 1))
    for point, color in zip(corners, colors):
        assert target.get_at(point)[:3] == color
    assert transform.point((r.x + r.width / 2, r.y + r.height / 2)) == pytest.approx((240, 135))
    assert transform.point((r.right, r.bottom)) is None


def test_summoner_hud_uses_current_remapped_keys(font, monkeypatch):
    keys = Keymap({'focus_minions': ('j',), 'regroup_minions': ('k',)})
    monkeypatch.setattr('scriptfall.ui.world.KEYMAP', keys)
    recorded = RecordingFont(font)
    surface = RecordingSurface(recorded)
    game = Simulation('summoner', start='town')
    scene = Presentation(audio=False)
    scene.update(game.snapshot())
    draw_world(surface, game.snapshot(), recorded, scene)
    assert 'J: focus target / K: regroup' in [text for text, _ in surface.labels]


def test_town_service_labels_do_not_overlap(font):
    recorded = RecordingFont(font)
    surface = RecordingSurface(recorded)
    game = Simulation(start='town')
    scene = Presentation(audio=False)
    scene.update(game.snapshot())
    draw_world(surface, game.snapshot(), recorded, scene)
    labels = [rect for text, rect in surface.labels if text in ('Blacksmith', 'Merchant', 'Stash', 'Training')]
    assert len(labels) == 4
    assert all(not a.colliderect(b) for i, a in enumerate(labels) for b in labels[i + 1:])


@pytest.mark.parametrize('class_id', CLASSES)
def test_complete_skill_details_fit_and_scroll_without_overwriting_facts(font, class_id):
    recorded = RecordingFont(font)
    surface = RecordingSurface(recorded)
    game = Simulation(class_id, progression=Progression(level=40))
    state = game.snapshot()
    panel = BuildPanel(open=True)
    for index, skill in enumerate(state.skill_catalog):
        panel.selected = index
        surface.labels.clear()
        panel.draw(surface, state, recorded)
        details = [rect for _, rect in surface.labels if rect.x == 238 and rect.y < 206]
        assert all(rect.right <= 470 and rect.bottom <= 202 for rect in details)
        assert all(a.bottom <= b.top for a, b in zip(details, details[1:]))
        assert panel.detail_scroll == 0
        panel.handle(pygame.event.Event(pygame.MOUSEWHEEL, y=-1000, pos=(300, 100)), state, lambda command: pytest.fail('inspection submitted a command'))
        assert panel.selected == index
        panel.draw(surface, state, recorded)
        assert panel.detail_scroll + 162 // max(12, font.get_linesize()) >= len(skill_detail_lines(skill, font))
        previous = panel.detail_scroll
        panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_PAGEUP), state, lambda command: pytest.fail('inspection submitted a command'))
        assert panel.detail_scroll == max(0, previous - 5)
    if class_id == 'barbarian':
        berserk = next(s for s in state.skill_catalog if s.id == 'berserk')
        text = ' '.join(skill_detail_lines(berserk, font))
        assert 'Recovery >= 4s after active' in text
        assert 'Active recasts reject; remove cancels pair' in text
        assert 'Next rank base:' in text
        assert text.count('Window') == 2


@pytest.mark.parametrize('script', ['scripts/player.py', 'scripts/examples/08_full_bot.py'])
def test_shipped_bot_finishes_reproduced_seal_breaker_run(script):
    result = run_dungeon('warrior', 5, max_ticks=18000, script=Path(script))
    assert result.completed, result.events[-12:]
    assert any('Seal Breaker complete' in entry for entry in result.events)


def test_max_rank_skill_facts_fit_the_measured_detail_column(font):
    for base in SKILLS.values():
        definition = base.at_rank(base.max_rank)
        view = SkillView(definition, 0, rank=base.max_rank,
                         effective_definition=definition, effective_cooldown=definition.cooldown)
        lines = skill_detail_lines(view, font)
        assert all(font.size(line)[0] <= 232 for line in lines), base.id
        if base.id == 'berserk':
            assert 'Recovery >= 4s after active' in ' '.join(lines)
