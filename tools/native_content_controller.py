"""Extend detached-window acceptance with declared initialized content fixtures."""
from pathlib import Path
import os
exec(Path(os.environ['SCRIPTFALL_PROGRAMMING_CONTROLLER']).read_text())
_window_events = events
_content_casts = ()
_content_done = False
_cast_submitted = False


def events():
    global _content_casts, _content_done, _cast_submitted, frame
    host = active_host()
    if host is None:
        return _window_events()
    shell = host.view.programming_window
    if frame == 5:
        application = send(objc.objc_getClass(b'NSApplication'),'sharedApplication')
        ready = (shell.visible and shell.window.focused and shell.ui.focused and
                 shell.ui._text_input_active and send(application,'keyWindow') == shell.window.handle)
        if not ready:
            # Establish actual native focus before the base typing assertion.
            # Let the host consume focus events; do not alter its routing state.
            send(application,'activateIgnoringOtherApps:',(True,),(C.c_bool,),None)
            send(shell.window.handle,'makeKeyAndOrderFront:',(None,),(C.c_void_p,),None)
            shell.window.focus()
            frame = 4
    if frame == 195 and not _content_done:
        frame = 194 # Hold the final close until asynchronous native input resolves.
    result = _window_events()
    import scriptfall
    from scriptfall.game.skills import CLASS_ACTIVES
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.items.models import Rarity
    from random import Random
    game = host.session.simulation
    ui = shell.ui
    if frame == 190:
        class_id = game.class_definition.id
        fixture_level = int(os.environ.get('SCRIPTFALL_CONTENT_FIXTURE_LEVEL','20'))
        assert game.progression.level == fixture_level
        if fixture_level == 40:
            assert scriptfall.world.available_dungeon_tiers() == tuple(range(1,11))
            assert scriptfall.player.xp_to_next_level == 0
            assert scriptfall.player.progress_to_next_level == 1
        facts['progression_fixture'] = dict(level=fixture_level, tiers=list(scriptfall.world.available_dungeon_tiers()),
                                          xp=scriptfall.player.xp, cap=40, initialized=True)
        slots = CLASS_ACTIVES[class_id]
        slots += ('shadowstep','poison_trap') if class_id == 'rogue' else ('counter','spirit_burst') if class_id == 'martial_artist' else ()
        for index, id in enumerate(slots):
            if not scriptfall.player.skill_rank(id):
                scriptfall.player.learn_skill(id)
            for _ in range(3 - max(1,scriptfall.player.skill_rank(id))):
                scriptfall.player.upgrade_skill(id)
            scriptfall.player.equip_skill(id,index)
        power = {'warrior':'rallied_impact','ranger':'moving_sights','mage':'lasting_embers',
                 'rogue':'shadow_opportunity','martial_artist':'centered_force'}[class_id]
        item = generate_item('copper_ring',Rarity.LEGENDARY,20,Random(99),class_id=class_id,power_weights=((power,1),))
        game.items.inventory.add(item)
        scriptfall.player.equip(item.id,'ring_1')
        shell.main.focus()
        native('b',11) # B in the game: build panel
        for _ in range(game.skills.catalog.index(slots[0])):
            native('',125) # Scroll to a newly learned active, through native input.
    if frame == 192:
        assert host.view.builds.open and not host.view.workspace.gems.mastery
        assert host.view.workspace.gems.selected in game.skills.catalog or host.view.workspace.gems.selected in dict(game.skills.board.stock)
        assert all(game.skills.ranks[s]==3 for s in game.skills.slots)
        assets = __import__('scriptfall.ui.assets',fromlist=['Assets']).Assets()
        for id in game.class_definition.active_skills:
            assert assets.sprite('icon_'+id).get_size()==(16,16)
        pygame.image.save(pygame.display.get_surface(),str(ui.editor.path.with_name('build.png')))
        facts['content_catalog'] = dict(active=len(game.class_definition.active_skills),passive=len(game.class_definition.passives))
        facts['content_build'] = dict(slots=list(game.skills.slots),ranks=dict(game.skills.ranks),points=game.skills.skill_points)
        facts['content_assets_decoded'] = True
        native('b',11) # close build panel
        if game.progression.level == 40:
            for _ in range(9):
                native(']',30) # existing Next Tier binding through native events
        scriptfall.world.start_training()
    if frame == 193:
        dummy = scriptfall.world.training_dummy()
        assert dummy
        native('1',18) # ordinary slot-one manual input through native host
    if frame == 195 and not _content_done:
        successful = {e.data['skill_id'] for e in game.events.views() if e.type=='skill_cast'}
        if game.skills.slots[0] in successful and not _cast_submitted:
            dummy = scriptfall.world.training_dummy()
            for id in game.skills.slots[1:]:
                d=game.skills.definition(id)
                if d.targeting in ('single','direction'):
                    scriptfall.player.cast(id,dummy)
                elif d.targeting=='position':
                    scriptfall.player.cast(id,position=dummy.position)
                else:
                    scriptfall.player.cast(id)
            _content_casts = tuple(game.skills.slots)
            _cast_submitted = True
        if _cast_submitted and set(_content_casts) <= successful:
            assert game.training.view.hits > 0
            facts['content_manual_python_combat'] = True
            facts['content_successful_casts'] = list(_content_casts)
            if game.progression.level == 40:
                assert facts.get('content_native_selected_tier') == 10
                pygame.image.save(pygame.display.get_surface(),str(ui.editor.path.with_name('game.png')))
            _content_done = True
    return result


pygame.event.get = events

# Observe the renderer's factual selection after native events are routed.
def content_draw(elapsed, args, kwargs):
    tier = kwargs.get('selected_tier', args[6] if len(args) > 6 else 1)
    if args[1].progression.level == 40 and tier == 10:
        facts['content_native_selected_tier'] = 10


_hook_main_draw(_host, content_draw)
_hook_main_draw(GameScreen, content_draw)
