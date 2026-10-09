"""Release title, character creation, controls and recovery screens."""
from textwrap import wrap
from time import monotonic
import pygame
from scriptfall.version import __version__
from scriptfall.game.classes import CLASSES
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.ui.settings import SettingsPanel
from scriptfall.ui.display import DisplayTransform, game_window_size
from scriptfall.diagnostics import diagnostics

from scriptfall.ui.bindings import KEYMAP, GameKeys, controls_lines

def learn_lines():
    """Resolve current controls when opening help, after preferences are loaded."""
    return (
        'Play manually, or control your character with Python.',
        'You can edit your strategy while the game is running.',
        '', KEYMAP.hint('Open Programming ({programming_window}). Your starter contains:'),
        'def update():', '    enemy = world.nearest_enemy()',
        '    if enemy:', '        player.attack(enemy)',
        '', f'Run ({KEYMAP.label("run_script")}), enter portal ({KEYMAP.label("interact")}).',
        'Your character pursues and attacks visible enemies.',
        'The editor shows Running. Try changing your strategy!',
        'Tutorial is optional. Manual play is always available.',
    )


CLASS_INFO = {'knight': 'Melee / committed frontal guard / Resolve / Strength',
              'warrior': 'Melee / durable / Strength',
              'ranger': 'Ranged / mobile / Dexterity',
              'mage': 'Spells / elemental / Intelligence',
              **{id: c.description for id, c in CLASSES.items() if c.description}}


