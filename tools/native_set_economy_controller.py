"""Shared trusted acceptance controller, copied into source/frozen user scripts.

OUTPUT_PATH, SCREENSHOT_DIR and native_events are supplied by the launchers.
Host event frames drive management even while simulation/Python are paused.
"""
import atexit
import gc
import json
import ctypes as C
from pathlib import Path
import pygame
from scriptfall import player, world, events
from scriptfall.game.items.sets import EQUIPMENT_SETS

restart_path = Path(OUTPUT_PATH + '.restart')
stage = 19 if restart_path.exists() else -1
wait = 0
sale_id = None
checks = set(json.loads(restart_path.read_text())) if restart_path.exists() else set()
frame = 0
_quit_frame = None
_controller_error = None
_real_get = pygame.event.get


def record_exit():
    path = Path(OUTPUT_PATH)
    if path.exists():
        receipt = json.loads(path.read_text())
        receipt.update(process_end_frame=frame, controller_error=_controller_error)
        path.write_text(json.dumps(receipt, indent=2)+'\n')


atexit.register(record_exit)


def focus_game():
    """Establish actual Cocoa focus; let SDL process the resulting focus events."""
    main = pygame.Window.from_display_module()
    if main.focused:
        return True
    application = send(objc.objc_getClass(b'NSApplication'), 'sharedApplication')
    send(application, 'activateIgnoringOtherApps:', (True,), (C.c_bool,), None)
    send(main.handle, 'makeKeyAndOrderFront:', (None,), (C.c_void_p,), None)
    main.focus()
    return False


def key(value, mod=0):
    window = pygame.Window.from_display_module()
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=value, mod=mod,
                                      window=window))
    pygame.event.post(pygame.event.Event(pygame.KEYUP, key=value, mod=mod,
                                      window=window))


def click_slot(index):
    from scriptfall.ui.character_workspace import SIZE, CONTENT
    from scriptfall.ui.display import DisplayTransform
    from scriptfall.ui.items import LIST_Y, ROW_HEIGHT
    transform = DisplayTransform(SIZE, pygame.display.get_surface().get_size())
    local = (CONTENT.x + 2 * 300, CONTENT.y + 2 * (LIST_Y + index * ROW_HEIGHT + ROW_HEIGHT / 2))
    rect = transform.rect
    position = (round(rect.x + local[0] * rect.width / SIZE[0]),
                round(rect.y + local[1] * rect.height / SIZE[1]))
    for event_type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
        pygame.event.post(pygame.event.Event(event_type, button=1,
            pos=position, window=pygame.Window.from_display_module()))


def approach(role):
    npc = next(n for n in world.town_npcs() if n.role == role)
    if world.distance(player.position, npc.position) > 16:
        player.move_to(*npc.position); return False
    player.interact(npc.id); return True


def next_stage(value):
    global stage, wait
    stage, wait = value, frame
    Path(OUTPUT_PATH + '.progress').write_text(json.dumps(dict(stage=stage, host_frame=frame, tick=events.tick,
        hp=player.hp, resource=player.resource, skills=[(s.id, s.slot, s.unlocked) for s in player.skills()],
        position=player.position, checks=sorted(checks))))


def screenshot(name):
    pygame.image.save(pygame.display.get_surface(), str(Path(SCREENSHOT_DIR)/(name+'.png')))


