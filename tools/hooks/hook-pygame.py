"""Scriptfall uses OS fonts; omit pygame's unused GPL FreeSansBold resource."""
import platform
from pathlib import Path
from pygame import __file__
from PyInstaller.utils.hooks import collect_dynamic_libs
root = Path(__file__).parent
icon = root / ('pygame_icon_mac.bmp' if platform.system() == 'Darwin' else 'pygame_icon.bmp')
datas = [(str(icon), 'pygame')] if icon.is_file() else []
if platform.system() == 'Windows':
    binaries = [(source, '.') for source, _ in collect_dynamic_libs('pygame')]