class Menu:
    """A bounded option viewport and an independently scrollable information area."""
    def __init__(self, title, options, lines=()):
        self.title, self.options, self.lines = title, tuple(options), tuple(lines)
        self.selected = 0
        self.scroll = 0
        self.text_scroll = 0
        self.pointer = None
        self._wrapped_lines = self.lines
        self._row_height = 20
        self._line_height = 13
        self._size = (480, 270)

    @property
    def padding(self):
        return min(40, max(12, self._size[0] // 12))

    @property
    def text_capacity(self):
        count = max(1, (self.option_y - 43) // self._line_height)
        return max(1, count-1) if len(self._wrapped_lines) > count else count

    def _scroll_text(self, delta):
        capacity = self.text_capacity
        self.text_scroll = max(0, min(max(0, len(self._wrapped_lines)-capacity), self.text_scroll+delta))

    def handle(self, event, transform=None):
        if transform:
            self._size = transform.logical
        if event.type == pygame.MOUSEMOTION:
            self.pointer = transform.point(event.pos) if transform else event.pos
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_TAB):
                delta = -1 if event.key == pygame.K_UP or event.key == pygame.K_TAB and getattr(event, 'mod', 0) & pygame.KMOD_SHIFT else 1
                self.selected = (self.selected + delta) % max(1, len(self.options))
            elif event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
                delta = -10 if event.key == pygame.K_PAGEUP else 10
                if self.lines:
                    self._scroll_text(delta)
                else:
                    self.selected = max(0, min(len(self.options)-1, self.selected+delta))
            elif event.key in (pygame.K_HOME, pygame.K_END):
                if self.lines:
                    self._scroll_text(-100000 if event.key == pygame.K_HOME else 100000)
                else:
                    self.selected = 0 if event.key == pygame.K_HOME else max(0, len(self.options)-1)
            elif event.key == KEYMAP.key('confirm', 'menu') and self.options:
                return self.options[self.selected]
            elif event.key == KEYMAP.key('back'):
                return 'Back'
        elif event.type == pygame.MOUSEWHEEL:
            if self.lines and (self.pointer is None or self.pointer[1] < self.option_y):
                self._scroll_text(-event.y*3)
            else:
                self.selected = max(0, min(len(self.options)-1, self.selected-event.y))
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            point = transform.point(event.pos) if transform else event.pos
            if point:
                x, y = point
                row = int((y - self.option_y) // self._row_height)
                index = self.scroll + row
                if (self.padding <= x < self._size[0]-self.padding and 0 <= row < self.visible_rows(self._size[1])
                        and 0 <= index < len(self.options)):
                    self.selected = index
                    return self.options[index]
        return None

    @property
    def option_y(self):
        return min(max(60, self._size[1]-62), 48 + max(len(self.lines), len(self._wrapped_lines)) * self._line_height)

    def visible_rows(self, height):
        return max(1, (height - self.option_y - 10) // self._row_height)

    @staticmethod
    def _wrap(line, font, width=395):
        if not line:
            return ['']
        result = []; part = ''
        # Character wrapping also handles unspaced paths, errors and CJK names.
        for character in line:
            if part and font.size(part+character)[0] > width:
                before, separator, after = part.rpartition(' ')
                if separator and before.strip():
                    result.append(before); part = after
                else:
                    result.append(part); part = ''
            part += character
        result.append(part)
        return result

    def draw(self, surface, font):
        self._size = surface.get_size()
        self._line_height = max(13, font.get_linesize()+1)
        width = self._size[0]-self.padding*2
        surface.fill((15, 18, 27))
        surface.blit(font.render(self.title, False, (240, 213, 153)), (self.padding, 18))
        self._wrapped_lines = tuple(part for line in self.lines for part in self._wrap(line, font, width-5))
        self._scroll_text(0)
        capacity = self.text_capacity
        for index, line in enumerate(self._wrapped_lines[self.text_scroll:self.text_scroll+capacity]):
            surface.blit(font.render(line, False, (196, 207, 223)), (self.padding, 43+index*self._line_height))
        if len(self._wrapped_lines) > capacity:
            label = f'PgUp/PgDn / wheel  {self.text_scroll+1}-{min(len(self._wrapped_lines), self.text_scroll+capacity)}/{len(self._wrapped_lines)}'
            surface.blit(font.render(label, False, (240, 213, 153)), (self.padding, self.option_y-self._line_height))
        option_lines = tuple(self._wrap(option, font, width-20) for option in self.options)
        self._row_height = max(20, max((len(lines)*self._line_height+4 for lines in option_lines), default=20))
        visible = self.visible_rows(surface.get_height())
        self.scroll = max(0, min(self.scroll, self.selected))
        if self.selected >= self.scroll + visible:
            self.scroll = self.selected-visible+1
        for index in range(self.scroll, min(len(self.options), self.scroll+visible)):
            rect = pygame.Rect(self.padding, self.option_y+(index-self.scroll)*self._row_height, width, self._row_height)
            if index == self.selected:
                pygame.draw.rect(surface, (45, 43, 44), rect)
            color = (244, 219, 140) if index == self.selected else (182, 194, 213)
            for offset, line in enumerate(option_lines[index]):
                surface.blit(font.render(('> ' if index == self.selected and offset == 0 else '  ')+line, False, color),
                             (rect.x, rect.y+offset*self._line_height))


def _character_menu(characters, *, deleting=False, lines=()):
    options = tuple(f'{name} / {CLASSES[class_id].name} / Level {level}'
                    for _, name, class_id, level in characters)
    if characters and not deleting:
        options += ('Delete Character',)
    return Menu('Delete Character' if deleting else 'Character Select', options + ('Back',),
                ('Choose a character to delete.',) if deleting else lines)


def _delete_confirmation(character, *, failed=False):
    _, name, class_id, level = character
    return Menu('Delete Character?', ('Cancel', 'Delete Character'),
                (('Deletion failed. Please try again.',) if failed else ()) + (
                    f'{name} / {CLASSES[class_id].name} / Level {level}',
                    'Permanently deletes progress and items.',
                    'This cannot be undone.',
                    'Your script files will be kept.'))


def recovery(paths, message='Scriptfall could not load your save.', *, frames=None):
    pygame.display.init(); pygame.font.init()
    window = pygame.display.set_mode(game_window_size())
    from scriptfall.ui.fonts import ui_font
    canvas = pygame.Surface((480, 270)); font = ui_font(14)
    menu = Menu('Save recovery', ('Open Logs', 'Return to Title', 'Quit'),
                (message, 'Your save has not been deleted.', 'Full details are in local logs.'))
    recovery_menu = menu
    unavailable_title = Menu(f'SCRIPTFALL {__version__}',
        ('Learn to Play', 'Controls', 'Diagnostics', 'Retry Save', 'Quit'),
        ('Save unavailable. Your existing data is retained.',))
    clock = pygame.time.Clock(); count = 0; keys = GameKeys()
    while True:
        transform = DisplayTransform(canvas.get_size(), window.get_size())
        for event in pygame.event.get():
            if event.type == pygame.QUIT: return False
            keys.observe(event); keys.release(event)
            if event.type in (pygame.WINDOWFOCUSLOST, pygame.WINDOWMINIMIZED):
                keys.clear()
            if not keys.press(event, movement_enabled=False):
                continue
            action = menu.handle(event, transform)
            if action == 'Open Logs':
                import webbrowser
                webbrowser.open(paths.logs.as_uri())
            elif action == 'Return to Title': menu = unavailable_title
            elif action == 'Retry Save': return True
            elif action in ('Learn to Play', 'Controls', 'Diagnostics'):
                lines = learn_lines() if action == 'Learn to Play' else controls_lines() if action == 'Controls' else diagnostics(paths).splitlines()
                menu = Menu(action, ('Back',), lines)
            elif action == 'Back': menu = unavailable_title if menu is not recovery_menu else unavailable_title
            elif action == 'Quit': return False
        menu.draw(canvas, font); transform.draw(canvas, window); pygame.display.flip()
        clock.tick(60); count += 1
        if frames and count >= frames: return False


def title(paths, database_path, logger, *, frames=None):
    pygame.display.init(); pygame.font.init()
    window = pygame.display.set_mode(game_window_size(), pygame.RESIZABLE)
    pygame.display.set_caption(f'Scriptfall {__version__}')
    from scriptfall.ui.fonts import ui_font
    canvas = pygame.Surface((480, 270)); font = ui_font(14)
    database = Database(database_path, logger.info)
    try:
        repository = SaveRepository(database)
        repository.check_all()
        characters = repository.characters()
        logger.info('Title ready; %s saved characters', len(characters))
        state = repository.load()
        preferences = repository.preferences()
        KEYMAP.configure(preferences.control_bindings)
        window = pygame.display.set_mode(game_window_size(preferences.ui_scale),
            pygame.FULLSCREEN if preferences.fullscreen else pygame.RESIZABLE)
        home_actions = ('New Character', 'Learn to Play', 'Controls', 'Settings', 'Diagnostics', 'Credits', 'Quit')
        home = Menu(f'SCRIPTFALL {__version__}',
            (('Continue', 'Characters') if characters else ()) + home_actions)
        if preferences.control_notices:
            home.lines = ('Old controls repaired; arrows always move.', 'Open Controls to inspect retained custom bindings.')
        menu = home; page = 'home'; name = ''; class_id = 'warrior'
        delete_target = None; delete_index = 0
        delete_confirmation_ready = False
        delete_pointer_after = 0.0
        settings = SettingsPanel(); clock = pygame.time.Clock(); count = 0; keys = GameKeys()
        while True:
            transform = DisplayTransform(canvas.get_size(), window.get_size())
            for event in pygame.event.get():
                if event.type == pygame.QUIT: return None
                keys.observe(event); keys.release(event)
                if event.type in (pygame.WINDOWFOCUSLOST, pygame.WINDOWMINIMIZED):
                    keys.clear()
                if not (page == 'new' and event.type == pygame.KEYDOWN and event.key == pygame.K_BACKSPACE):
                    if not keys.press(event, movement_enabled=False):
                        continue
                # Discard queued input until the destructive confirmation has been shown.
                if page == 'confirm_delete' and not delete_confirmation_ready:
                    continue
                if settings.open:
                    _, updated = settings.handle(event, preferences, transform)
                    if updated != preferences:
                        resize = (updated.ui_scale, updated.fullscreen) != (preferences.ui_scale, preferences.fullscreen)
                        repository.save_preferences(updated)
                        preferences = updated
                        if resize:
                            window = pygame.display.set_mode(game_window_size(preferences.ui_scale),
                                pygame.FULLSCREEN if preferences.fullscreen else pygame.RESIZABLE)
                            transform = DisplayTransform(canvas.get_size(), window.get_size())
                    continue
                if page == 'new' and event.type == pygame.TEXTINPUT:
                    name = (name + ''.join(c for c in event.text if c.isprintable()))[:24]
                if page == 'new' and event.type == pygame.KEYDOWN and event.key == KEYMAP.key('backspace', 'editor'):
                    name = name[:-1]
                if page == 'new':
                    menu.lines = (f'Name: {name or "(required: type your name before Create)"}', f'Class: {CLASSES[class_id].name}', *wrap(CLASS_INFO[class_id], 58))
                action = menu.handle(event, transform)
                if action in ('Quit',): return None
                if action == 'Continue': return dict(new=False, character_id=state.character_id, name='Player')
                if page in ('characters', 'delete_character') and action:
                    if action == 'Back':
                        if page == 'delete_character':
                            page = 'characters'; menu = _character_menu(characters)
                            menu.selected = len(characters)
                        else:
                            page = 'home'; menu = home
                    elif page == 'characters':
                        if action == 'Delete Character':
                            page = 'delete_character'; menu = _character_menu(characters, deleting=True)
                        else:
                            return dict(new=False, character_id=characters[menu.selected][0], name='Player')
                    else:
                        delete_index = menu.selected
                        delete_target = characters[delete_index]
                        page = 'confirm_delete'; menu = _delete_confirmation(delete_target)
                        delete_confirmation_ready = False
                        delete_pointer_after = monotonic() + .5
                    continue
                if page == 'confirm_delete' and action:
                    if action in ('Back', 'Cancel'):
                        page = 'delete_character'; menu = _character_menu(characters, deleting=True)
                        menu.selected = delete_index
                        delete_target = None
                    elif action == 'Delete Character':
                        # The second click of a double-click must not confirm deletion.
                        if event.type == pygame.MOUSEBUTTONDOWN and monotonic() < delete_pointer_after:
                            menu.selected = 0
                            continue
                        try:
                            repository.delete_character(delete_target[0])
                        except PersistenceError as error:
                            logger.error('Cannot delete character %s: %s', delete_target[0], error)
                            menu = _delete_confirmation(delete_target, failed=True)
                            delete_confirmation_ready = False
                            delete_pointer_after = monotonic() + .5
                        else:
                            logger.info('Deleted character %s', delete_target[0])
                            characters = repository.characters()
                            state = repository.load()
                            home.options = (('Continue', 'Characters') if characters else ()) + home_actions
                            message = f'Deleted {delete_target[1]}.'
                            delete_target = None
                            if characters:
                                page = 'characters'; menu = _character_menu(characters, lines=(message,))
                            else:
                                home.selected = 0
                                home.lines = (message, 'Create a new character to play.', *home.lines)
                                page = 'home'; menu = home
                    continue
                if action == 'New Character':
                    page = 'new'; menu = Menu('New Character', ('Change Class', 'Create Character', 'Back'))
                    name = ''
                    pygame.key.start_text_input()
                elif page == 'new' and action == 'Change Class':
                    classes = tuple(CLASS_INFO); class_id = classes[(classes.index(class_id) + 1) % len(classes)]
                elif page == 'new' and action == 'Create Character' and name.strip():
                    return dict(new=True, character_id=None, name=name.strip(), class_id=class_id)
                elif action == 'Characters':
                    page = 'characters'; menu = _character_menu(characters)
                elif action in ('Learn to Play', 'Credits', 'Diagnostics'):
                    lines = learn_lines() if action == 'Learn to Play' else controls_lines() if action == 'Controls' else (
                        'Original Scriptfall placeholder art and synthesized audio.',
                        'pygame-ce, SDL, SQLAlchemy, platformdirs and PyInstaller.',
                        'See bundled CREDITS and THIRD_PARTY_LICENSES.') if action == 'Credits' else diagnostics(paths, renderer=pygame.display.get_driver(),database_path=database_path).splitlines()
                    menu = Menu(action, ('Skip Tutorial',) if action == 'Learn to Play' else ('Back',), lines); page = 'info'
                elif action == 'Settings': settings.open = True
                elif action == 'Controls':
                    settings.show_controls(preferences)
                elif action in ('Back', 'Skip Tutorial'):
                    menu = home; page = 'home'; pygame.key.stop_text_input()
            if page == 'new':
                menu.lines = (f'Name: {name or "(required: type your name before Create)"}', f'Class: {CLASSES[class_id].name}', *wrap(CLASS_INFO[class_id], 58))
            menu.draw(canvas, font)
            if page == 'confirm_delete':
                delete_confirmation_ready = True
            if settings.open: settings.draw(canvas, font, preferences)
            transform.draw(canvas, window); pygame.display.flip()
            clock.tick(60); count += 1
            if frames and count >= frames: return None
    finally:
        pygame.key.stop_text_input()
        database.close()
