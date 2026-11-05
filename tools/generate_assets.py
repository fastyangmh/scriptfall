"""Rebuild Scriptfall's original pixel assets and synthesized sounds, offline.

No downloaded art, gameplay RNG, or runtime generation. All coordinates are pixels.
"""
import argparse
from pathlib import Path
import json
import math
import struct
import wave
import pygame

ROOT = Path(__file__).resolve().parents[1] / 'src/scriptfall/assets'
SKILL_ALIASES = {'spirit_bolt': 'fireball', 'summon_guard': 'war_cry', 'summon_spirit': 'chain_lightning', 'spirit_ward': 'war_cry', 'knight_strike': 'slash', 'shield_guard': 'counter', 'judgment': 'heavy_strike', 'sanctuary': 'bulwark', 'fury_strike': 'slash', 'heavy_swing': 'heavy_strike', 'ground_slam': 'bulwark', 'berserk': 'counter', 'assassin_cut': 'quick_strike', 'patient_mark': 'finisher', 'precision_strike': 'quick_strike', 'measured_step': 'shadowstep'}

# Sixteen-pixel silhouettes: strokes follow the action, rings mark its centres.
# Each entry contains the accent, polylines, and (x, y, radius) rings.
GEM_SKILL_GLYPHS = {
    'cinder_reach': ((249, 146, 78), (((2, 12), (6, 6), (9, 9), (13, 3)),), ((6, 6, 2), (12, 4, 2))),
    'shatterline_arrow': ((155, 221, 246), (((2, 13), (12, 3), (8, 3)), ((12, 3), (12, 7)), ((6, 9), (3, 7)), ((8, 7), (10, 11))), ()),
    'rime_halo': ((144, 225, 239), (((8, 1), (8, 3)), ((8, 12), (8, 14)), ((1, 8), (3, 8)), ((12, 8), (14, 8))), ((8, 8, 5), (8, 8, 3))),
    'gall_bloom': ((155, 218, 111), (((6, 11), (8, 8), (10, 11)), ((8, 8), (8, 12))), ((5, 7, 2), (8, 4, 2), (11, 7, 2))),
    'thunder_relay': ((208, 194, 249), (((2, 12), (7, 6), (7, 9), (13, 3)), ((7, 9), (12, 11))), ((2, 12, 1), (13, 3, 1), (12, 11, 1))),
    'lantern_concord': ((151, 231, 210), (((3, 7), (5, 3), (7, 7), (5, 11), (3, 7)), ((9, 9), (11, 5), (13, 9), (11, 13), (9, 9)), ((6, 8), (10, 9))), ()),
    'vesper_ring': ((242, 204, 132), (((3, 12), (5, 10)), ((11, 5), (13, 3))), ((8, 8, 5), (8, 8, 2))),
    'crater_fist': ((232, 153, 95), (((2, 7), (5, 4), (8, 7), (5, 10), (2, 7)), ((8, 7), (13, 3)), ((9, 8), (14, 8)), ((8, 9), (13, 13))), ()),
    'veil_needle': ((232, 169, 225), (((2, 11), (10, 3), (7, 4)), ((5, 13), (13, 5), (12, 8))), ()),
}

