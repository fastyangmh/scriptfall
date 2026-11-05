"""Read-only snapshot/event consumer: tick-based animations, camera and bounded VFX.

Projectiles are visual representations of already resolved hits, never colliders.
"""
from collections import deque
from dataclasses import dataclass
from math import atan2, cos, dist, hypot, sin
import pygame
from scriptfall.ui.assets import Assets
from scriptfall.ui.audio import Audio
from scriptfall.persistence.mappers import Preferences
from scriptfall.game.items.powers import LEGENDARY_POWERS

SKILL_EFFECTS = {
    'cinder_reach': ('lightning', (249, 146, 78), 4),
    'shatterline_arrow': ('chain_shot', (155, 221, 246), 4),
    'rime_halo': ('area_boundary', (144, 225, 239), 0),
    'gall_bloom': ('trap_marker', (155, 218, 111), 7),
    'thunder_relay': ('lightning', (208, 194, 249), 4),
    'lantern_concord': ('area_boundary', (151, 231, 210), 0),
    'vesper_ring': ('area_boundary', (242, 204, 132), 0),
    'crater_fist': ('slash', (232, 153, 95), 40),
    'veil_needle': ('paired_shot', (232, 169, 225), 3),
    'prepared_dart': ('arrow', (199, 173, 226), 4),
    'fury_surge': ('pulse', (249, 111, 76), 24),
    'resolve_wave': ('pulse', (119, 211, 224), 32),
    'directed_ward': ('pulse', (127, 227, 220), 24),
    'spirit_bolt': ('arrow', (184, 155, 241), 4),
    'spirit_ward': ('pulse', (127, 227, 220), 24),
    'summon_guard': ('pulse', (127, 227, 220), 22),
    'summon_spirit': ('pulse', (184, 155, 241), 22),
    'pressing_advance': ('trail', (231, 218, 178), 10),
    'spacing_shot': ('arrow', (163, 207, 138), 4),
    'thermal_exchange': ('pulse', (246, 151, 71), 30),
    'venom_throw': ('arrow', (114, 214, 114), 4),
    'turning_sweep': ('whirlwind', (235, 188, 99), 32),
    'assassin_cut': ('slash', (199, 173, 226), 20),
    'patient_mark': ('cold', (220, 180, 240), 12),
    'precision_strike': ('slash', (244, 124, 183), 24),
    'measured_step': ('trail', (174, 131, 217), 8),
    'fury_strike': ('slash', (230, 146, 99), 20),
    'heavy_swing': ('slash', (249, 111, 76), 24),
    'ground_slam': ('cold', (219, 170, 100), 30),
    'berserk': ('cold', (248, 100, 70), 18),
    'knight_strike': ('slash', (231, 218, 178), 20),
    'shield_guard': ('pulse', (119, 211, 224), 22),
    'judgment': ('slash', (242, 190, 96), 26),
    'sanctuary': ('pulse', (119, 211, 224), 32),
    'cleave': ('slash', (231, 218, 178), 35),
    'heavy_strike': ('slash', (247, 179, 87), 24),
    'bulwark': ('pulse', (119, 211, 224), 28),
    'rally': ('pulse', (232, 190, 104), 25),
    'aimed_shot': ('arrow', (227, 211, 160), 4),
    'piercing_shot': ('spread', (163, 207, 138), 4),
    'binding_arrow': ('arrow', (135, 218, 232), 14),
    'reposition': ('trail', (131, 201, 158), 8),
    'flame_wave': ('pulse', (246, 151, 71), 45),
    'ice_lance': ('cold', (135, 218, 232), 5),
    'lightning_orb': ('lightning', (204, 191, 253), 4),
    'arcane_pulse': ('pulse', (184, 155, 241), 38),
    'crippling_cut': ('slash', (199, 173, 226), 22),
    'venom_burst': ('pulse', (114, 214, 114), 35),
    'palm_strike': ('slash', (227, 188, 113), 22),
    'centering': ('pulse', (119, 211, 224), 24),
    'quick_strike': ('slash', (199, 173, 226), 20),
    'fan_of_knives': ('whirlwind', (180, 160, 209), 42),
    'shadowstep': ('trail', (174, 131, 217), 10),
    'finisher': ('slash', (244, 124, 183), 26),
    'poison_blade': ('slash', (114, 214, 114), 22),
    'poison_trap': ('pulse', (114, 214, 114), 36),
    'jab': ('slash', (227, 188, 113), 20),
    'roundhouse': ('whirlwind', (235, 188, 99), 32),
    'dash_strike': ('trail', (242, 190, 96), 10),
    'counter': ('pulse', (119, 211, 224), 22),
    'flurry': ('whirlwind', (248, 211, 136), 22),
    'spirit_burst': ('pulse', (127, 227, 220), 44),
    'slash': ('slash', (231, 218, 178), 18),
    'whirlwind': ('whirlwind', (216, 220, 197), 45),
    'charge': ('trail', (198, 185, 145), 10),
    'war_cry': ('pulse', (232, 190, 104), 42),
    'basic_shot': ('arrow', (227, 211, 160), 4),
    'multishot': ('spread', (163, 207, 138), 4),
    'dash': ('trail', (131, 201, 158), 8),
    'rain_of_arrows': ('rain', (193, 215, 162), 48),
    'fireball': ('fireball', (246, 151, 71), 12),
    'frost_nova': ('frost', (135, 218, 232), 55),
    'teleport': ('teleport', (184, 155, 241), 15),
    'chain_lightning': ('lightning', (204, 191, 253), 4),
}
ELITE_COLORS = {'fast': (185, 209, 116), 'armored': (175, 189, 209),
                'vampiric': (206, 101, 155), 'fire_enchanted': (242, 147, 64),
                'volatile': (255, 121, 60), 'warden': (110, 190, 255),
                'pursuer': (245, 195, 95), 'arcane_zone': (190, 110, 255),
                'frozen': (134, 211, 229), 'teleporting': (175, 146, 229)}


