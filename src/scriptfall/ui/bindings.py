"""Named keyboard intentions. Contexts explicitly own their local shortcuts.

The registry owns defaults; compiled maps accept validated user overrides.
No character data or domain commands depend on SDL keys.
"""
from types import MappingProxyType
import os
# Custom settings validation can run in a structured-output/headless process.
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')
import pygame
import warnings
from dataclasses import dataclass

DEFAULT_BINDINGS = MappingProxyType({
    'move_up': ('up',), 'move_left': ('left',),
    'move_down': ('down',), 'move_right': ('right',),
    'basic_attack': ('space',), 'evade': ('c',),
    **{f'skill_slot_{i}': (str(i),) for i in range(1, 5)},
    'focus_minions': ('g',), 'regroup_minions': ('h',),
    'use_health_potion': ('q',), 'interact': ('e',), 'pickup': ('f',),
    'inventory': ('i',), 'build_panel': ('b',), 'world_info': ('m',), 'programming_window': ('f4',),
    'settings': ('f3',), 'back': ('escape',), 'loot_labels': ('v',),
    'target_next': ('tab',), 'target_previous': ('z',), 'clear_target': ('backspace',),
    'aim_nearer': ('-',), 'aim_farther': ('=',),
    'toggle_log': ('l',), 'restart': ('r',), 'theme': ('t',),
    'trials': ('n',), 'previous_tier': ('[',), 'next_tier': (']',),
    'run_script': ('f5',), 'pause_script': ('f6',), 'pause_simulation': ('f7',),
    'step_simulation': ('f8',), 'stop_script': ('f9',), 'api_reference': ('f10',),
    'template': ('f11',), 'events': ('f12',), 'console': ('`',),
})

# Keys may overlap between mutually exclusive contexts, never inside a context.
POINTER_ACTIONS = {
    'game': 'pointer_primary', 'inventory': 'select_item', 'build': 'select_skill_slot',
    'merchant': 'select_offer_or_service', 'forge': 'select_crafting_option',
    'enhance': 'select_enhancement_option', 'menu': 'select_menu_option',
    'editor': 'place_cursor',
}

CONTEXT_BINDINGS = {
    'gems': {'place': ('e',), 'rotate': ('r',), 'remove': ('u',), 'learn': ('l',),
             'shape': ('v',), 'reroll': ('f2',), 'auto': ('a',), 'mastery': ('m',),
             **{f'bind_{i}': (str(i),) for i in range(1, 5)}},
    'navigation': {'focus_next': ('tab',), 'previous_tab': ('[',), 'next_tab': (']',)},
    'world_info': {'focus_next': ('tab',), 'previous_tab': ('[',), 'next_tab': (']',),
        'scroll_up': ('up',), 'scroll_down': ('down',), 'page_up': ('pageup',),
        'page_down': ('pagedown',), 'close': ('escape',)},
    'organization': {'sort': ('o',), 'direction': ('m',), 'rarity': ('p',),
        'slot': ('h',), 'search': ('/',), 'clear': ('x',)},
    'stash': {'previous': ('up',), 'next': ('down',), 'switch': ('tab',),
        'transfer': ('return',)},
    'menu': {'previous': ('up',), 'next': ('down',), 'confirm': ('return',), 'back': ('escape',)},
    'inventory': {'previous': ('up',), 'next': ('down',), 'equip': ('return',),
        'unequip': ('u',), 'drop': ('d',), 'ring_1': ('f1',), 'ring_2': ('f2',),
        'compare_ring_1': ('j',), 'compare_ring_2': ('k',),
        'stats': ('v',), 'compare': ('c',), 'focus_next': ('tab',),
        'equipment_left': ('left',), 'equipment_right': ('right',),
        'previous_tab': ('[',), 'next_tab': (']',)},
    'build': {'previous': ('up',), 'next': ('down',), 'previous_slot': ('left',),
        'next_slot': ('right',), **{f'select_slot_{i}': (str(i),) for i in range(1, 5)},
        'preset_capture': ('f3',), 'preset_mode': ('f4',), 'preset_save': ('n',), 'preset_rename': ('f2',), 'preset_overwrite': ('o',), 'preset_delete': ('delete',),
        'attributes': (']',), 'previous_tab': ('[',), 'focus_next': ('tab',), 'learn_upgrade': ('return',), 'equip': ('e',), 'unequip': ('u',), 'respec': ('r',),
        'detail_up': ('pageup',), 'detail_down': ('pagedown',)},
    'merchant': {'buy': ('left',), 'sell': ('right',), 'equipment': ('e',), 'consumables': ('c',),
        'previous': ('up',), 'next': ('down',), 'confirm': ('return',)},
    'forge': {'salvage': ('s',), 'reroll': ('r',), 'powers': ('p',), 'next_service': (']',),
        'previous_service': ('[',), 'focus_next': ('tab',),
        'previous': ('up',), 'next': ('down',), 'previous_choice': ('left',),
        'next_choice': ('right',), 'affix': ('a',), 'confirm': ('return',)},
    'blacksmith': {'forge': ('v',), 'enhance': ('h',)},
    'enhance': {'previous': ('up',), 'next': ('down',), 'confirm': ('return',)},
    'settings': {'previous': ('up',), 'next': ('down',), 'decrease': ('left',),
        'increase': ('right', 'return')},
    'reference': {'previous_category': ('[', 'left'), 'next_category': (']', 'right'),
        'focus_next': ('tab',),
        'scroll_up': ('up',), 'scroll_down': ('down',), 'page_up': ('pageup',), 'page_down': ('pagedown',)},
    'editor': {'select_all': ('a',), 'copy': ('c',), 'cut': ('x',), 'paste': ('v',),
        'undo': ('z',), 'redo': ('y',), 'save': ('s',), 'left': ('left',), 'right': ('right',),
        'up': ('up',), 'down': ('down',), 'page_up': ('pageup',), 'page_down': ('pagedown',),
        'home': ('home',), 'end': ('end',), 'newline': ('return',), 'indent': ('tab',),
        'backspace': ('backspace',), 'delete': ('delete',)},
}


