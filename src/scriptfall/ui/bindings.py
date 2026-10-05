"""Named keyboard intentions. Contexts explicitly own their local shortcuts.

Defaults are fixed in v0.3; Keymap accepts validated overrides for reuse/tests.
No character data or domain commands depend on SDL keys.
"""
from types import MappingProxyType
import pygame
import warnings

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
        'preset_save': ('n',), 'preset_rename': ('f2',), 'preset_overwrite': ('o',), 'preset_delete': ('delete',),
        'attributes': ('tab',), 'learn_upgrade': ('return',), 'equip': ('e',), 'unequip': ('u',), 'respec': ('r',)},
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


class Keymap:
    def __init__(self, overrides=None):
        bindings = dict(DEFAULT_BINDINGS)
        if overrides:
            for action, keys in overrides.items():
                if action not in bindings or not isinstance(keys, (tuple, list)) or not keys:
                    raise ValueError('unknown action or empty binding')
                bindings[action] = tuple(keys)
        self.bindings = MappingProxyType(bindings)
        self._codes = self._compile(bindings)
        self._contexts = {name: self._compile(values) for name, values in CONTEXT_BINDINGS.items()}

    @staticmethod
    def _compile(bindings):
        codes, used = {}, set()
        for action, names in bindings.items():
            try:
                with warnings.catch_warnings():
                    warnings.filterwarnings('ignore', message=r'pygame.init\(\) has not been called.*')
                    values = tuple(pygame.key.key_code(name) for name in names)
            except (ValueError, TypeError) as error:
                raise ValueError('invalid key') from error
            if any(value == pygame.K_UNKNOWN or value in used for value in values) or len(set(values)) != len(values):
                raise ValueError('conflicting or invalid binding')
            used.update(values)
            codes[action] = values
        return codes

    def keys(self, action, context=None):
        return (self._contexts[context] if context else self._codes)[action]

    def key(self, action, context=None):
        return self.keys(action, context)[0]

    def label(self, action, context=None):
        return pygame.key.name(self.key(action, context)).upper().replace('ESCAPE', 'Esc').replace('RETURN', 'Enter')

    def action(self, event, context=None):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return POINTER_ACTIONS.get(context or 'game', 'pointer_primary')
        if event.type == pygame.MOUSEWHEEL:
            return 'scroll'
        if event.type == pygame.TEXTINPUT:
            return 'insert_text'
        if event.type != pygame.KEYDOWN:
            return None
        # Save/clipboard/native shortcuts must never become gameplay intentions.
        if not context and getattr(event, 'mod', 0) & (pygame.KMOD_CTRL | pygame.KMOD_GUI | pygame.KMOD_ALT):
            return None
        return next((action for action, keys in (self._contexts[context] if context else self._codes).items()
                     if event.key in keys), None)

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

    def observe(self, event):
        """Remember held keys from both windows before applying focus routing."""
        if event.type == pygame.KEYDOWN:
            self.observed.add(event.key)
        elif event.type == pygame.KEYUP:
            self.observed.discard(event.key)

    def clear(self):
        self.blocked.update(self.pressed | self.observed)
        self.pressed.clear()
        self.held.clear()

    def release(self, event):
        if event.type == pygame.KEYUP:
            self.observed.discard(event.key)
            self.blocked.discard(event.key)
            self.pressed.discard(event.key)
            self.held.discard(event.key)

    def press(self, event, *, movement_enabled=True):
        if event.type != pygame.KEYDOWN:
            return True
        if event.key in self.blocked:
            return False
        action = self.keymap.action(event)
        repeat = bool(getattr(event, 'repeat', False)) or event.key in self.pressed
        self.pressed.add(event.key)
        if repeat:
            # Modal arrows may repeat; all other game actions are edges.
            return event.key in (*self.keymap.keys('previous', 'menu'), *self.keymap.keys('next', 'menu'),
                                 *self.keymap.keys('previous_slot', 'build'), *self.keymap.keys('next_slot', 'build')) and not movement_enabled
        if movement_enabled and action and action.startswith('move_'):
            self.held.add(event.key)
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
