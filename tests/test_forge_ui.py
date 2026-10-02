"""Town forge input submits only confirmed ordinary commands; native layout smoke."""
from dataclasses import replace
from random import Random
import pygame
import pytest
import scriptfall
from scriptfall.game.commands import ExecuteItemBatch, SalvageItem, RerollAffix, ApplyLegendaryPower
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.simulation import Simulation
from scriptfall.ui.forge import ForgePanel
from scriptfall.ui.display import DisplayTransform


def key(value):return pygame.event.Event(pygame.KEYDOWN,key=value)


def fixture():
    game=Simulation(start='town')
    item=generate_item('iron_sword',Rarity.RARE,30,Random(1))
    game.items.inventory.add(item)
    from scriptfall.game.town import NPCS
    game.player.x,game.player.y=NPCS["town:blacksmith"].position
    game.crafting.balances.update(scrap=20,arcane_dust=20)
    return game,item,ForgePanel(open=True)


def test_salvage_confirmation_cancel_and_command_parity():
    game,item,panel=fixture();scriptfall.bind(game)
    panel.handle(key(pygame.K_DOWN),game.snapshot(),game.commands.submit)
    panel.handle(key(pygame.K_SPACE),game.snapshot(),game.commands.submit)
    panel.handle(key(pygame.K_RETURN),game.snapshot(),game.commands.submit)
    assert not game.commands.pending()
    assert panel.bulk.confirmation.ids==(item.id,)
    panel.handle(key(pygame.K_ESCAPE),game.snapshot(),game.commands.submit)
    assert not panel.bulk.confirmation and panel.open
    for _ in range(2):panel.handle(key(pygame.K_RETURN),game.snapshot(),game.commands.submit)
    command=game.commands.drain()[0]
    scriptfall.player.salvage_batch(scriptfall.player.preview_salvage((item.id,)))
    assert game.commands.drain()==(command,)


def test_reroll_preview_and_confirm_matches_python():
    game,item,panel=fixture();scriptfall.bind(game)
    panel.handle(key(pygame.K_r),game.snapshot(),game.commands.submit)
    panel.handle(key(pygame.K_a),game.snapshot(),game.commands.submit)
    command,lines=panel.preview(game.snapshot())
    assert isinstance(command,RerollAffix)
    assert 'Current' in lines[0] and 'Cost:' in lines[-1]
    for _ in range(2):panel.handle(key(pygame.K_RETURN),game.snapshot(),game.commands.submit)
    manual=game.commands.drain()[0]
    scriptfall.player.reroll(item.id,1,0)
    assert game.commands.drain()==(manual,)


def test_mouse_confirmation_scales_through_shared_transform():
    game,item,panel=fixture()
    transform=DisplayTransform((480,270),(960,540))
    # Scaled pointer selects the same stable ID shown in the salvage list.
    event=pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=(60,80))
    panel.handle(event,game.snapshot(),game.commands.submit,transform)
    assert panel.bulk.selected_ids=={item.id}
    for _ in range(2):
        event=pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=(100,500))
        panel.handle(event,game.snapshot(),game.commands.submit,transform)
    from scriptfall.game.item_safety import preview_batch
    assert game.commands.drain()==(ExecuteItemBatch(preview_batch(game.snapshot(),"salvage",(item.id,))),)


def test_forge_and_training_dummy_render_without_mutating_snapshot():
    pygame.font.init()
    from scriptfall.ui.presentation import Presentation
    from scriptfall.ui.app import draw
    from scriptfall.persistence.mappers import Preferences
    game,item,panel=fixture()
    surface=pygame.Surface((480,270));font=pygame.font.Font(None,12)
    before=game.snapshot()
    for tab in range(3):
        panel.tab=tab;panel.draw(surface,before,font)
    assert game.snapshot()==before
    game.start_training();game.tick()
    presentation=Presentation(Preferences(),audio=False)
    draw(surface,game,font,False,False,presentation=presentation)
    assert presentation.actor_sprite(game.snapshot().enemies[0],game.snapshot()).get_size()==(16,24)