@dataclass(frozen=True)
class Action:
    id: str
    name: str
    context: str
    default: tuple[str, ...]
    remappable: bool
    devices: tuple[str, ...]
    category: str


_COMBAT = {'basic_attack', 'evade', 'use_health_potion', 'focus_minions',
           'regroup_minions', 'interact', 'pickup', 'target_next', 'target_previous', 'clear_target',
           'aim_nearer', 'aim_farther', *(f'skill_slot_{i}' for i in range(1, 5))}
_PROGRAMMING = {'programming_window', 'run_script', 'pause_script', 'pause_simulation',
                'step_simulation', 'stop_script', 'api_reference', 'template', 'events', 'console'}
_FIXED = _PROGRAMMING | {'back', 'settings', 'move_up', 'move_down', 'move_left', 'move_right'}
ACTION_REGISTRY = MappingProxyType({
    action: Action(action, 'Skills' if action == 'build_panel' else
        'Return to Town / Restart' if action == 'restart' else action.replace('_', ' ').title(),
        'programming' if action in _PROGRAMMING else 'menu' if action in ('back', 'settings') else 'gameplay',
        keys, action not in _FIXED,
        ('keyboard', 'mouse') if action in _COMBAT else ('keyboard',),
        'Summoner' if action in ('focus_minions', 'regroup_minions') else
        'Movement' if action.startswith('move_') else 'Combat / World' if action in _COMBAT else
        'Programming' if action in _PROGRAMMING else 'Panels / World')
    for action, keys in DEFAULT_BINDINGS.items()
})


def binding_code(name):
    # Only SDL buttons already represented by MOUSEBUTTONDOWN. Wheel is scrolling.
    if name in ('mouse 1', 'mouse 2', 'mouse 3'):
        return -int(name[-1])
    if not isinstance(name, str) or len(name) > 40:
        raise ValueError('invalid key')
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', message=r'pygame.init\(\) has not been called.*')
        code = pygame.key.key_code(name)
    if code == pygame.K_UNKNOWN or code in (pygame.K_LSHIFT, pygame.K_RSHIFT,
            pygame.K_LCTRL, pygame.K_RCTRL, pygame.K_LGUI, pygame.K_RGUI,
            pygame.K_LALT, pygame.K_RALT):
        raise ValueError('unsupported key')
    return code