def generate(root=ROOT):
    """Generate a complete asset tree only when explicitly invoked."""
    ROOT = Path(root)
    for folder in ('characters', 'monsters', 'bosses', 'tiles', 'items', 'ui', 'audio'):
        (ROOT / folder).mkdir(parents=True, exist_ok=True)
    STATES = ('idle', 'walk', 'attack', 'cast', 'hit', 'death', 'dash', 'charge')
    DIRECTIONS = ('down', 'up', 'left', 'right')
    INK = (16, 18, 28)
    BONE = (215, 210, 174)
    manifest = {'sprites': {}, 'actors': {}, 'sounds': {}, 'clips': {
        state: {'frames': [0, 1, 2], 'fps': 6 if state == 'idle' else 10,
                'loop': state in ('idle', 'walk')} for state in STATES}}


    def save(key, surface, folder):
        path = f'{folder}/{key}.png'
        pygame.image.save(surface, str(ROOT / path))
        manifest['sprites'][key] = path


    def actor(name, color, kind='human', folder='monsters'):
        size = (24, 32) if folder == 'bosses' else (16, 24)
        atlas = pygame.Surface((size[0] * 12, size[1] * len(STATES)), pygame.SRCALPHA)
        for row, state in enumerate(STATES):
            for direction_index, direction in enumerate(DIRECTIONS):
                for frame in range(3):
                    s = pygame.Surface(size, pygame.SRCALPHA)
                    ox = (size[0] - 16) // 2
                    oy = size[1] - 24
                    bob = (frame % 2) if state in ('walk', 'idle', 'dash', 'charge') else 0
                    def rect(c, box):
                        x, y, w, h = box
                        pygame.draw.rect(s, c, (x + ox, y + oy + bob, w, h))
                    dark = tuple(max(0, c - 45) for c in color)
                    light = tuple(min(255, c + 30) for c in color)
                    if kind == 'hound':
                        if direction in ('left', 'right'):
                            rect(INK, (1, 11, 14, 9)); rect(color, (2, 12, 12, 5))
                            rect(light, (10, 10, 5, 4)); rect((250, 155, 70), (13, 12, 1, 1))
                            rect(dark, (3, 17, 2, 4 - frame % 2)); rect(dark, (10, 17, 2, 3 + frame % 2))
                            if direction == 'left':
                                s = pygame.transform.flip(s, True, False)
                        else:
                            rect(INK, (4, 8, 8, 13)); rect(color, (5, 9, 6, 10))
                            head_y = 14 if direction == 'down' else 7
                            rect(INK, (3, head_y, 10, 6)); rect(light, (4, head_y+1, 8, 4))
                            rect(dark, (3, head_y-1, 2, 4)); rect(dark, (11, head_y-1, 2, 4))
                            rect(dark, (3, 18, 2, 3-frame % 2)); rect(dark, (11, 18, 2, 2+frame % 2))
                            if direction == 'down':
                                rect((250, 155, 70), (5, 16, 1, 1)); rect((250, 155, 70), (10, 16, 1, 1))
                                rect(INK, (7, 18, 2, 2))
                    else:
                        rect(INK, (3, 5, 10, 16)); rect(dark, (4, 10, 8, 9))
                        rect(color, (5, 10, 6, 7)); rect(light, (5, 10, 2, 5))
                        face = BONE if kind == 'bone' else (184, 149, 119)
                        rect(INK, (4, 4, 8, 7)); rect(face, (5, 5, 6, 5))
                        if kind == 'robe':
                            rect(dark, (4, 4, 8, 3)); rect(dark, (3, 17, 10, 4))
                        elif kind == 'imp':
                            rect(color, (3, 2, 2, 5)); rect(color, (11, 2, 2, 5))
                            rect(color, (5, 5, 6, 5))
                        else:
                            rect(color, (4, 4, 8, 2))
                        if direction != 'up':
                            eye = 5 if direction == 'left' else 9 if direction == 'right' else 6
                            rect(INK, (eye, 7, 1, 1)); rect(INK, (9 if direction == 'down' else eye, 7, 1, 1))
                        rect((110, 90, 66), (4, 16, 8, 2))
                        if kind != 'robe':
                            rect(INK, (4, 19, 3, 3 - frame % 2)); rect(INK, (9, 19, 3, 2 + frame % 2))
                        arm_x = 2 if direction == 'left' else 12
                        arm_y = 8 - frame if state in ('attack', 'cast') else 11
                        rect(face, (arm_x, arm_y, 2, 5))
                        unarmed_or_bow = ('martial_artist', 'ranger', 'skeleton_archer', 'bone_skirmisher',
                                          'rogue', 'assassin', 'barbarian', 'crypt_mauler', 'ossuary_brute')
                        if name not in unarmed_or_bow:
                            weapon = (110, 210, 225) if kind == 'robe' else (180, 180, 163)
                            rect(INK, (arm_x, arm_y - 4, 2, 10)); rect(weapon, (arm_x, arm_y - 3, 1, 7))
                            if kind == 'robe':
                                rect((235, 185, 95), (arm_x - 1, arm_y - 4, 3, 3))
                        if name in ('ranger', 'skeleton_archer', 'bone_skirmisher'):
                            bow_x = 0 if direction == 'left' else 11
                            pygame.draw.arc(s, (174, 135, 85), (bow_x + ox, arm_y-3 + oy + bob, 5, 11),
                                            1.5 if direction == 'left' else -1.5,
                                            4.7 if direction == 'left' else 1.5, 2)
                            rect((218, 198, 150), (bow_x+2, arm_y-2, 1, 9))
                        # Original equipment silhouettes identify the playable
                        # role and tactical enemies even in monochrome. These
                        # are artwork only; the simulation owns all equipment.
                        if name == 'warrior':
                            rect(INK, (2, 9, 4, 4)); rect(light, (3, 9, 3, 2))
                            rect(light, (10, 10, 3, 2))
                        elif name == 'ranger':
                            rect(dark, (3, 3, 9, 4)); rect(color, (4, 2, 6, 3))
                            rect((198, 179, 120), (2, 10, 2, 9)); rect(BONE, (1, 7, 1, 5))
                        elif name == 'mage':
                            rect(INK, (2, 3, 12, 3)); rect(light, (3, 3, 10, 1))
                            rect(color, (6, 0, 4, 4)); rect(light, (7, 0, 2, 2))
                        elif name in ('rogue', 'assassin'):
                            rect(dark, (3, 3, 10, 4)); rect(color, (5, 2, 6, 3))
                            rect(dark, (4, 8, 8, 2))
                            rect(BONE, (1, arm_y+1, 1, 4)); rect(BONE, (14, arm_y-1, 1, 4))
                            if name == 'rogue':
                                rect(color, (2, 14, 2, 6)); rect(light, (4, 11, 2, 3))
                            else:
                                rect((213, 107, 129), (4, 9, 8, 2))
                                rect((150, 60, 94), (1, 10, 3, 3)); rect((150, 60, 94), (0, 12, 2, 4))
                                rect(light, (11, 4, 2, 2))
                        elif name == 'martial_artist':
                            rect((163, 55, 53), (3, 5, 10, 2)); rect((163, 55, 53), (1, 6, 3, 2))
                            rect(face, (1, arm_y, 4, 5)); rect(face, (11, arm_y-1, 4, 5))
                            rect(BONE, (1, arm_y+3, 4, 2)); rect(BONE, (11, arm_y+2, 4, 2))
                            rect(INK, (4, 16, 8, 2)); rect(BONE, (7, 16, 2, 4))
                        elif name == 'summoner':
                            rect(dark, (2, 4, 12, 5)); rect(color, (4, 3, 8, 4))
                            rect(BONE, (2, 0, 2, 6)); rect(BONE, (12, 0, 2, 6))
                            rect(BONE, (3, 1, 3, 2)); rect(BONE, (10, 1, 3, 2))
                            rect((135, 239, 196), (arm_x-1, arm_y-5, 3, 4))
                            rect(BONE, (7, 12, 2, 2))
                        elif name == 'knight':
                            rect(INK, (3, 2, 10, 8)); rect(light, (4, 3, 8, 6))
                            rect(INK, (5, 6, 6, 2)); rect((224, 180, 92), (7, 0, 2, 5))
                            shield_x = 10 if direction == 'left' else 0
                            rect(INK, (shield_x, 10, 6, 10)); rect(color, (shield_x+1, 11, 4, 7))
                            rect((224, 180, 92), (shield_x+2, 11, 1, 7)); rect((224, 180, 92), (shield_x+1, 13, 4, 1))
                            rect(INK, (shield_x+1, 19, 4, 2))
                        elif name == 'barbarian':
                            rect((148, 88, 56), (7, 0, 3, 6))
                            rect(face, (1, 10, 5, 7)); rect(face, (10, 10, 5, 7))
                            rect((114, 95, 77), (2, 9, 4, 3)); rect((114, 95, 77), (10, 9, 4, 3))
                            rect(face, (6, 11, 4, 5)); rect((222, 198, 155), (3, 17, 10, 2))
                            rect((98, 68, 45), (arm_x, arm_y-4, 2, 12))
                            rect(INK, (max(0, arm_x-2), arm_y-4, 5, 6)); rect(BONE, (max(0, arm_x-2), arm_y-3, 4, 4))
                        elif name == 'bone_skirmisher':
                            rect((91, 181, 163), (3, 8, 10, 3)); rect((91, 181, 163), (1, 10, 3, 3))
                            rect(BONE, (2, 4, 1, 4)); rect(BONE, (1, 5, 1, 4))
                        elif name == 'ossuary_brute':
                            rect(INK, (0, 9, 16, 9)); rect(color, (1, 10, 14, 6))
                            rect(BONE, (1, 10, 3, 7)); rect(BONE, (12, 10, 3, 7))
                            for rib_y in (11, 14):
                                rect(BONE, (5, rib_y, 6, 1))
                            rect(BONE, (7, 10, 2, 7)); rect(dark, (4, 18, 8, 3))
                        elif name == 'crypt_mauler':
                            rect(INK, (1, 9, 5, 7)); rect(light, (2, 10, 4, 5))
                            rect((113, 77, 48), (12, arm_y-2, 2, 12))
                            rect(INK, (9, arm_y-4, 7, 5)); rect((198, 176, 143), (10, arm_y-3, 6, 3))
                            rect((198, 176, 143), (3, 3, 10, 3))
                        elif name == 'cinder_hexer':
                            rect(dark, (4, 1, 8, 5)); rect(light, (5, 1, 1, 3)); rect(light, (10, 1, 1, 3))
                            rect((227, 144, 211), (arm_x-1, arm_y-7, 1, 5))
                            rect((227, 144, 211), (min(15, arm_x+2), arm_y-7, 1, 5))
                            rect((227, 144, 211), (arm_x, arm_y-3, 2, 1))
                            rect(light, (2, 18, 12, 2))
                        elif name == 'crypt_keeper':
                            rect(BONE, (6, 0, 4, 5)); rect(BONE, (4, 2, 8, 1))
                            rect(INK, (0, 9, 7, 12)); rect((119, 177, 198), (1, 10, 5, 10))
                            rect(BONE, (3, 12, 1, 6)); rect(BONE, (2, 14, 3, 1))
                        elif name == 'ember_cantor':
                            rect((248, 192, 92), (2, 1, 12, 2)); rect((248, 192, 92), (1, 2, 2, 5))
                            rect((248, 192, 92), (13, 2, 2, 5)); rect(light, (1, 18, 14, 3))
                            rect((248, 192, 92), (7, 11, 2, 6))
                        if folder == 'bosses':
                            rect((215, 172, 90), (3, 1, 10, 3)); rect(INK, (3, 0, 2, 3)); rect(INK, (11, 0, 2, 3))
                    if state == 'hit':
                        mask = pygame.mask.from_surface(s)
                        flash = mask.to_surface(setcolor=(255, 239, 205), unsetcolor=(0, 0, 0, 0))
                        s = flash if frame == 0 else s
                    if state == 'death':
                        s = pygame.transform.rotate(s, 90)
                        s.set_alpha(230 - frame * 65)
                    clipped = pygame.Surface(size, pygame.SRCALPHA)
                    clipped.blit(s, ((size[0] - s.get_width()) // 2, size[1] - s.get_height()))
                    atlas.blit(clipped, (size[0] * (direction_index * 3 + frame), size[1] * row))
        save(name, atlas, folder)
        manifest['actors'][name] = {'size': list(size), 'states': list(STATES), 'directions': list(DIRECTIONS)}


    for name, color, kind in [('warrior', (88, 156, 182), 'human'), ('ranger', (105, 153, 106), 'human'),
        ('mage', (133, 113, 188), 'robe'), ('rogue', (143, 106, 178), 'human'),
        ('martial_artist', (202, 148, 75), 'human'), ('summoner', (86, 162, 139), 'robe'),
        ('knight', (158, 177, 191), 'human'), ('barbarian', (168, 114, 78), 'human'),
        ('assassin', (86, 78, 113), 'human')]:
        actor(name, color, kind, 'characters')
    for name, color, kind in [('skeleton', (164, 170, 157), 'bone'), ('fallen', (161, 83, 77), 'imp'),
        ('zombie', (102, 123, 79), 'human'), ('skeleton_archer', (158, 137, 91), 'bone'),
        ('cultist', (115, 80, 143), 'robe'), ('imp', (185, 91, 54), 'imp'),
        ('hellhound', (161, 70, 50), 'hound'), ('pyromancer', (176, 100, 51), 'robe'),
        ('bone_knight', (138, 152, 159), 'bone'), ('wraith', (106, 167, 187), 'robe'),
        ('crypt_mauler', (142, 116, 89), 'human'), ('ember_cantor', (179, 110, 52), 'robe'),
        ('bone_skirmisher', (126, 169, 148), 'bone'), ('ossuary_brute', (153, 132, 110), 'bone'),
        ('cinder_hexer', (142, 84, 145), 'robe'), ('crypt_keeper', (113, 152, 172), 'bone')]:
        actor(name, color, kind)
    actor('grave_warden', (130, 115, 162), 'bone', 'bosses')
    actor('ash_tyrant', (176, 80, 49), 'imp', 'bosses')

    for theme, floor, wall, edge in [('ashen_catacombs', (36, 42, 48), (65, 65, 75), (102, 101, 114)),
                                    ('infernal_crypt', (48, 33, 32), (83, 47, 39), (143, 78, 48))]:
        for kind in ('floor', 'wall'):
            for variant in range(4):
                s = pygame.Surface((16, 16))
                s.fill(INK)
                color = floor if kind == 'floor' else wall
                pygame.draw.rect(s, color, (0, 0, 15, 15))
                if kind == 'wall':
                    pygame.draw.line(s, edge, (0, 1), (14, 1)); pygame.draw.line(s, INK, (0, 8), (15, 8))
                    pygame.draw.line(s, INK, (7, 0), (7, 7)); pygame.draw.line(s, INK, (4, 8), (4, 15))
                else:
                    pygame.draw.line(s, tuple(c + 8 for c in floor), (1, 1), (13, 1))
                    if variant:
                        pygame.draw.lines(s, INK, False, [(4, 3), (6, 6), (4, 8), (7, 12)])
                    if variant == 2:
                        pygame.draw.rect(s, (123, 114, 90), (11, 10, 3, 1)); pygame.draw.rect(s, (103, 96, 80), (12, 9, 1, 3))
                    if variant == 3:
                        pygame.draw.rect(s, (126, 73, 44) if theme == 'infernal_crypt' else (63, 73, 64), (10, 4, 2, 2))
                save(f'{theme}_{kind}_{variant}', s, 'tiles')

    for kind in ('door_closed', 'door_open', 'chest_closed', 'chest_open', 'shrine_healing', 'shrine_power', 'shrine_used', 'portal_active', 'portal_locked'):
        s = pygame.Surface((16, 24), pygame.SRCALPHA)
        if kind.startswith('door'):
            pygame.draw.rect(s, INK, (1, 3, 14, 21)); pygame.draw.rect(s, (110, 82, 59), (2, 4, 12, 19))
            for x in (5, 9): pygame.draw.line(s, (57, 47, 41), (x, 5), (x, 21))
            pygame.draw.rect(s, (167, 136, 83), (3, 8, 10, 2)); pygame.draw.rect(s, (167, 136, 83), (3, 17, 10, 2))
            if kind.endswith('open'): pygame.draw.rect(s, INK, (4, 5, 10, 19))
        elif kind.startswith('chest'):
            pygame.draw.rect(s, INK, (1, 10, 14, 13)); pygame.draw.rect(s, (141, 93, 48), (2, 11, 12, 10))
            pygame.draw.rect(s, (218, 177, 89), (2, 14, 12, 2)); pygame.draw.rect(s, (218, 177, 89), (7, 13, 2, 5))
            if kind.endswith('open'): pygame.draw.rect(s, INK, (3, 11, 10, 4)); pygame.draw.rect(s, (170, 130, 67), (2, 7, 12, 3))
        elif kind.startswith('shrine'):
            color = (91, 193, 160) if kind.endswith('healing') else (223, 173, 85) if kind.endswith('power') else (100, 101, 110)
            pygame.draw.rect(s, (71, 76, 85), (3, 20, 10, 3)); pygame.draw.rect(s, (120, 125, 135), (6, 10, 4, 10))
            pygame.draw.polygon(s, color, [(8, 2), (12, 8), (8, 13), (4, 8)])
            if kind.endswith('healing'):
                pygame.draw.line(s, (220, 243, 220), (8, 5), (8, 10)); pygame.draw.line(s, (220, 243, 220), (6, 7), (10, 7))
        else:
            color = (105, 199, 197) if kind.endswith('active') else (83, 75, 101)
            pygame.draw.ellipse(s, (60, 57, 73), (1, 1, 14, 22), 3); pygame.draw.ellipse(s, color, (3, 3, 10, 18), 2)
            pygame.draw.rect(s, (118, 107, 87), (0, 21, 16, 3))
        save(kind, s, 'tiles')

    skills = ('slash', 'whirlwind', 'charge', 'war_cry', 'basic_shot', 'multishot', 'dash', 'rain_of_arrows', 'fireball', 'frost_nova', 'teleport', 'chain_lightning',
              'quick_strike', 'fan_of_knives', 'shadowstep', 'finisher', 'poison_blade', 'poison_trap',
              'jab', 'roundhouse', 'dash_strike', 'counter', 'flurry', 'spirit_burst',
              'cleave', 'heavy_strike', 'bulwark', 'rally', 'aimed_shot', 'piercing_shot', 'binding_arrow', 'reposition',
              'flame_wave', 'ice_lance', 'lightning_orb', 'arcane_pulse', 'crippling_cut', 'venom_burst', 'palm_strike', 'centering')
    for i, name in enumerate(skills):
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        color = ((197, 179, 136), (136, 188, 132), (169, 153, 224))[i // 4] if i < 12 else (167, 124, 207) if i < 18 else (221, 178, 102)
        pygame.draw.rect(s, INK, (0, 0, 16, 16)); pygame.draw.rect(s, (64, 61, 75), (0, 0, 16, 16), 1)
        if name in ('slash', 'charge', 'basic_shot', 'multishot', 'rain_of_arrows', 'quick_strike', 'finisher', 'jab', 'poison_blade', 'cleave', 'heavy_strike', 'aimed_shot', 'piercing_shot', 'binding_arrow', 'ice_lance', 'crippling_cut', 'palm_strike'):
            for j in range(3 if name in ('multishot', 'rain_of_arrows') else 1):
                x = 4 + j * 4
                pygame.draw.line(s, color, (x, 12), (x + 4, 3), 2); pygame.draw.line(s, color, (x + 4, 3), (x, 4))
        elif name in ('whirlwind', 'war_cry', 'frost_nova', 'teleport', 'fan_of_knives', 'poison_trap', 'roundhouse', 'counter', 'flurry', 'spirit_burst', 'bulwark', 'rally', 'arcane_pulse', 'venom_burst', 'centering'):
            pygame.draw.circle(s, color, (8, 8), 5, 2); pygame.draw.line(s, color, (8, 1), (8, 5))
            if name in ('war_cry', 'frost_nova'): pygame.draw.line(s, color, (1, 8), (14, 8))
        elif name in ('dash', 'chain_lightning', 'shadowstep', 'dash_strike', 'reposition', 'lightning_orb'):
            pygame.draw.lines(s, color, False, [(2, 12), (8, 8), (5, 6), (13, 2)], 2)
        else:
            pygame.draw.polygon(s, (237, 149, 77), [(3, 13), (3, 8), (8, 2), (9, 7), (13, 10), (10, 14)])
        save('icon_' + name, s, 'ui')
    for name, (color, strokes, rings) in GEM_SKILL_GLYPHS.items():
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        s.fill(INK)
        pygame.draw.rect(s, (64, 61, 75), s.get_rect(), 1)
        for stroke in strokes:
            pygame.draw.lines(s, color, False, stroke)
        for x, y, radius in rings:
            pygame.draw.circle(s, color, (x, y), radius, 1)
        save('icon_' + name, s, 'ui')
    for name in ('sword', 'axe', 'bow', 'staff', 'wand', 'helmet', 'chest', 'gloves', 'boots', 'shield', 'focus', 'amulet', 'ring'):
        s = pygame.Surface((8, 8), pygame.SRCALPHA)
        color = (204, 194, 150)
        if name in ('ring', 'amulet', 'focus'): pygame.draw.circle(s, color, (4, 4), 3, 1)
        elif name in ('sword', 'axe', 'staff', 'wand', 'bow'):
            pygame.draw.line(s, color, (1, 7), (6, 1), 2); pygame.draw.line(s, (123, 100, 65), (1, 4), (4, 7))
        else:
            pygame.draw.polygon(s, color, [(1, 2), (3, 0), (6, 1), (7, 6), (4, 7), (1, 6)])
        save('item_' + name, s, 'items')

    sounds = {'melee': (120, .08), 'arrow': (660, .09), 'cast': (420, .14), 'explosion': (65, .2),
              'critical': (880, .12), 'hurt': (95, .12), 'death': (180, .16), 'boss': (55, .3),
              'select': (660, .035), 'equip': (520, .08), 'pickup': (990, .08), 'menu': (330, .06)}
    for name, (frequency, duration) in sounds.items():
        samples = []
        for i in range(int(22050 * duration)):
            t = i / 22050
            envelope = (1 - t / duration) ** 2
            value = math.sin(2 * math.pi * frequency * t * (1 - .35 * t / duration))
            value += .25 * math.sin(2 * math.pi * frequency * 2.03 * t)
            samples.append(struct.pack('<h', int(value * envelope * 6500)))
        path = f'audio/{name}.wav'
        with wave.open(str(ROOT / path), 'wb') as wav:
            wav.setparams((1, 2, 22050, 0, 'NONE', 'not compressed')); wav.writeframes(b''.join(samples))
        manifest['sounds'][name] = path
    # Low-volume ambient loops; intentionally simple placeholders.
    for index, name in enumerate(('town', 'ashen_catacombs', 'infernal_crypt', 'boss_music')):
        path = f'audio/{name}.wav'
        with wave.open(str(ROOT / path), 'wb') as wav:
            wav.setparams((1, 2, 22050, 0, 'NONE', 'not compressed'))
            wav.writeframes(b''.join(struct.pack('<h', int(900 * math.sin(2 * math.pi * (55 + index * 11) * i / 22050)
                + 350 * math.sin(2 * math.pi * (110 + index * 22) * i / 22050))) for i in range(44100)))
        manifest['sounds'][name] = path
    # F19 reuses the established icon shapes; no generated art is overwritten here.
    for name, base in (('pressing_advance', 'charge'), ('spacing_shot', 'aimed_shot'), ('thermal_exchange', 'ice_lance'), ('venom_throw', 'poison_blade'), ('turning_sweep', 'roundhouse'), ('directed_ward', 'centering'), ('resolve_wave', 'cleave'), ('fury_surge', 'rally'), ('prepared_dart', 'basic_shot')):
        manifest['sprites']['icon_' + name] = manifest['sprites']['icon_' + base]
    for name, base in SKILL_ALIASES.items():
        manifest['sprites']['icon_' + name] = manifest['sprites']['icon_' + base]
    (ROOT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=ROOT,
                        help='Asset tree to generate; defaults to maintained assets')
    args = parser.parse_args()
    manifest = generate(args.output_dir)
    print(f'Generated {len(manifest["sprites"])} sprites and {len(manifest["sounds"])} sounds')


if __name__ == '__main__':
    main()
