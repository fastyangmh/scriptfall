"""Release title, character creation, controls and recovery screens."""
from textwrap import wrap
import pygame
from scriptfall.version import __version__
from scriptfall.game.classes import CLASSES
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.ui.settings import SettingsPanel
from scriptfall.ui.display import DisplayTransform
from scriptfall.diagnostics import diagnostics

CONTROLS = (
    'GAMEPLAY', 'WASD / arrows: move | click: move / attack',
    'Space: attack | 1-4: skills | E: collect loot',
    'F: interact / enter | I: inventory / equipment',
    'Enter: equip | U: unequip | D: drop',
    'Town: approach NPC, F interact | G smith | Y dummy',
    'Merchant: B/S buy/sell | E/C gear/potions',
    'Blacksmith: V Forge / H Enhance | Enter twice',
    'H: Health Potion | 30% HP, 30s cooldown, carry 5',
    'Town: [ ] tier | T theme | N Trials | F6 Skills',
    'PROGRAMMING', 'F4 Programming Window | Cmd/Ctrl+S save | F5 run',
    'F6 pause / resume script | F9 stop | F10 API reference',
    'F7 pause game | F8 one tick | ` console | F12 events',
    'Programming Esc/close hides; game keeps running',
    'UI', 'Esc: pause menu | F3 settings | Tab: loot labels',
    'Ctrl/Cmd+S outside editor: save character',
)
LEARN = (
    'Play manually, or control your character with Python.',
    'You can edit your strategy while the game is running.',
    '', 'Open Programming (F4). Your starter already contains:',
    'def update():', '    enemy = world.nearest_enemy()',
    '    if enemy:', '        player.attack(enemy)',
    '', 'Run (F5), then enter the portal (F).',
    'Your character pursues and attacks visible enemies.',
    'The editor shows Running. Try changing your strategy!',
    'Tutorial is optional. Manual play is always available.',
)
CLASS_INFO = {'warrior': 'Melee / durable / Strength',
              'ranger': 'Ranged / mobile / Dexterity',
              'mage': 'Spells / elemental / Intelligence',
              **{id: c.description for id, c in CLASSES.items() if c.description}}


