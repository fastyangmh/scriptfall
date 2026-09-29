"""Focused Cocoa build-panel and manual/public-Python movement Rank 2 smoke."""
import ctypes as C
import gc
import json
import os
from pathlib import Path
import pygame
from scriptfall.game.simulation import Simulation
from scriptfall.game.models import Entity
from scriptfall.game.stats import CharacterStats, Stats
from scriptfall.ui.builds import BuildPanel
from scriptfall.game.commands import UpgradeSkill, EquipSkill
from scriptfall.ui.programming_window import ProgrammingWindow
exec(Path(os.environ['SCRIPTFALL_NATIVE_HELPER']).read_text().split('\nimport gc\n')[0])
_real_get = pygame.event.get
_frame = 0
_facts = {}


def events():
    global _frame, _before, _origin, _skill, _manual_tick
    result = _real_get()
    games = [o for o in gc.get_objects() if isinstance(o, Simulation)]
    if not games:
        return result
    import scriptfall
    game = games[0]
    shell = next(o for o in gc.get_objects() if isinstance(o, ProgrammingWindow))
    path = shell.ui.editor.path
    _frame += 1
    if _frame == 1:
        path.with_name('acceptance-started.json').write_text('{}')
        _skill = {'ranger': 'dash', 'mage': 'teleport', 'rogue': 'shadowstep'}[game.class_definition.id]
        scriptfall.player.upgrade_skill(_skill)
        scriptfall.player.equip_skill(_skill, 0)
        _origin = game.player.view().position
        shell.main.focus()
    if _frame == 3:
        view = next(s for s in scriptfall.player.skills() if s.id == _skill)
        expected = 3.9 if _skill == 'dash' else 4.875
        assert view.rank == 2 and view.cooldown == expected
        assert f'cooldown {expected:g}s' in BuildPanel.facts(view.definition)[1]
        _facts['rank2'] = dict(skill=_skill, cooldown=view.cooldown, next_cooldown=view.next_rank.cooldown)
        native('', 97)  # F6 through Cocoa host routing
    if _frame == 6:
        panel = next(o for o in gc.get_objects() if isinstance(o, BuildPanel))
        assert panel.open
        panel.selected = game.skills.catalog.index(_skill)
    if _frame == 8:
        pygame.image.save(pygame.display.get_surface(), str(path.with_name('build.png')))
        native('', 97)
        game.enemies = [Entity(1, 'Smoke target', _origin[0]+32, _origin[1],
                       CharacterStats(Stats(max_health=10000, attack_power=0, movement_speed=0)))]
        _before = game.player.view().position
    if _frame == 9:
        from scriptfall.ui.presentation import Presentation
        presentation = next(o for o in gc.get_objects() if isinstance(o, Presentation))
        ox, oy = presentation.offset
        from scriptfall.ui.display import DisplayTransform
        transform = DisplayTransform(shell.ui.size, pygame.display.get_surface().get_size())
        aim = (int((_origin[0]+32-ox)*transform.scale+transform.rect.x), int((_origin[1]-oy)*transform.scale+transform.rect.y))
        class Point(C.Structure):
            _fields_ = [('x', C.c_double), ('y', C.c_double)]
        cg.CGEventCreateMouseEvent.argtypes = [C.c_void_p, C.c_uint32, Point, C.c_uint32]
        cg.CGEventCreateMouseEvent.restype = C.c_void_p
        cg.CGEventPost.argtypes = [C.c_uint32, C.c_void_p]
        wx, wy = shell.main.position
        event = cg.CGEventCreateMouseEvent(None, 5, Point(wx+aim[0], wy+aim[1]), 0)
        cg.CGEventPost(0, event)
        cg.CFRelease(event)
        _facts['pointer_aim'] = dict(logical=shell.ui.size, window=pygame.display.get_surface().get_size(), mouse=pygame.mouse.get_pos(), offset=(ox, oy))
    if _frame == 20:
        native('1', 18)  # actual manual slot input
    if _frame == 24:
        assert game.skills.cooldowns.get(_skill, 0) > 0, (_facts, pygame.mouse.get_pos(), list(game.logs)[-10:])
        assert game.player.view().position != _before
        _facts['manual_native_movement'] = True
        _manual_tick = game.ticks
        _before = game.player.view().position
    if _frame == 330:
        assert game.skills.cooldowns[_skill] <= 1e-9
        game.enemies = [Entity(1, 'Smoke target', _origin[0]-32, _origin[1],
                       CharacterStats(Stats(max_health=10000, attack_power=0, movement_speed=0)))]
        if _skill == 'shadowstep':
            scriptfall.player.cast(_skill, game.enemies[0].view())
        else:
            scriptfall.player.cast(_skill, position=game.enemies[0].view().position)
    if _frame == 334:
        assert game.skills.cooldowns.get(_skill, 0) > 0, (_facts, pygame.mouse.get_pos(), list(game.logs)[-10:])
        assert game.player.view().position != _before
        assert 0 <= game.player.stats.resource <= game.player.stats.derived.max_resource
        _facts['public_python_movement'] = True
        _facts['build'] = dict(slots=list(game.skills.slots), ranks=dict(game.skills.ranks), points=game.skills.skill_points)
        _facts['native_cocoa'] = pygame.display.get_driver() == 'cocoa'
        assert _facts['native_cocoa']
        path.with_name('acceptance.json').write_text(json.dumps(_facts, indent=2))
        pygame.image.save(pygame.display.get_surface(), str(path.with_name('game.png')))
        result.append(pygame.event.Event(pygame.QUIT))
    return result


pygame.event.get = events


def update():
    pass
