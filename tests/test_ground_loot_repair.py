"""Final-resolution loot labels, fixed combat facts and unchanged pickup rules."""
from dataclasses import replace
from random import Random
import pygame
import pytest
from scriptfall.game.commands import PickupItem
from scriptfall.game.combat.assassin import MarkView
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import GroundItem, Rarity
from scriptfall.game.simulation import Simulation
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.game_screen import GameScreen, SIZE, WORLD_RECT, CLASS_STATUS
from scriptfall.ui.presentation import Presentation
from scriptfall.ui.game_info import combat_status_lines
from scriptfall.ui.world import draw_world, draw_world_labels
from test_controls import host, tap
from test_game_screen_host import capture_panels


@pytest.fixture(autouse=True)
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER','dummy');monkeypatch.setenv('SDL_AUDIODRIVER','dummy')
    pygame.init();pygame.display.set_mode(SIZE)
    yield
    pygame.quit()


def scene(state):
    value=Presentation(audio=False);value.update(state);return value


def loot_game():
    game=Simulation(start='training');game.enemies.clear()
    for i in range(3):
        item=generate_item('iron_sword',Rarity.RARE,30,Random(i+1))
        game.items.ground[item.id]=GroundItem(i+1,item,(130+i*10,105))
    return game


def physical(point,window):
    view=DisplayTransform(SIZE,window).rect
    return view.x+point[0]*view.width/SIZE[0],view.y+point[1]*view.height/SIZE[1]


@pytest.mark.parametrize('window',[(640,360),(1280,720),(1920,1080),(1100,800)])
def test_measured_ground_labels_select_stable_ids_show_full_details_and_keep_range(window):
    game=loot_game();state=game.snapshot();presentation=scene(state);screen=GameScreen()
    before,rng=state,game.rng.getstate();screen.draw(state,presentation)
    assert len(screen.loot.labels)==3
    for label in screen.loot.labels:
        assert WORLD_RECT.contains(label.rect)
        assert screen.small.size(label.text)[0]+8 <= label.rect.width
        event=pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=physical(label.rect.center,window))
        assert screen.handle(event,state,window,presentation,game.commands.submit)
        assert screen.loot.selected_id==label.item_id and not game.commands.pending()
        item=screen.loot.selected(state)
        from scriptfall.ui.items import ItemPanel
        details=ItemPanel().detail_lines(state,item)
        assert details[0].startswith(item.name+' |') and 'Item ID: '+item.id in details
        screen.draw(state,presentation)
    assert game.snapshot()==before and game.rng.getstate()==rng
    selected=screen.loot.selected_id
    button=screen.loot.controls()[0]
    screen.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=physical(button.rect.center,window)),state,window,presentation,game.commands.submit)
    assert game.commands.pending()==(PickupItem(selected),)
    game.tick()
    assert selected in game.items.ground and not game.items.inventory.items()  # More than 24 units away.
    game.player.x,game.player.y=game.items.ground[selected].position
    game.commands.submit(PickupItem(selected));game.tick()
    assert game.items.inventory.get(selected)
    screen.draw(game.snapshot(),presentation)
    assert screen.loot.selected_id is None


def test_hidden_labels_and_removed_or_filtered_items_never_keep_interactive_rectangles():
    game=loot_game();state=game.snapshot();presentation=scene(state);screen=GameScreen();screen.draw(state,presentation)
    label=screen.loot.labels[0]
    click=pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=label.rect.center)
    screen.handle(click,state,SIZE,presentation)
    presentation.show_loot=False
    assert not screen.handle(click,state,SIZE,presentation)
    assert not screen.loot.labels and screen.loot.selected_id is None
    presentation.show_loot=True;screen.draw(state,presentation)
    del game.items.ground[label.item_id]
    screen.loot.selected_id=label.item_id
    screen.handle(click,game.snapshot(),SIZE,presentation)
    assert screen.loot.selected_id != label.item_id


def test_ground_inspection_does_not_bypass_full_inventory():
    game=loot_game();item=next(iter(game.items.ground.values()));game.player.x,game.player.y=item.position
    for seed in range(game.items.inventory.capacity):
        game.items.inventory.add(generate_item('iron_sword',Rarity.COMMON,1,Random(seed+100)))
    state=game.snapshot();presentation=scene(state);screen=GameScreen();screen.draw(state,presentation)
    screen.loot.selected_id=item.item.id
    screen.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=screen.loot.controls()[0].rect.center),state,SIZE,presentation,game.commands.submit)
    game.tick()
    assert item.item.id in game.items.ground and len(game.items.inventory.items())==game.items.inventory.capacity


def test_pixel_world_does_not_render_loot_names_when_final_text_layer_owns_them():
    game=loot_game();state=game.snapshot();presentation=scene(state)
    seen=[]
    class Font:
        base=pygame.font.Font(None,12)
        def render(self,value,*args):seen.append(value);return self.base.render(value,*args)
        def __getattr__(self,name):return getattr(self.base,name)
    draw_world(pygame.Surface((360,210)),state,Font(),presentation,overlays=False,labels=False)
    assert not any(item.name[:23] in seen for item in state.ground_items)