@dataclass
class ActorAnimation:
    position: tuple[float, float]
    state: str = 'idle'
    direction: str = 'down'
    since: int = 0
    until: int = 0

    def face(self, delta):
        dx, dy = delta
        if abs(dx) + abs(dy) > .01:
            self.direction = ('right' if dx > 0 else 'left') if abs(dx) > abs(dy) else ('down' if dy > 0 else 'up')

    def react(self, state, tick, duration=18):
        if self.state == 'death':
            return
        self.state, self.since, self.until = state, tick, tick + duration

    def observe(self, entity, tick):
        delta = tuple(a - b for a, b in zip(entity.position, self.position))
        self.face(delta)
        if not entity.alive and self.state != 'death':
            self.react('death', tick, 45)
        elif entity.alive and tick >= self.until:
            state = 'walk' if hypot(*delta) > .01 else 'idle'
            if state != self.state:
                self.state, self.since = state, tick
        self.position = entity.position


class Camera:
    def __init__(self, viewport=(360, 210)):
        self.viewport = viewport
        self.position = None
        self.tick = None

    def update(self, state, smooth=True, snap=False):
        goal = tuple(max(0, min(max(0, size - span), position - span / 2))
                     for size, span, position in zip((state.width, state.height), self.viewport, state.player.position))
        if self.position is None or snap:
            self.position = goal
        elif self.tick != state.tick:
            dt = max(0, min(60, state.tick - self.tick))
            factor = 1 - .83 ** dt if smooth else 1
            self.position = tuple(old + (new - old) * factor for old, new in zip(self.position, goal))
        self.tick = state.tick
        return tuple(round(value) for value in self.position)


@dataclass(frozen=True)
class Effect:
    kind: str
    tick: int
    origin: tuple[float, float]
    aim: tuple[float, float]
    color: tuple[int, int, int]
    radius: float = 12
    duration: int = 30
    label: str = ''
    inner_radius: float = 0


