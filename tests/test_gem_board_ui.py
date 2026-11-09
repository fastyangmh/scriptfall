"""Control and placement contracts of the player's actual Character workspace."""
from dataclasses import replace

import pygame
import pytest

from scriptfall.game.simulation import Simulation
from scriptfall.ui.builds import BuildPanel
from scriptfall.ui.character_workspace import CharacterWorkspace, SIZE
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.gem_board import CELL, GRID, _entries, _row_rect
from scriptfall.ui.items import ItemPanel

pytestmark = pytest.mark.usefixtures('headless_controls')


class Editor:
    """Drive rendered controls in physical window coordinates, flush ordinary commands."""
    def __init__(self, window=SIZE):
        self.game = Simulation('mage', start='town')
        self.workspace = CharacterWorkspace()
        self.inventory, self.builds = ItemPanel(), BuildPanel(workspace_mode=True)
        self.window = window
        assert self.workspace.select(2, self.inventory, self.builds)

    @property
    def ui(self):
        return self.workspace.gems

    def send(self, event):
        assert self.workspace.handle(event, self.game.snapshot(), self.game.commands.submit,
                                     self.inventory, self.builds, self.window)
        self.game.flush_management()

    def key(self, key):
        self.send(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0))

    def click(self, logical):
        transform = DisplayTransform(SIZE, self.window)
        point = (round(transform.rect.left + logical[0] * transform.rect.width / SIZE[0]),
                 round(transform.rect.top + logical[1] * transform.rect.height / SIZE[1]))
        self.send(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=point))

    def draw(self):
        pygame.font.init()
        self.workspace.draw(self.game.snapshot(), self.inventory, self.builds, pygame.font.Font(None, 12))

    def select(self, gem_id):
        self.draw()
        entries = _entries(self.game.snapshot())
        for _ in range(len(entries)):
            if self.ui.selected == gem_id:
                return
            self.key(pygame.K_DOWN)
        pytest.fail('Missing gem in library: ' + gem_id)

    def press(self, action):
        state = self.game.snapshot()
        control = next(c for c in self.ui.controls(state) if c.action == action)
        self.click(control.rect.center)


@pytest.mark.parametrize('window', [(640, 360), (1100, 800)])
def test_rotated_support_placed_by_mouse_matches_skill_preview_and_combat_definition(window):
    e = Editor(window)
    e.draw()
    state = e.game.snapshot()
    index = _entries(state).index('swift_link') - e.ui.first_row
    e.click(_row_rect(index).center)
    assert e.ui.selected == 'swift_link'
    e.press('place')
    e.press('rotate')
    # Duplicated edges with the same fireball count as one support.
    e.click((GRID.x + CELL * 1.5, GRID.y + CELL * 1.5))
    after = e.game.snapshot()
    placed = next(p for p in after.gem_board.placements if p.gem_id == 'swift_link')
    assert (placed.x, placed.y, placed.rotation) == (1, 1, 1)
    assert after.gem_board.links('fireball') == ('swift_link',)
    fire_before = next(s for s in state.skills if s.id == 'fireball')
    fire_after = next(s for s in after.skills if s.id == 'fireball')
    assert fire_after.effective_cooldown < fire_before.effective_cooldown
    e.draw()
    assert state.tick == after.tick


def test_overlapping_keyboard_placement_rejects_without_unsocketing_or_rebinding():
    e = Editor()
    e.select('swift_link')
    before = e.game.snapshot().gem_board
    e.key(pygame.K_e)
    assert e.ui.placing
    e.key(pygame.K_RETURN)
    assert e.ui.placing and 'overlap' in e.ui.message.lower()
    assert e.game.snapshot().gem_board == before and not e.game.commands.pending()
    e.key(pygame.K_ESCAPE)
    assert e.builds.open and not e.ui.placing
    e.key(pygame.K_ESCAPE)
    assert not e.builds.open


def test_keyboard_binding_clear_and_rebind_preserve_placed_gem_and_toggle_auto():
    e = Editor()
    e.select('fireball')
    before = e.game.snapshot().gem_board
    assert before.bindings[0] == 'fireball'
    e.key(pygame.K_1)
    assert e.game.snapshot().gem_board.bindings[0] is None
    assert 'fireball' in e.game.snapshot().gem_board.placed_skills
    e.key(pygame.K_4)
    assert e.game.snapshot().gem_board.bindings[3] == 'fireball'
    e.key(pygame.K_a)
    assert e.game.snapshot().gem_board.auto_cast is not before.auto_cast
    e.key(pygame.K_m)
    assert e.ui.mastery
    e.key(pygame.K_ESCAPE)
    assert not e.ui.mastery and e.builds.open