def normalize_bindings(stored, *, notices=None):
    """Repair only invalid/conflicting overrides; preserve independent custom keys.

    Defaults reserve their keys unless that action has a valid override. Registry
    order breaks conflicting custom-key ties deterministically; restoring a default
    may invalidate another override, so collisions are resolved to a fixed point.
    """
    messages = []
    def repaired(action, reason):
        name = ACTION_REGISTRY[action].name if action in ACTION_REGISTRY else str(action)
        messages.append(f'{name}: {reason}; restored default.')
    if stored in (None, (), [], {}):
        return ()
    try:
        pairs = list(stored.items()) if isinstance(stored, dict) else list(stored)
    except TypeError:
        pairs = []
        messages.append('Controls could not be read; restored defaults.')
    if len(pairs) > 128:
        messages.append('Extra control entries were ignored.')
    overrides = {}
    for pair in pairs[:128]:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            messages.append('An unreadable control entry was ignored.')
            continue
        action, names = pair
        if not isinstance(action, str) or action not in ACTION_REGISTRY:
            continue
        if not ACTION_REGISTRY[action].remappable:
            if not isinstance(names, (list, tuple)) or tuple(names) != DEFAULT_BINDINGS[action]:
                repaired(action, 'fixed arrow movement' if action.startswith('move_') else 'fixed control')
            continue
        try:
            Keymap.validate_override(action, names)
            codes = tuple(binding_code(name) for name in names)
            if len(set(codes)) != len(codes):
                raise ValueError('duplicate key')
            overrides[action] = tuple(names)
        except (ValueError, TypeError):
            repaired(action, 'unsupported or reserved key')
    while True:
        bindings = {**DEFAULT_BINDINGS, **overrides}
        owners = {}
        rejected = set()
        for action, names in bindings.items():
            for name in names:
                code = binding_code(name)
                if code in owners:
                    other = owners[code]
                    # A default is reserved; otherwise the earlier registry row wins.
                    loser = other if action not in overrides else action
                    rejected.add(loser)
                else:
                    owners[code] = action
        if not rejected:
            break
        for action in sorted(rejected, key=lambda a: tuple(ACTION_REGISTRY).index(a)):
            if action in overrides:
                del overrides[action]
                repaired(action, 'key conflicts with another control')
    if messages:
        if notices is not None:
            notices.extend(dict.fromkeys(messages))
        warnings.warn('Controls repaired: ' + ' '.join(dict.fromkeys(messages)), RuntimeWarning)
    return tuple((action, overrides[action]) for action in ACTION_REGISTRY
                 if action in overrides and overrides[action] != DEFAULT_BINDINGS[action])


def shortcut_key(event):
    """Resolve fixed Ctrl/Cmd shortcuts without changing text or game bindings.

    Logical ASCII wins (including AZERTY/Dvorak). Some native input methods
    expose their non-Latin base symbol even when Cocoa's command character is
    Latin. Use the native character when available, then the letter scancode
    for that non-ASCII case only. AltGr and ordinary text are never translated.
    """
    mods = getattr(event, 'mod', 0)
    if event.type != pygame.KEYDOWN or not mods & (pygame.KMOD_CTRL | pygame.KMOD_GUI) or mods & pygame.KMOD_ALT:
        return None
    key = event.key
    if 128 <= key <= 0x10ffff:
        character = getattr(event, 'unicode', '')
        if len(character) == 1 and character.isascii() and character.isalpha():
            return ord(character.lower())
        scancode = getattr(event, 'scancode', -1)
        if pygame.KSCAN_A <= scancode <= pygame.KSCAN_Z:
            return pygame.K_a + scancode - pygame.KSCAN_A
    return key