def advance():
    global stage, wait, _quit_frame, sale_id
    if _quit_frame is not None:
        raise AssertionError('Quit event did not terminate the host')
    assert pygame.display.get_driver() == 'cocoa'
    from scriptfall.game.classes import CLASSES
    assert {s.class_id for s in EQUIPMENT_SETS.values()} == set(CLASSES)
    assert all(len(s.pieces) == 4 for s in EQUIPMENT_SETS.values())
    if stage not in (12, 21, 22) and not focus_game():
        return
    facts = {e.type for e in events.recent(512)}
    worn = [i for i in player.equipment().values() if i and i.set_id]
    active = [b.pieces for b in player.active_set_bonuses()]
    ready = frame - wait > 18
    assert frame - wait < 1800, (stage, 'Host acceptance stage timed out')
    if stage == -1 and approach('training'):
        next_stage(-2)
    elif stage == -2 and ready:
        assert world.training_results().active
        checks.add('dummy_training'); next_stage(0)
    elif stage == 0 and approach('merchant'):
        next_stage(1)
    elif stage == 1 and ready:
        ordinary = next(item for item in player.inventory() if not item.set_id)
        assert player.inventory()[0].id == ordinary.id, 'Fixture ordinary item must occupy the first unsorted row'
        sale_id = ordinary.id
        key(pygame.K_RIGHT); key(pygame.K_DOWN); key(pygame.K_SPACE)
        key(pygame.K_RETURN); key(pygame.K_RETURN); next_stage(2)
    elif stage == 2 and any(e.type == 'item_batch_completed' and e.data['receipt'].action == 'sell'
                            and e.data['receipt'].ids == (sale_id,) for e in events.recent(512)):
        assert player.gold == 1080
        checks.add('merchant_sale')
        key(pygame.K_LEFT); key(pygame.K_c); key(pygame.K_RETURN); key(pygame.K_RETURN)
        next_stage(2.5)
    elif stage == 2.5 and 'item_bought' in facts:
        assert player.potion_count() == 1 and player.gold == 1065
        checks.add('potion_purchase'); key(pygame.K_ESCAPE); next_stage(3)
    elif stage == 3 and ready and approach('blacksmith'):
        next_stage(4)
    elif stage == 4 and ready:
        key(pygame.K_h, pygame.KMOD_SHIFT); next_stage(5)
    elif stage == 5 and ready:
        screenshot('enhancement-preview'); key(pygame.K_RETURN); key(pygame.K_RETURN); next_stage(6)
    elif stage == 6 and 'item_enhanced' in facts:
        assert player.inventory()[0].set_id == 'stormforged' and player.inventory()[0].enhancement_level == 1
        checks.add('blacksmith_enhancement'); key(pygame.K_ESCAPE); key(pygame.K_i); next_stage(7)
    elif stage == 7 and ready:
        screenshot('set-carried'); key(pygame.K_DOWN); key(pygame.K_RETURN); next_stage(8)
    elif stage == 8 and len(worn) == 1 and ready:
        assert active == []; key(pygame.K_DOWN); key(pygame.K_RETURN); next_stage(9)
    elif stage == 9 and len(worn) == 2 and ready:
        assert active == [2]; screenshot('set-two'); checks.add('two_piece'); key(pygame.K_DOWN); key(pygame.K_RETURN); next_stage(10)
    elif stage == 10 and len(worn) == 3 and ready:
        assert active == [2, 3]; screenshot('set-three'); checks.add('three_piece'); key(pygame.K_DOWN); key(pygame.K_RETURN); next_stage(11)
    elif stage == 11 and len(worn) == 4 and ready:
        assert active == [2, 3, 4]; checks.add('four_piece'); key(pygame.K_i); next_stage(13)
    elif stage == 12 and ready:
        pygame.Window.from_display_module().focus(); next_stage(13)
    elif stage == 13 and ready:
        if world.distance(player.position, (200, 136)) > 16:
            player.move_to(200, 136)
        else:
            world.enter_dungeon(seed=124, tier=1); next_stage(14)
    elif stage == 14 and world.in_dungeon():
        enemy = world.nearest_enemy()
        if enemy and world.distance(player.position, enemy.position) <= 35:
            if player.skill_ready('whirlwind'):
                player.stop(); player.cast('whirlwind'); next_stage(15)
            else:
                player.attack(enemy)
        elif enemy:
            player.move_to(*enemy.position)
        else:
            player.explore()
    elif stage == 15 and any(e.type == 'set_bonus_triggered' and e.data['bonus_id'] == 'stormforged:4' for e in events.recent(512)):
        checks.add('dungeon_whirlwind_refund'); key(pygame.K_i); next_stage(16)
    elif stage == 16 and ready:
        click_slot(3); key(pygame.K_u); next_stage(17)
    elif stage == 17 and len(worn) == 3 and ready:
        assert active == [2, 3]; checks.add('four_piece_removal'); click_slot(1); key(pygame.K_u); next_stage(18)
    elif stage == 18 and len(worn) == 2 and ready:
        assert active == [2]; screenshot('set-removed'); checks.add('three_piece_removal')
        key(pygame.K_i); key(pygame.K_F4); next_stage(21)
    elif stage == 21 and ready:
        focus_game(); next_stage(22)
    elif stage == 22 and ready:
        if not focus_game():
            return
        checks.add('programming_open_and_game_focus')
        from scriptfall.ui.programming_window import ProgrammingWindow
        shell = next(o for o in gc.get_objects() if isinstance(o, ProgrammingWindow))
        assert shell.visible and shell.window and not shell.fallback
        pygame.image.save(shell.window.get_surface(), str(Path(SCREENSHOT_DIR)/'programming.png'))
        restart_path.write_text(json.dumps(sorted(checks)))
        _quit_frame = frame
        pygame.event.post(pygame.event.Event(pygame.QUIT))
    elif stage == 19 and world.in_town() and len(worn) == 2:
        assert active == [2]
        assert player.equipment()['helmet'].enhancement_level == 1
        checks.add('fresh_process_continue')
        Path(OUTPUT_PATH).write_text(json.dumps(dict(driver='cocoa', checks=sorted(checks),
            gold=player.gold, enhancement=1, equipped_pieces=2, active_thresholds=active,
            bundled_sets=len(EQUIPMENT_SETS), bundled_set_classes=len({s.class_id for s in EQUIPMENT_SETS.values()}),
            exercised_sets=['stormforged'], save_reload=True, completed_frame=frame), indent=2)+'\n')
        _quit_frame = frame
        pygame.event.post(pygame.event.Event(pygame.QUIT))


def host_events():
    global frame, _controller_error
    frame += 1
    try:
        advance()
    except BaseException:
        import traceback
        _controller_error = traceback.format_exc()
        Path(OUTPUT_PATH + '.error').write_text(_controller_error)
        from scriptfall.ui.services import TownServicePanel
        panel = next((o for o in gc.get_objects() if isinstance(o, TownServicePanel)), None)
        Path(OUTPUT_PATH + '.diagnostic.json').write_text(json.dumps(dict(stage=stage, frame=frame, tick=events.tick,
            service=panel.service if panel else None, selected_ids=sorted(panel.bulk.selected_ids) if panel else [],
            error=panel.bulk.error if panel else None, confirmation=repr(panel.bulk.confirmation) if panel else None), indent=2))
        pygame.event.get = _real_get
        pygame.event.post(pygame.event.Event(pygame.QUIT))
    return _real_get()


pygame.event.get = host_events


def update():
    """Management is driven by host frames, independent of the paused script."""
    pass