def test_binding_button_uses_board_shortcut_after_combat_key_is_remapped():
    from scriptfall.ui.bindings import KEYMAP

    previous = tuple(KEYMAP.bindings.items())
    try:
        KEYMAP.configure((('skill_slot_1', ('x',)),))
        editor = Editor()
        editor.select('fireball')
        state = editor.game.snapshot()
        button = next(c for c in editor.ui.controls(state) if c.action == 'bind_0')
        assert button.label == '1  Clear'
        assert 'Manual quick key: X' in editor.ui._details(state, None)

        editor.key(pygame.K_x)
        assert editor.game.skills.board.bindings[0] == 'fireball'
        editor.key(pygame.K_1)
        assert editor.game.skills.board.bindings[0] is None
        editor.press('bind_0')
        assert editor.game.skills.board.bindings[0] == 'fireball'
    finally:
        KEYMAP.configure(previous)


def test_reforge_confirmation_cannot_be_accepted_by_page_switch_or_initial_enter():
    e = Editor()
    board = e.game.skills.board
    stock = dict(board.stock)
    stock['swift_link'] = 3
    e.game.skills.board = replace(board, stock=tuple(stock.items()), ash=1000)
    e.select('swift_link')
    e.key(pygame.K_F2)
    assert e.ui.confirming == 'swift_link'
    e.click(e.workspace.controls(e.inventory, e.builds)[1].rect.center)
    e.key(pygame.K_RIGHTBRACKET)
    assert e.builds.open and e.builds.tab_index == 0 and e.ui.confirming
    e.key(pygame.K_RETURN)  # Cancel is the safe default.
    assert e.game.snapshot().gem_board.ash == 1000 and e.ui.confirming is None
    e.key(pygame.K_F2)
    e.press('confirm')
    new = e.game.snapshot().gem_board
    assert new.ash == 0 and new.copies('swift_link', {}) == 1
    assert not any(p.gem_id == 'swift_link' for p in new.placements)


def test_cycle_owned_forms_uses_real_inventory_and_shared_place_rules():
    e = Editor()
    original = e.game.skills.board
    stock = dict(original.stock)
    stock['swift_link'] = 2
    e.game.skills.board = replace(original, stock=tuple(stock.items()), variant_stock=(('swift_link', 'compact', 1),))
    e.select('swift_link')
    e.key(pygame.K_v)
    board = e.game.snapshot().gem_board
    assert board.selected_shape('swift_link', ()) == 'compact'
    assert len(board.shape('swift_link')) == 1 and board.copies('swift_link', ()) == 2
    e.press('shape')
    board = e.game.snapshot().gem_board
    assert board.selected_shape('swift_link', ()) == 'base'
    assert len(board.shape('swift_link')) == 2 and board.copies('swift_link', ()) == 2


def test_ring_inspector_shows_both_effective_edges_after_linking_spread():
    from scriptfall.game.progression import XP_TABLE

    editor = Editor()
    editor.game.grant_xp(sum(XP_TABLE[:9]), 'test')
    editor.select('rime_halo')
    editor.key(pygame.K_l)
    editor.select('fireball')
    editor.key(pygame.K_u)
    editor.select('rime_halo')
    editor.press('place')
    editor.click((GRID.x + CELL // 2, GRID.y + CELL // 2))
    state = editor.game.snapshot()
    assert 'rime_halo' in state.gem_board.placed_skills
    assert any('24–48 hit band' in row for row in editor.ui._details(state, None))

    editor.click(_row_rect(0).center)
    editor.select('wide_link')
    editor.press('place')
    editor.click((GRID.x + CELL // 2, GRID.y + CELL * 2.5))
    editor.click(_row_rect(0).center)
    editor.select('rime_halo')
    state = editor.game.snapshot()
    assert state.gem_board.links('rime_halo') == ('wide_link',)
    assert any('33.6–67.2 hit band' in row for row in editor.ui._details(state, None))
