"""Extend existing native editor/content acceptance with two declared room fixtures."""
from pathlib import Path
import os
exec(Path(os.environ['SCRIPTFALL_PROGRAMMING_CONTROLLER']).with_name('native_content_controller.py').read_text())
_encounter_events = events
_phase_stage = 0
_phase_start = 0
_phase_enemy = None
_phase_response = None
_phase_seen = False
_phase_response_sent = False
_phase_event_start = 0


def room_fixture(game, theme, monster):
    from scriptfall.game.dungeon.generation import MonsterPlacement
    from scriptfall.game.monsters.spawning import spawn_monster
    from scriptfall.game.commands import LearnSkill, EquipSkill
    from scriptfall.game.skills import Targeting
    game.commands.drain()
    game._target = None
    game._direction = (0, 0)
    game._destination = None
    game.clear_navigation()
    game.skills.cooldowns.clear()  # Declared isolated response fixture, no training cooldowns.
    game.player.effects.clear()
    game.sync_effect_stats()
    game.player.hp = game.player.max_hp
    game.player.stats.resource = game.player.stats.derived.max_resource
    game.world.enter(123, game.dungeon_config, 3, theme=theme)
    grid = game.world.terrain
    game.width, game.height = grid.width * grid.tile_size, grid.height * grid.tile_size
    room = next(r for r in game.world.layout.rooms if r.id not in (0, game.world.layout.boss_room))
    center = room.x + 2, room.y + 2
    game.player.x, game.player.y = grid.center((center[0]-1, center[1]))
    game.enemies = [spawn_monster(game.next_enemy_id(), MonsterPlacement(id, cell, room.id, level=11, tier=3), grid)
        for id, cell in ((monster, center), ('imp' if theme == 'infernal_crypt' else 'skeleton', (center[0]+2, center[1]+2)))]
    game.world.discover((game.player.x, game.player.y))
    game.observe()
    response = {'warrior': 'bulwark', 'ranger': 'dash', 'mage': 'teleport',
                'rogue': 'shadowstep', 'martial_artist': 'counter'}[game.class_definition.id]
    if response not in game.skills.ranks:
        game.skills.execute(LearnSkill(response), in_town=True)
    game.skills.execute(EquipSkill(response, 0), in_town=True)
    facts['content_build'] = dict(slots=list(game.skills.slots), ranks=dict(game.skills.ranks), points=game.skills.skill_points)
    return game.enemies[0], response


def events():
    global frame, _phase_stage, _phase_start, _phase_enemy, _phase_response, _phase_seen
    global _phase_response_sent, _phase_event_start
    # Retain every base assertion and final native close; hold its final frame
    # while the new production simulation and renderer advance normally.
    if frame == 195 and _content_done and _phase_stage < 4:
        frame = 194
    result = _encounter_events()
    if not _content_done or frame != 195:
        return result
    import scriptfall
    from scriptfall.game.simulation import Simulation
    game = next(o for o in gc.get_objects() if isinstance(o, Simulation))
    shell = next(o for o in gc.get_objects() if isinstance(o, ProgrammingWindow))
    if _phase_stage == 0:
        shell.main.focus()
        _phase_enemy, _phase_response = room_fixture(game, 'ashen_catacombs', 'crypt_mauler')
        _phase_stage = 1
        _phase_start = game.ticks
        _phase_event_start = game.events.views()[-1].id if game.events.views() else 0
    elif _phase_stage == 1:
        hazards = scriptfall.world.hazards()
        if hazards and not _phase_seen:
            warning = hazards[0]
            assert warning.label == 'SLAM' and warning.radius == 26 and warning.duration == 1.2
            pygame.image.save(pygame.display.get_surface(), str(shell.ui.editor.path.with_name('mauler.png')))
            facts['phase2_slam_warning'] = dict(position=list(warning.position),radius=warning.radius,duration=warning.duration)
            _phase_seen = True
        if hazards and not _phase_response_sent and (_phase_response != 'counter' or hazards[0].remaining <= .8):
            d = game.skills.definition(_phase_response)
            if str(d.targeting) == 'position':
                scriptfall.player.cast(_phase_response, position=game.enemies[1].view().position)
            elif str(d.targeting) == 'single':
                scriptfall.player.cast(_phase_response, game.enemies[1].view())
            else:
                scriptfall.player.cast(_phase_response)
            _phase_response_sent = True
        if game.ticks - _phase_start > 90:
            assert _phase_seen
            assert any(e.id > _phase_event_start and e.type == 'skill_cast'
                and e.data['skill_id'] == _phase_response for e in game.events.views()), _phase_response
            if _phase_response == 'counter':
                assert any(e.id > _phase_event_start and e.type == 'counter_triggered'
                    and e.target_id == _phase_enemy.id for e in game.events.views())
                facts['phase2_slam_counter_triggered'] = True
            assert game.ai.brains[_phase_enemy.id].special_position is None
            facts['phase2_class_response'] = _phase_response
            facts['phase2_slam_resolved'] = True
            _phase_enemy, _ = room_fixture(game, 'infernal_crypt', 'ember_cantor')
            _phase_stage = 2
            _phase_start = game.ticks
            _phase_seen = False
    elif _phase_stage == 2:
        views = scriptfall.world.enemies()
        if any(s.id == 'ember_chant' for e in views for s in e.effects):
            facts['phase2_chant_visible'] = True
            pygame.image.save(pygame.display.get_surface(), str(shell.ui.editor.path.with_name('cantor.png')))
        if any(s.id == 'ember_haste' for e in views for s in e.effects):
            facts['phase2_haste_visible'] = True
            pygame.image.save(pygame.display.get_surface(), str(shell.ui.editor.path.with_name('haste.png')))
            _phase_stage = 3
    elif _phase_stage == 3 and game.ticks - _phase_start > 250:
        assert facts['phase2_chant_visible'] and facts['phase2_haste_visible']
        assert not any(s.id == 'ember_haste' for e in scriptfall.world.enemies() for s in e.effects)
        facts['phase2_haste_expired'] = True
        facts['phase2_fixture'] = 'Two isolated tier-3 room encounters, level-20 initialized character; production AI/rendering'
        _phase_stage = 4
    if _phase_stage < 4:
        assert game.ticks - _phase_start < 500, ('Phase 2 native fixture stalled', _phase_stage)
    return result


pygame.event.get = events
