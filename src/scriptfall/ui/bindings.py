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
    'move_up': ('w', 'up'), 'move_left': ('a', 'left'),
    'move_down': ('s', 'down'), 'move_right': ('d', 'right'),
    'basic_attack': ('space',), 'evade': ('c',),
    **{f'skill_slot_{i}': (str(i),) for i in range(1, 5)},
    'focus_minions': ('g',), 'regroup_minions': ('h',),
    'use_health_potion': ('q',), 'interact': ('e',), 'pickup': ('f',),
    'inventory': ('i',), 'build_panel': ('b',), 'programming_window': ('f4',),
    'settings': ('f3',), 'back': ('escape',), 'loot_labels': ('tab',),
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
    'organization': {'sort': ('o',), 'direction': ('m',), 'rarity': ('p',),
        'slot': ('h',), 'search': ('/',), 'clear': ('x',)},
    'stash': {'previous': ('up',), 'next': ('down',), 'switch': ('tab',),
        'transfer': ('return',)},
    'menu': {'previous': ('up',), 'next': ('down',), 'confirm': ('return',), 'back': ('escape',)},
    'inventory': {'previous': ('up',), 'next': ('down',), 'equip': ('return',),
        'unequip': ('u',), 'drop': ('d',), 'ring_1': ('f1',), 'ring_2': ('f2',),
        'compare_ring_1': ('j',), 'compare_ring_2': ('k',),
        'stats': ('v',), 'compare': ('c',)},
    'build': {'previous': ('up',), 'next': ('down',), 'previous_slot': ('left',),
        'next_slot': ('right',), **{f'select_slot_{i}': (str(i),) for i in range(1, 5)},
        'preset_capture': ('f3',), 'preset_mode': ('f4',), 'preset_save': ('n',), 'preset_rename': ('f2',), 'preset_overwrite': ('o',), 'preset_delete': ('delete',),
        'attributes': ('tab',), 'learn_upgrade': ('return',), 'equip': ('e',), 'unequip': ('u',), 'respec': ('r',),
        'detail_up': ('pageup',), 'detail_down': ('pagedown',)},
    'merchant': {'buy': ('left',), 'sell': ('right',), 'equipment': ('e',), 'consumables': ('c',),
        'previous': ('up',), 'next': ('down',), 'confirm': ('return',)},
    'forge': {'salvage': ('s',), 'reroll': ('r',), 'powers': ('p',), 'next_service': ('tab',),
        'previous': ('up',), 'next': ('down',), 'previous_choice': ('left',),
        'next_choice': ('right',), 'affix': ('a',), 'confirm': ('return',)},
    'blacksmith': {'forge': ('v',), 'enhance': ('h',)},
    'enhance': {'previous': ('up',), 'next': ('down',), 'confirm': ('return',)},
    'settings': {'previous': ('up',), 'next': ('down',), 'decrease': ('left',),
        'increase': ('right', 'return')},
    'reference': {'previous_category': ('left',), 'next_category': ('tab', 'right'),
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
           'regroup_minions', 'interact', 'pickup', *(f'skill_slot_{i}' for i in range(1, 5))}
_PROGRAMMING = {'programming_window', 'run_script', 'pause_script', 'pause_simulation',
                'step_simulation', 'stop_script', 'api_reference', 'template', 'events', 'console'}
