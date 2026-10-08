"""One-page character access at the default size and fitted window sizes."""
import pygame
import pytest

from scriptfall.game.classes import CLASSES
from scriptfall.game.simulation import Simulation
from scriptfall.ui.builds import BuildPanel
from scriptfall.ui.character_workspace import CharacterWorkspace, ContentTransform, CONTENT, PAGES, SIZE
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.fonts import ui_font
from scriptfall.ui.items import ItemPanel


@pytest.fixture
def font():
    pygame.font.init()
    yield ui_font(12)
    pygame.font.quit()


@pytest.mark.parametrize('class_id', CLASSES)
def test_every_character_section_renders_without_changing_domain_or_rng(font, class_id):
    game = Simulation(class_id, start='town')
    state, rng = game.snapshot(), game.rng.getstate()
    panel, builds, workspace = ItemPanel(), BuildPanel(workspace_mode=True), CharacterWorkspace()
    for index in range(len(PAGES)):
        assert workspace.select(index, panel, builds)
        assert workspace.page(panel, builds) == index
        image = workspace.draw(state, panel, builds, font)
        assert image.get_size() == SIZE
        assert panel.open != builds.open  # Only one management owner, no hidden stack.
    assert game.snapshot() == state and game.rng.getstate() == rng
    assert not game.commands.pending()


@pytest.mark.parametrize('window', [(1280, 720), (640, 360), (1920, 1080), (1100, 800), (240, 135)])
def test_workspace_child_pointer_matches_rendering_and_excludes_other_regions(window):
    outer, child = DisplayTransform(SIZE, window), ContentTransform(window)
    def physical(point):
        return (outer.rect.x + point[0]*outer.rect.width/SIZE[0],
                outer.rect.y + point[1]*outer.rect.height/SIZE[1])
    for local in ((0, 0), (100, 120), (479.9, 269.9)):
        actual = child.point(physical((CONTENT.x + local[0]*2, CONTENT.y + local[1]*2)))
        assert actual == pytest.approx(local)
    for point in ((CONTENT.right, CONTENT.top), (CONTENT.left, CONTENT.bottom),
                  (80, 55), (1100, 400), (0, 700)):
        assert child.point(physical(point)) is None
    assert child.point((-1, -1)) is None


def test_stats_primary_action_opens_attributes_in_the_same_workspace(font):
    game = Simulation(start='town'); state = game.snapshot()
    panel, builds, workspace = ItemPanel(), BuildPanel(), CharacterWorkspace()
    workspace.select(0, panel, builds)
    workspace.draw(state, panel, builds, font)
    workspace.overview_panel.focus = workspace.overview_panel.selection = 'stats'
    workspace.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0),
                     state, game.commands.submit, panel, builds, SIZE)
    assert workspace.page(panel, builds) == 3 and builds.attributes_tab and not panel.open
    assert not game.commands.pending()


def test_workspace_header_and_sidebar_gaps_cannot_select_or_equip_items(font):
    game = Simulation(start='town'); state = game.snapshot()
    panel, builds, workspace = ItemPanel(open=True), BuildPanel(), CharacterWorkspace()
    for pos in ((175, 55), (980, 150), (1100, 500), (1279, 719), (-1, 120)):
        workspace.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1),
                         state, game.commands.submit, panel, builds, SIZE)
    assert workspace.page(panel, builds) == 1 and panel.open
    assert panel.selected_id is None and panel.selected_slot is None
    assert not game.commands.pending()
