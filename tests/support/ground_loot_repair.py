"""Reusable setup and drivers for ground loot repair tests."""
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.game_screen import SIZE


def physical(point,window):
    view=DisplayTransform(SIZE,window).rect
    return view.x+point[0]*view.width/SIZE[0],view.y+point[1]*view.height/SIZE[1]