_FIXED = _PROGRAMMING | {'back', 'settings'}
ACTION_REGISTRY = MappingProxyType({
    action: Action(action, action.replace('_', ' ').title(),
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


def normalize_bindings(stored):
    """Stable-ID, bounded repair: invalid/conflicting entries fall back as a group.

    Unknown/removed IDs are ignored. No physical state or settings API enters scripts.
    Defaults for missing/new actions reserve their keys before customization is applied.
    """
    if stored in (None, ()):
        return ()
    try:
        pairs = list(stored.items()) if isinstance(stored, dict) else list(stored)
        if len(pairs) > 128:
            raise ValueError('too many bindings')
        overrides = {}
        for action, keys in pairs:
            if action not in ACTION_REGISTRY or not ACTION_REGISTRY[action].remappable:
                continue
            if not isinstance(keys, (list, tuple)) or not 1 <= len(keys) <= 2:
                raise ValueError('invalid binding')
            overrides[action] = tuple(keys)
        Keymap(overrides)
        return tuple((a, overrides[a]) for a in ACTION_REGISTRY if a in overrides
                     and overrides[a] != DEFAULT_BINDINGS[a])
    except (ValueError, TypeError, KeyError):
        warnings.warn('Invalid or conflicting controls; using registry defaults', RuntimeWarning)
        return ()


class Keymap:
    def __init__(self, overrides=None):
        bindings = dict(DEFAULT_BINDINGS)
        if overrides:
            for action, keys in overrides.items():
                if action not in bindings or not isinstance(keys, (tuple, list)) or not keys:
                    raise ValueError('unknown action or empty binding')
                if not ACTION_REGISTRY[action].remappable:
                    raise ValueError('fixed recovery/programming binding')
                if any(isinstance(k, str) and k.startswith('mouse ') for k in keys) and 'mouse' not in ACTION_REGISTRY[action].devices:
                    raise ValueError('mouse unsupported for this action')
                bindings[action] = tuple(keys)
        if any('mouse 1' in keys for keys in bindings.values()):
            raise ValueError('Mouse 1 is reserved for contextual pointer / UI selection')
        if any(pygame.K_RETURN in tuple(binding_code(k) for k in keys) or
               pygame.K_ESCAPE in tuple(binding_code(k) for k in keys)
               for action, keys in bindings.items() if ACTION_REGISTRY[action].remappable):
            raise ValueError('Enter and Esc are fixed recovery controls')
        self.bindings = MappingProxyType(bindings)
        self._codes = self._compile(bindings)
        self._lookup = {code: action for action, codes in self._codes.items() for code in codes}
        self._contexts = {name: self._compile(values) for name, values in CONTEXT_BINDINGS.items()}
        self._contexts['programming'] = {a: self._codes[a] for a in (*_PROGRAMMING, 'back')}
        self._context_lookup = {name: {code: action for action, codes in values.items() for code in codes}
                                for name, values in self._contexts.items()}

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
        return (self._context_lookup[context] if context else self._lookup).get(event.key)

    def hint(self, template, context=None):
        labels = {action: self.label(action) for action in self.bindings}
        if context:
            labels.update({action: self.label(action, context) for action in CONTEXT_BINDINGS[context]})
        return template.format_map(labels)

    def save_shortcut(self, event):
        return (event.type == pygame.KEYDOWN and event.key in self.keys('save', 'editor')
                and bool(getattr(event, 'mod', 0) & (pygame.KMOD_CTRL | pygame.KMOD_GUI))
                and not getattr(event, 'mod', 0) & pygame.KMOD_ALT)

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
            # Modal arrows may repeat; all other game actions are edges.
            return token in (*self.keymap.keys('previous', 'menu'), *self.keymap.keys('next', 'menu'),
                                 *self.keymap.keys('previous_slot', 'build'), *self.keymap.keys('next_slot', 'build')) and not movement_enabled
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
    return (
        'MOVEMENT', f'{"/".join(k(a) for a in ("move_up", "move_left", "move_down", "move_right"))} or arrows | click move / attack / interact',
        'COMBAT', f'{k("basic_attack")} attack | {"/".join(k(f"skill_slot_{i}") for i in range(1, 5))} slots (passives do not cast)',
        f'{k("use_health_potion")} Potion | {k("evade")} Evade toward pointer | Shift+skill aim',
        'TOWN', f'{k("interact")} interact / dummy reset | {k("pickup")} collect loot',
        keymap.hint('{previous_tier} {next_tier} tier | {theme} theme | {trials} Trials'),
        'UI', f'{k("inventory")} Inventory | {k("build_panel")} Build | {k("settings")} Settings | {k("back")} Back/Pause',
        keymap.hint('Arrows select | Enter confirm | {loot_labels} loot labels'),
        'PROGRAMMING', f'{k("programming_window")} open/focus | Cmd/Ctrl+S save | {k("run_script")} run/reload',
        keymap.hint('{pause_script} Python pause | {stop_script} stop | {api_reference} API | {events} events'),
        keymap.hint('{pause_simulation} game pause | {step_simulation} step | {template} template | {console} console'),
    )