class Keymap:
    def __init__(self, overrides=None):
        bindings = dict(DEFAULT_BINDINGS)
        if overrides:
            for action, keys in overrides.items():
                self.validate_override(action, keys)
                bindings[action] = tuple(keys)
        self.bindings = MappingProxyType(bindings)
        self._codes = self._compile(bindings)
        self._lookup = {code: action for action, codes in self._codes.items() for code in codes}
        self._contexts = {name: self._compile(values) for name, values in CONTEXT_BINDINGS.items()}
        self._contexts['programming'] = {a: self._codes[a] for a in (*_PROGRAMMING, 'back')}
        self._context_lookup = {name: {code: action for action, codes in values.items() for code in codes}
                                for name, values in self._contexts.items()}

    @staticmethod
    def validate_override(action, keys):
        if action not in DEFAULT_BINDINGS or not isinstance(keys, (tuple, list)) or not 1 <= len(keys) <= 2:
            raise ValueError('unknown action or empty binding')
        if not ACTION_REGISTRY[action].remappable:
            raise ValueError('fixed arrow / recovery / Programming control')
        codes = tuple(binding_code(key) for key in keys)
        if any(code < 0 for code in codes) and 'mouse' not in ACTION_REGISTRY[action].devices:
            raise ValueError('mouse unsupported for this action')
        if -1 in codes:
            raise ValueError('Mouse 1 is reserved for pointer / UI selection')
        reserved = (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_UP, pygame.K_DOWN,
                    pygame.K_LEFT, pygame.K_RIGHT)
        if any(code in reserved for code in codes):
            raise ValueError('arrows, Enter and Esc are fixed navigation controls')

    @staticmethod
    def _compile(bindings):
        codes, used = {}, {}
        for action, names in bindings.items():
            try:
                with warnings.catch_warnings():
                    warnings.filterwarnings('ignore', message=r'pygame.init\(\) has not been called.*')
                    values = tuple(binding_code(name) for name in names)
            except (ValueError, TypeError) as error:
                raise ValueError('invalid key') from error
            if len(set(values)) != len(values):
                raise ValueError('duplicate input for '+action)
            for value in values:
                if value in used:
                    raise ValueError('conflicts with '+used[value].replace('_', ' '))
                used[value] = action
            codes[action] = values
        return codes

    def keys(self, action, context=None):
        return (self._contexts[context] if context else self._codes)[action]

    def key(self, action, context=None):
        return self.keys(action, context)[0]

    def label(self, action, context=None):
        return ' / '.join(('Mouse '+str(-code)) if code < 0 else pygame.key.name(code).upper().replace('ESCAPE', 'Esc').replace('RETURN', 'Enter') for code in self.keys(action, context))

    def action(self, event, context=None):
        if context in ('text_entry', 'modal'):
            return None
        if context == 'gameplay':
            context = None
        if event.type == pygame.MOUSEBUTTONDOWN:
            if not context:
                return self._lookup.get(-event.button, 'pointer_primary' if event.button == 1 else None)
            return POINTER_ACTIONS.get(context, 'pointer_primary') if event.button == 1 else None
        if event.type == pygame.MOUSEWHEEL:
            return 'scroll'
        if event.type == pygame.TEXTINPUT:
            return 'insert_text'
        if event.type != pygame.KEYDOWN:
            return None
        # Save/clipboard/native shortcuts must never become gameplay intentions.
        if not context and getattr(event, 'mod', 0) & (pygame.KMOD_CTRL | pygame.KMOD_GUI | pygame.KMOD_ALT):
            return None
        action = (self._context_lookup[context] if context else self._lookup).get(event.key)
        if getattr(event, 'mod', 0) & pygame.KMOD_SHIFT:
            if action == 'target_next':
                return 'target_previous'
            if action in ('focus_next', 'switch'):
                return 'focus_previous'
        return action

    def hint(self, template, context=None):
        labels = {action: self.label(action) for action in self.bindings}
        if context:
            labels.update({action: self.label(action, context) for action in CONTEXT_BINDINGS[context]})
        return template.format_map(labels)

    def save_shortcut(self, event):
        return shortcut_key(event) in self.keys('save', 'editor')

    def matches(self, event, action, context=None):
        return self.action(event, context) == action


    def configure(self, stored=()):
        updated = Keymap(dict(normalize_bindings(stored)))
        self.__dict__.update(updated.__dict__)

    def rebind(self, action, keys):
        overrides = {a: k for a, k in self.bindings.items() if k != DEFAULT_BINDINGS[a]}
        overrides[action] = tuple(keys)
        updated = Keymap(overrides)
        return tuple((a, k) for a, k in updated.bindings.items() if k != DEFAULT_BINDINGS[a])