class Presentation:
    def __init__(self, preferences=None, *, audio=True, assets=None):
        self.preferences = preferences or Preferences()
        self.assets = assets or Assets()
        self.audio = Audio(self.assets, self.preferences, enabled=audio)
        self.camera = Camera()
        self.actors = {}
        self.corpses = deque(maxlen=32)
        self.effects = deque(maxlen=128)
        self.last_id = 0
        self.last_tick = None
        self.map_key = None
        self.minimap_view = self.minimap_layer = None
        self.offset = (0, 0)
        self.show_loot = True
        self.shake_until = 0
        self.notices = deque(maxlen=3)
        self.failure = None
        self.target_id = None

    def select_target(self, state, target_id):
        """Show selected intent only while the target is alive and visible."""
        self.target_id = next((e.id for e in state.enemies if e.id == target_id and e.alive), None)

    def configure(self, preferences):
        self.preferences = preferences
        self.audio.configure(preferences)

    def spawn(self, kind, tick, origin, aim=None, color=(232, 205, 156), radius=12, duration=30, label='', *, inner_radius=0):
        self.effects.append(Effect(kind, tick, origin, aim or origin, color, radius, duration, label, inner_radius))

    def _skill(self, event):
        data, tick = event.data, event.tick
        skill = data['skill_id']
        kind, color, radius = SKILL_EFFECTS[skill]
        origin, aim = data['origin'], data['aim']
        direction = data.get('direction')
        if direction is None:
            direction = tuple(a - b for a, b in zip(aim, origin))
        else:
            # Direction commands retain the caster position as the event's aim.
            # Resolve their presentation angle without changing authoritative data.
            aim = tuple(a + b for a, b in zip(origin, direction))
        actor = self.actors.get(0)
        if actor:
            actor.face(direction)
            animation = 'attack'
            if skill in ('dash', 'charge'):
                animation = skill
            elif kind in ('area_boundary', 'trap_marker') or skill in ('fireball', 'frost_nova', 'teleport', 'chain_lightning', 'war_cry'):
                animation = 'cast'
            actor.react(animation, tick)
        if kind in ('lightning', 'chain_shot'):
            start = origin
            for _, position in data['hits']:
                self.spawn('arrow' if kind == 'chain_shot' else kind, tick, start, position, color, duration=20)
                start = position
        elif kind == 'area_boundary':
            for center in data['area_centers']:
                self.spawn(kind, tick, center, color=color, radius=data['area_radius'], duration=18,
                           inner_radius=data['inner_radius'])
        elif kind == 'trap_marker':
            # Marks placement only. The actual detonation has its own event.
            self.spawn('pulse', tick, aim, color=color, radius=radius, duration=18)
        elif kind == 'paired_shot':
            trace_offset = -1
            for _, position in data['hits']:
                self.spawn('arrow', tick, (origin[0], origin[1] + trace_offset), position, color, duration=18)
                trace_offset *= -1
        elif kind == 'spread':
            angle = atan2(direction[1], direction[0])
            for delta in (-.42, 0, .42):
                end = (origin[0] + cos(angle + delta) * 100, origin[1] + sin(angle + delta) * 100)
                self.spawn('arrow', tick, origin, end, color, duration=22)
        elif kind == 'teleport':
            self.spawn('teleport', tick, origin, color=color, radius=radius)
            self.spawn('teleport', tick, data['position'], color=color, radius=radius)
        elif kind == 'trail':
            self.spawn(kind, tick, origin, data['position'], color, radius, duration=24)
        else:
            self.spawn(kind, tick, origin if kind not in ('rain',) else aim, aim, color, radius,
                       duration=24 if kind in ('arrow', 'fireball') else 30)
        if skill == 'fireball':
            self.spawn('explosion', tick, aim, color=color, radius=radius, duration=16)
        for power in data.get('powers', ()):
            # Additional-hit powers are displayed only by actual damage facts.
            if power not in ('whirlwind_echo', 'splitting_arrows', 'twin_flame', 'storm_of_arrows'):
                self.spawn('power', tick, data['position'], color=(247, 179, 87), radius=18,
                           label=LEGENDARY_POWERS[power].name, duration=38)

    def update(self, state, paused=False):
        map_key = (state.scene_id, state.character_id, state.class_id, state.map_kind, state.dungeon_theme)
        changed = self.map_key != map_key
        if changed or (self.last_tick is not None and state.tick < self.last_tick):
            self.effects.clear(); self.corpses.clear(); self.actors.clear(); self.notices.clear()
            self.target_id = None
            if self.last_tick is not None and state.tick < self.last_tick:
                self.last_id = 0
                self.failure = None
            if state.map_kind == 'dungeon':
                self.failure = None
            self.map_key = map_key
            self.shake_until = 0
        current = {entity.id: entity for entity in (state.player, *state.enemies)}
        for id in set(self.actors) - set(current):
            del self.actors[id]
        if self.last_tick != state.tick or changed:
            for entity in current.values():
                actor = self.actors.setdefault(entity.id, ActorAnimation(entity.position, since=state.tick))
                old_position = actor.position
                actor.observe(entity, state.tick)
                if entity.alive and dist(old_position, entity.position) > 18 and entity.elite_modifiers:
                    self.spawn('teleport', state.tick, old_position, color=(182, 143, 220))
                    self.spawn('teleport', state.tick, entity.position, color=(182, 143, 220))
        self.select_target(state, self.target_id)
        # Several commands can resolve in one tick. Tick age alone cannot
        # separate an outgoing cast/death from the scene shown after a portal
        # or retreat. Preserve event order within the current scene instead.
        transitions = ('dungeon_entered',) if state.map_kind == 'dungeon' else ('dungeon_completed', 'run_failed')
        scene_event_id = max((event.id for event in state.events if event.type in transitions), default=0) if changed else 0
        sounds = 0
        for event in state.events:
            if event.id <= self.last_id:
                continue
            self.last_id = event.id
            if event.type == 'run_failed' and event.id >= scene_event_id:
                data = event.data
                context = f'Trial {data["challenge"]}' if data.get('challenge') else f'Tier {data.get("tier", "?")}'
                theme = str(data.get('theme', 'Dungeon')).replace('_', ' ')
                if data.get('reason') == 'returned_to_town':
                    lines = (f'RETURNED TO TOWN / Run {data["run"]} abandoned',
                             f'{theme} / {context} / no completion rewards',
                             'XP and owned items retained; ground loot lost')
                else:
                    cause = data.get('damage_type', 'unknown')
                    lines = (f'YOU DIED / Run {data["run"]} failed',
                             f'{theme} / {context} / damage: {cause}',
                             'Returned to town; XP and items retained')
                self.failure = (state.tick, lines)
            # Historical events may outlive a map or a dropped render frame.
            if state.tick - event.tick > 60 or (changed and event.tick < state.tick):
                continue
            outgoing = event.id < scene_event_id
            if outgoing and event.type != 'level_up':
                continue
            if sounds < 8 and state.tick - event.tick < 18 and not paused:
                sounds += bool(self.audio.event(event))
            if outgoing:
                self.notices.append((event.tick, f'LEVEL {event.data["level"]}'))
                continue
            if event.type == 'skill_cast':
                if event.target_id is not None:
                    self.select_target(state, event.target_id)
                self._skill(event)
            elif event.type in ('player_damaged', 'enemy_damaged'):
                data = event.data
                position = data['position']
                color = (255, 223, 121) if data['critical'] else (244, 166, 139)
                if self.preferences.damage_numbers:
                    stack = min(4, sum(e.kind == 'number' and e.tick == event.tick and e.aim == position
                                       for e in self.effects))
                    number_position = (position[0] + (6 if stack % 2 else -6) if stack else position[0],
                                       position[1] - stack * 11)
                    self.spawn('number', event.tick, number_position, aim=position, color=color,
                               label=f'{data["amount"]:.0f}' + ('!' if data['critical'] else ''), duration=42)
                self.spawn('impact', event.tick, position, color=color, radius=6, duration=12)
                if event.target_id in self.actors:
                    self.actors[event.target_id].react('hit', event.tick, 8)
                source = current.get(event.source_id)
                if source and source.id != 0:
                    self.actors[source.id].face(tuple(a - b for a, b in zip(position, source.position)))
                    self.actors[source.id].react('attack', event.tick)
                    if source.monster_id in ('skeleton_archer', 'cultist', 'pyromancer', 'ember_cantor', 'wraith', 'ash_tyrant', 'bone_skirmisher', 'cinder_hexer', 'crypt_keeper'):
                        kind = 'arrow' if source.monster_id in ('skeleton_archer', 'bone_skirmisher', 'crypt_keeper') else 'cold' if source.monster_id == 'wraith' else 'enemy_fire'
                        self.spawn(kind, event.tick, source.position, position, (246, 134, 90), duration=24)
                    if 'vampiric' in source.elite_modifiers:
                        self.spawn('lightning', event.tick, position, source.position, (219, 115, 167), duration=18)
                power = data.get('legendary_power_id')
                if power:
                    kind = 'whirlwind' if power == 'whirlwind_echo' else 'rain' if power == 'storm_of_arrows' else 'explosion'
                    self.spawn(kind, event.tick + 5, position, color=(247, 179, 87), radius=24,
                               label=LEGENDARY_POWERS[power].name, duration=25)
                if data['critical'] or power == 'twin_flame':
                    self.shake_until = max(self.shake_until, event.tick + 8)
            elif event.type in ('poison_applied', 'burn_applied', 'retaliation_triggered', 'trap_triggered', 'combo_finisher', 'flow_changed', 'counter_triggered'):
                target = current.get(event.target_id)
                position = event.data.get('position') or (target.position if target else state.player.position)
                color = (246, 151, 71) if event.type == 'burn_applied' else (110, 219, 118) if event.type in ('poison_applied', 'trap_triggered') else (120, 225, 219) if event.type in ('flow_changed', 'counter_triggered', 'retaliation_triggered') else (245, 121, 183)
                self.spawn('pulse', event.tick, position, color=color, radius=event.data.get('radius', 18), duration=20)
            elif event.type == 'enemy_died':
                entity = event.data['enemy']
                self.corpses.append((event.tick, entity))
                if entity.id in self.actors:
                    self.actors[entity.id].react('death', event.tick, 45)
            elif event.type == 'player_healed':
                if self.preferences.damage_numbers:
                    self.spawn('number', event.tick, state.player.position, color=(129, 229, 165), label=f'+{event.data["amount"]:.0f}', duration=42)
            elif event.type == 'boss_ability':
                source = self.actors.get(event.source_id)
                if source:
                    source.react('cast', event.tick, 36)
                self.spawn('pulse', event.tick, event.data['position'], color=(224, 139, 88), radius=30)
                self.shake_until = event.tick + 10
            elif event.type in ('door_opened', 'chest_opened', 'shrine_activated'):
                obj = next((obj for obj in state.objects if obj.id == event.target_id), None)
                if obj:
                    self.spawn('pulse', event.tick, obj.position, color=(169, 215, 160), radius=12)
            elif event.type == 'consumable_rejected':
                self.notices.append((event.tick, str(event.data['message'])))
            elif event.type in ('level_up', 'boss_spawned', 'boss_killed'):
                message = f'LEVEL {event.data["level"]}' if event.type == 'level_up' else event.data['enemy'].name + (' DEFEATED' if event.type == 'boss_killed' else '')
                self.notices.append((event.tick, message))
                self.spawn('pulse', event.tick, state.player.position, color=(225, 208, 133), radius=30)
        self.effects = deque((e for e in self.effects if state.tick < e.tick + e.duration), maxlen=128)
        self.corpses = deque((c for c in self.corpses if state.tick - c[0] < 45), maxlen=32)
        self.notices = deque((n for n in self.notices if state.tick - n[0] < 120), maxlen=3)
        self.offset = self.camera.update(state, self.preferences.smooth_camera, snap=changed)
        if self.preferences.screen_shake and not self.preferences.reduced_flashes and state.tick < self.shake_until:
            self.offset = (self.offset[0] + (1 if state.tick % 2 else -1), self.offset[1])
        if self.failure and state.tick - self.failure[0] >= 600:
            self.failure = None
        self.last_tick = state.tick
        self.audio.ambience(state, paused)

    def actor_sprite(self, entity, state):
        if entity.monster_id == 'training_dummy':
            # Small original target sprite, cached by presentation only.
            if not hasattr(self, '_dummy_sprite'):
                self._dummy_sprite = pygame.Surface((16, 24), pygame.SRCALPHA)
                pygame.draw.rect(self._dummy_sprite, (115, 76, 47), (7, 3, 3, 21))
                pygame.draw.rect(self._dummy_sprite, (170, 129, 75), (1, 6, 14, 3))
                pygame.draw.circle(self._dummy_sprite, (213, 188, 130), (8, 9), 6)
                pygame.draw.circle(self._dummy_sprite, (152, 71, 65), (8, 9), 3)
            return self._dummy_sprite
        name = state.class_name.lower().replace(' ', '_') if entity.id == 0 else entity.monster_id or 'skeleton'
        actor = self.actors.get(entity.id, ActorAnimation(entity.position, since=state.tick))
        animation = 'idle' if self.preferences.reduced_flashes and actor.state == 'hit' else actor.state
        return self.assets.animation(name, animation, actor.direction, state.tick - actor.since)

    def draw_effects(self, surface, state, font):
        ox, oy = self.offset
        def point(position):
            return round(position[0] - ox), round(position[1] - oy)
        for trap in state.traps:
            pygame.draw.circle(surface, (114, 214, 114) if trap.armed else (123, 143, 101), point(trap.position), 7, 1)
        for effect in self.effects:
            age = state.tick - effect.tick
            if age < 0:
                continue
            progress = age / effect.duration
            x, y = point(effect.origin)
            end = point(effect.aim)
            color = effect.color
            if effect.kind == 'number':
                label = font.render(effect.label, False, color)
                surface.blit(label, (x - label.get_width() // 2, round(y - 22 - age / 3)))
            elif effect.kind in ('arrow', 'fireball', 'cold', 'enemy_fire'):
                # Hits have already resolved. Trace to the impact immediately;
                # never imply a travelling projectile that can still be dodged.
                if age < 6:
                    pygame.draw.line(surface, color, (x, y), end)
                pygame.draw.circle(surface, color, end, max(1, round(4 * (1 - progress))), 1)
            elif effect.kind == 'lightning':
                dx, dy = end[0] - x, end[1] - y
                points = [(x, y)] + [(round(x + dx * i / 5 + (3 if i % 2 else -3)), round(y + dy * i / 5 + (i % 2 * 4 - 2))) for i in range(1, 5)] + [end]
                pygame.draw.lines(surface, color, False, points, 1)
            elif effect.kind == 'trail':
                for i in range(6):
                    px, py = round(x + (end[0] - x) * i / 5), round(y + (end[1] - y) * i / 5)
                    pygame.draw.rect(surface, color, (px - 2, py - 8, 4, 9), 1)
            elif effect.kind == 'slash':
                angle = atan2(end[1] - y, end[0] - x)
                points = [(round(x + cos(angle - .9 + i * .18) * effect.radius), round(y + sin(angle - .9 + i * .18) * effect.radius)) for i in range(11)]
                pygame.draw.lines(surface, color, False, points, 2)
            elif effect.kind == 'area_boundary':
                width = 1 if self.preferences.reduced_flashes else 2
                pygame.draw.circle(surface, color, (x, y), max(1, round(effect.radius)), width)
                if effect.inner_radius:
                    pygame.draw.circle(surface, color, (x, y), max(1, round(effect.inner_radius)), width)
            elif effect.kind == 'rain':
                pygame.draw.circle(surface, color, (x, y), round(effect.radius), 1)
                for i in range(7):
                    px, py = x + (i * 17 % 65) - 32, y + (i * 13 % 55) - 27
                    py -= round((1 - progress) * 16)
                    pygame.draw.line(surface, color, (px - 3, py - 8), (px, py))
                    pygame.draw.line(surface, color, (px - 3, py), (px + 3, py))
            elif effect.kind == 'impact':
                if not self.preferences.reduced_flashes:
                    for i in range(6):
                        angle = i * 1.047
                        r = 2 + progress * 8
                        pygame.draw.rect(surface, color, (round(x + cos(angle) * r), round(y + sin(angle) * r), 2, 2))
            else:
                radius = max(1, round(effect.radius * (.4 + .6 * progress)))
                pygame.draw.circle(surface, color, (x, y), radius, 1 if self.preferences.reduced_flashes else 2)
                if effect.kind == 'frost':
                    for i in range(8):
                        angle = i * .7854
                        px, py = round(x + cos(angle) * radius), round(y + sin(angle) * radius)
                        pygame.draw.line(surface, color, (px - 3, py), (px + 3, py))
                        pygame.draw.line(surface, color, (px, py - 3), (px, py + 3))
                if effect.kind in ('whirlwind', 'teleport', 'power', 'explosion'):
                    for i in range(4):
                        angle = progress * 6 + i * 1.57
                        px, py = round(x + cos(angle) * radius), round(y + sin(angle) * radius)
                        pygame.draw.line(surface, color, (px - 2, py - 3), (px + 2, py + 3))
                if effect.label:
                    surface.blit(font.render(effect.label[:28], False, color), (x - 35, y - radius - 12))