def test_all_town_services_are_labeled_before_approaching():
    state=Simulation(start='town').snapshot();presentation=scene(state);seen=[]
    class Font:
        base=pygame.font.Font(None,16)
        def render(self,value,*args):seen.append(value);return self.base.render(value,*args)
        def __getattr__(self,name):return getattr(self.base,name)
    draw_world_labels(pygame.Surface(SIZE),state,Font(),presentation,WORLD_RECT)
    assert all(any(name in value for value in seen) for name in ('Blacksmith','Merchant','Stash','Training'))


@pytest.mark.parametrize('class_id',['assassin','summoner','barbarian','knight','martial_artist'])
def test_combat_timers_are_fixed_visible_with_long_objective(class_id):
    from scriptfall.game.dungeon.objectives import ObjectiveView
    from scriptfall.game.models import StatusView
    state=Simulation(class_id).snapshot()
    state=replace(state,objective=ObjectiveView('purge','Very long objective '*8,'Search far away '*10,0,1,False,False,'continue'))
    if class_id=='assassin':state=replace(state,mark=MarkView(None,0,1.7,.75))
    if class_id=='barbarian':state=replace(state,skill_catalog=tuple(replace(s,active_remaining=3.2) if s.id=='berserk' else s for s in state.skill_catalog))
    if class_id=='knight':state=replace(state,player=replace(state.player,effects=(StatusView('shield_guard',5,0,2.5,1,direction=(1,0),cone_cosine=.5),)))
    screen=GameScreen();screen.draw(state,scene(state))
    visible=[message for message,bounds in screen.text_bounds if CLASS_STATUS.contains(bounds)]
    assert visible==list(combat_status_lines(state))
    assert not any('objective' in line for line in visible)


def test_host_label_click_and_escape_are_live_without_opening_pause(monkeypatch,tmp_path):
    panels=capture_panels(monkeypatch);game=loot_game()
    def click_label(shell):
        label=panels['GameScreen'].loot.labels[0]
        return [pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=label.rect.center),
                pygame.event.Event(pygame.MOUSEBUTTONUP,button=1,pos=label.rect.center)]
    def inspect(shell):
        assert panels['GameScreen'].loot.selected_id is not None
        return []
    frames=host(monkeypatch,tmp_path,game,[[],click_label,inspect,tap(pygame.K_ESCAPE),[]])
    assert panels['GameScreen'].loot.selected_id is None
    assert all(after.tick>before.tick for before,after in zip(frames,frames[1:]))


def test_decline_text_matches_consumption_while_close_keeps_event():
    from test_dungeon_events import event_game
    from scriptfall.ui.dungeon_events import DungeonEventPanel
    game,obj=event_game();panel=DungeonEventPanel();assert panel.open_nearby(game.snapshot())
    assert 'Decline this run' in [c.label for c in panel.controls(panel.current(game.snapshot()))]
    panel.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE),game.snapshot(),game.commands.submit)
    assert not game.commands.pending() and obj.state=='unused'
    assert panel.open_nearby(game.snapshot())
    control=next(c for c in panel.controls(panel.current(game.snapshot())) if c.action=='leave')
    panel.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=control.rect.center),game.snapshot(),game.commands.submit)
    game.tick();assert obj.state=='used'


def test_inspector_shows_authoritative_pickup_rejection_and_pages_without_hiding_class_status():
    game=loot_game();state=game.snapshot();presentation=scene(state);screen=GameScreen();screen.draw(state,presentation)
    label=screen.loot.labels[0]
    item=next(item for item in state.ground_items if item.id==label.item_id)
    assert label.marker == (round(WORLD_RECT.x+(item.position[0]-presentation.offset[0])*WORLD_RECT.width/360),
                            round(WORLD_RECT.y+(item.position[1]-presentation.offset[1])*WORLD_RECT.height/210))
    screen.loot.selected_id=label.item_id
    assert not screen.loot.panel.colliderect(CLASS_STATUS)
    screen.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=screen.loot.controls()[0].rect.center),state,SIZE,presentation,game.commands.submit)
    game.tick();screen.draw(game.snapshot(),presentation)
    rejected=next(event for event in game.events.views() if event.type=='pickup_rejected')
    assert rejected.target_id==label.item_id and screen.loot.error==rejected.data['message']
    assert screen.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_PAGEDOWN),game.snapshot(),SIZE,presentation)
    assert screen.loot.scroll==10
    assert screen.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_PAGEUP),game.snapshot(),SIZE,presentation)
    assert screen.loot.scroll==0


def test_blocked_pickup_has_correlated_feedback_and_keeps_ownership(monkeypatch):
    game=loot_game();item=next(iter(game.items.ground.values()))
    game.player.x,game.player.y=item.position
    monkeypatch.setattr(game.world, 'visible', lambda origin, destination: False)
    game.commands.submit(PickupItem(item.item.id));game.tick()
    rejected=[event for event in game.events.views() if event.type=='pickup_rejected']
    assert len(rejected)==1 and rejected[0].target_id==item.item.id
    assert rejected[0].data['message']=='loot blocked or undiscovered'
    assert item.item.id in game.items.ground and not game.items.inventory.items()