KEYMAP = Keymap()


class GameKeys:
    """Game-window-owned presses; SDL repeat never retriggers an action.

    Editor and navigation keep SDL repeat. Movement is event-owned so returning
    from another window cannot resurrect an old held key.
    """
    def __init__(self, keymap=KEYMAP):
        self.keymap = keymap
        self.pressed = set()
        self.held = set()
        self.blocked = set()
        self.observed = set()

    @staticmethod
    def token(event):
        return -event.button if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP) else event.key

    def observe(self, event):
        """Remember held keys from both windows before applying focus routing."""
        if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            self.observed.add(self.token(event))
        elif event.type in (pygame.KEYUP, pygame.MOUSEBUTTONUP):
            self.observed.discard(self.token(event))

    def clear(self):
        self.blocked.update(self.pressed | self.observed)
        self.pressed.clear()
        self.held.clear()

    def release(self, event):
        if event.type in (pygame.KEYUP, pygame.MOUSEBUTTONUP):
            token = self.token(event)
            self.observed.discard(token)
            self.blocked.discard(token)
            self.pressed.discard(token)
            self.held.discard(token)

    def press(self, event, *, movement_enabled=True):
        if event.type not in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            return True
        token = self.token(event)
        if token in self.blocked:
            return False
        action = self.keymap.action(event)
        repeat = bool(getattr(event, 'repeat', False)) or token in self.pressed
        self.pressed.add(token)
        if repeat:
            # Modal navigation may repeat; all game actions remain edges.
            from scriptfall.ui.navigation import NAVIGATION_KEYS
            return token in NAVIGATION_KEYS and not movement_enabled
        if movement_enabled and action and action.startswith('move_'):
            self.held.add(token)
        return True

    def movement(self):
        from scriptfall.ui.input import movement
        def held(action):
            return bool(self.held.intersection(self.keymap.keys(action)))
        return movement(held('move_left'), held('move_right'), held('move_up'), held('move_down'))


def controls_lines(keymap=KEYMAP):
    k = keymap.label
    previous = ' / '.join(['Shift+'+pygame.key.name(code).upper()
                           for code in keymap.keys('target_next') if code >= 0] + [k('target_previous')])
    return (
        'MOVEMENT', 'Arrow keys only; release and press again after changing focus.',
        'Click selects targets or uses nearby objects; it never walks.',
        'COMBAT', f'{k("basic_attack")} attack | {"/".join(k(f"skill_slot_{i}") for i in range(1, 5))} gem shortcuts',
        f'{k("target_next")} next target | {previous} previous',
        f'{k("use_health_potion")} Potion | {k("evade")} Evade along movement / facing',
        f'{k("clear_target")} clear target | {k("aim_nearer")}/{k("aim_farther")} facing aim distance',
        'Shift+skill explicitly uses the world pointer',
        'TOWN', f'{k("interact")} nearby interact / dummy reset | {k("pickup")} collect nearby loot',
        keymap.hint('{previous_tier} {next_tier} tier | {theme} theme | {trials} Trials'),
        keymap.hint('{restart} return to town from dungeon (no clear) / restart after death'),
        f'{k("focus_minions")} minions focus target | {k("regroup_minions")} regroup',
        'UI', f'{k("inventory")} Inventory | {k("build_panel")} Skill gems | {k("settings")} Settings | Esc Back/Pause',
        f'{k("world_info")} World details / Map (pauses world and Python)',
        'Tab/Shift+Tab focus | [ / ] page | Arrows select | Enter act',
        keymap.hint('{loot_labels} show/hide loot labels (separate from Auto-Loot)'),
        'PROGRAMMING', f'{k("programming_window")} open/focus | Cmd/Ctrl+S save | {k("run_script")} run/reload',
        keymap.hint('{pause_script} Python pause | {stop_script} stop | {api_reference} API | {events} events'),
        keymap.hint('{pause_simulation} game pause | {step_simulation} step | {template} template | {console} console'),
    )