class Menu:
    def __init__(self, title, options, lines=()):
        self.title, self.options, self.lines = title, tuple(options), tuple(lines)
        self.selected = 0
        self.scroll = 0

    def handle(self, event, transform=None):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_DOWN):
                self.selected = (self.selected + (-1 if event.key == pygame.K_UP else 1)) % max(1, len(self.options))
            elif event.key == pygame.K_RETURN and self.options:
                return self.options[self.selected]
            elif event.key == pygame.K_ESCAPE:
                return 'Back'
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and transform:
            point = transform.point(event.pos)
            if point:
                x, y = point
                index = self.scroll + int((y - self.option_y) // 20)
                if 40 <= x <= 440 and 0 <= index < len(self.options):
                    self.selected = index
                    return self.options[index]
        return None

    @property
    def option_y(self):
        return 48 + len(self.lines) * 13

    def draw(self, surface, font):
        surface.fill((15, 18, 27))
        surface.blit(font.render(self.title, False, (240, 213, 153)), (40, 18))
        for i, line in enumerate(self.lines):
            surface.blit(font.render(line, False, (196, 207, 223)), (40, 43 + i * 13))
        visible = max(1, (surface.get_height() - self.option_y - 10) // 20)
        self.scroll = max(0, min(self.scroll, self.selected))
        if self.selected >= self.scroll + visible:
            self.scroll = self.selected - visible + 1
        for i, option in enumerate(self.options[self.scroll:self.scroll + visible], self.scroll):
            color = (244, 219, 140) if i == self.selected else (182, 194, 213)
            surface.blit(font.render(('> ' if i == self.selected else '  ') + option[:65], False, color), (40, self.option_y + (i-self.scroll) * 20))


def recovery(paths, message='Scriptfall could not load your save.', *, frames=None):
    pygame.display.init(); pygame.font.init()
    window = pygame.display.set_mode((960, 540))
    from scriptfall.ui.fonts import ui_font
    canvas = pygame.Surface((480, 270)); font = ui_font(14)
    menu = Menu('Save recovery', ('Open Logs', 'Return to Title', 'Quit'),
                (message, 'Your save has not been deleted.', 'Full details are in local logs.'))
    recovery_menu = menu
    unavailable_title = Menu(f'SCRIPTFALL {__version__}',
        ('Learn to Play', 'Controls', 'Diagnostics', 'Retry Save', 'Quit'),
        ('Save unavailable. Your existing data is retained.',))
    clock = pygame.time.Clock(); count = 0
    while True:
        transform = DisplayTransform(canvas.get_size(), window.get_size())
        for event in pygame.event.get():
            if event.type == pygame.QUIT: return False
            action = menu.handle(event, transform)
            if action == 'Open Logs':
                import webbrowser
                webbrowser.open(paths.logs.as_uri())
            elif action == 'Return to Title': menu = unavailable_title
            elif action == 'Retry Save': return True
            elif action in ('Learn to Play', 'Controls', 'Diagnostics'):
                lines = LEARN if action == 'Learn to Play' else CONTROLS if action == 'Controls' else diagnostics(paths).splitlines()
                menu = Menu(action, ('Back',), lines)
            elif action == 'Back': menu = unavailable_title if menu is not recovery_menu else unavailable_title
            elif action == 'Quit': return False
        menu.draw(canvas, font); transform.draw(canvas, window); pygame.display.flip()
        clock.tick(60); count += 1
        if frames and count >= frames: return False


def title(paths, database_path, logger, *, frames=None):
    pygame.display.init(); pygame.font.init()
    window = pygame.display.set_mode((960, 540), pygame.RESIZABLE)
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
        home = Menu(f'SCRIPTFALL {__version__}',
            (('Continue', 'Characters') if characters else ()) +
            ('New Character', 'Learn to Play', 'Controls', 'Settings', 'Diagnostics', 'Credits', 'Quit'))
        menu = home; page = 'home'; name = ''; class_id = 'warrior'
        settings = SettingsPanel(); clock = pygame.time.Clock(); count = 0
        while True:
            transform = DisplayTransform(canvas.get_size(), window.get_size())
            for event in pygame.event.get():
                if event.type == pygame.QUIT: return None
                if settings.open:
                    _, updated = settings.handle(event, preferences)
                    if updated != preferences:
                        preferences = updated
                        repository.save_preferences(preferences)
                    continue
                if page == 'new' and event.type == pygame.TEXTINPUT:
                    name = (name + ''.join(c for c in event.text if c.isprintable()))[:24]
                if page == 'new' and event.type == pygame.KEYDOWN and event.key == pygame.K_BACKSPACE:
                    name = name[:-1]
                if page == 'new':
                    menu.lines = (f'Name: {name or "(type your name)"}', f'Class: {CLASSES[class_id].name}', *wrap(CLASS_INFO[class_id], 58))
                action = menu.handle(event, transform)
                if action in ('Quit',): return None
                if action == 'Continue': return dict(new=False, character_id=state.character_id, name='Player')
                if page == 'characters' and action and action != 'Back':
                    index = menu.selected
                    return dict(new=False, character_id=characters[index][0], name='Player')
                if action == 'New Character':
                    page = 'new'; menu = Menu('New Character', ('Change Class', 'Create Character', 'Back'))
                    pygame.key.start_text_input()
                elif page == 'new' and action == 'Change Class':
                    classes = tuple(CLASS_INFO); class_id = classes[(classes.index(class_id) + 1) % len(classes)]
                elif page == 'new' and action == 'Create Character' and name.strip():
                    return dict(new=True, character_id=None, name=name.strip(), class_id=class_id)
                elif action == 'Characters':
                    page = 'characters'; menu = Menu('Character Select',
                        tuple(f'{n} / {CLASSES[c].name} / Level {level}' for _, n, c, level in characters) + ('Back',))
                elif action in ('Learn to Play', 'Controls', 'Credits', 'Diagnostics'):
                    lines = LEARN if action == 'Learn to Play' else CONTROLS if action == 'Controls' else (
                        'Original Scriptfall placeholder art and synthesized audio.',
                        'pygame-ce, SDL, SQLAlchemy, platformdirs and PyInstaller.',
                        'See bundled CREDITS and THIRD_PARTY_LICENSES.') if action == 'Credits' else diagnostics(paths, renderer=pygame.display.get_driver(),database_path=database_path).splitlines()
                    menu = Menu(action, ('Skip Tutorial',) if action == 'Learn to Play' else ('Back',), lines); page = 'info'
                elif action == 'Settings': settings.open = True
                elif action in ('Back', 'Skip Tutorial'): menu = home; page = 'home'
            if page == 'new':
                menu.lines = (f'Name: {name or "(type your name)"}', f'Class: {CLASSES[class_id].name}', *wrap(CLASS_INFO[class_id], 58))
            menu.draw(canvas, font)
            if settings.open: settings.draw(canvas, font, preferences)
            transform.draw(canvas, window); pygame.display.flip()
            clock.tick(60); count += 1
            if frames and count >= frames: return None
    finally:
        pygame.key.stop_text_input()
        database.close()
