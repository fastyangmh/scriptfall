"""Shared logical-canvas controls, focus rules and complete text inspection.

Rectangles are half-open pygame Rects: the same objects paint and hit-test.
Only the host owns physical key edges; panels allow navigation repeats only.
"""
from dataclasses import dataclass
import pygame

NAVIGATION_KEYS = (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT,
                   pygame.K_PAGEUP, pygame.K_PAGEDOWN, pygame.K_HOME, pygame.K_END)


def reject_action_repeat(event):
    """Keep navigation responsive without repeating a purchase or confirmation."""
    return (event.type == pygame.KEYDOWN and getattr(event, 'repeat', False)
            and event.key not in NAVIGATION_KEYS)


@dataclass(frozen=True)
class Control:
    action: str
    label: str
    rect: pygame.Rect
    enabled: bool = True
    reason: str = ''


def pointer(event, transform=None):
    pos = getattr(event, 'pos', None)
    if pos is None and event.type == pygame.MOUSEWHEEL and pygame.display.get_init():
        pos = pygame.mouse.get_pos()
    return transform.point(pos) if transform and pos is not None else pos


def hit(controls, point):
    return next((control for control in controls if point is not None and control.rect.collidepoint(point)), None)


def tab_step(event):
    if event.type == pygame.KEYDOWN and event.key in (pygame.K_LEFTBRACKET, pygame.K_RIGHTBRACKET):
        return -1 if event.key == pygame.K_LEFTBRACKET else 1
    return 0


def focus_step(event):
    if event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
        return -1 if getattr(event, 'mod', 0) & pygame.KMOD_SHIFT else 1
    return 0


def cycle_focus(current, regions, step):
    return regions[((regions.index(current) if current in regions else 0) + step) % len(regions)]


def buttons(actions, *, y=240, left=10, width=460, height=20):
    """Equal visible buttons with gaps that are deliberately not interactive."""
    cell = width // max(1, len(actions))
    return tuple(Control(action, label, pygame.Rect(left+i*cell, y, cell-4, height))
                 for i, (action, label) in enumerate(actions))


def paint_controls(surface, font, controls, *, selected=None, hover=None):
    for control in controls:
        active = control.action == selected
        color = (72, 65, 55) if active else (41, 44, 55)
        pygame.draw.rect(surface, color, control.rect)
        pygame.draw.rect(surface, (242, 211, 145) if active else (126, 132, 149) if hover == control.action else (73, 78, 92), control.rect, 1)
        old = surface.get_clip()
        surface.set_clip(old.clip(control.rect.inflate(-4, 0)))
        surface.blit(font.render(('> ' if active else '') + control.label, False,
                                (239, 225, 196) if control.enabled else (130, 132, 143)),
                     (control.rect.x+4, control.rect.y+3))
        surface.set_clip(old)


def wrapped_lines(messages, font, width):
    """Pixel wrap including long IDs and CJK text, without discarding content."""
    result = []
    for message in messages:
        for paragraph in str(message).split('\n'):
            line = ''
            for word in paragraph.split(' '):
                candidate = line + (' ' if line else '') + word
                # Most HUD words already fit. Measuring every growing prefix
                # again costs hundreds of font calls per frame. Only split a
                # token character by character when the token itself is wide.
                if font.size(candidate)[0] <= width:
                    line = candidate
                    continue
                if line:
                    result.append(line)
                    line = ''
                    if font.size(word)[0] <= width:
                        line = word
                        continue
                for char in word:
                    if line and font.size(line+char)[0] > width:
                        result.append(line)
                        line = ''
                    line += char
            result.append(line)
    return result


def elide(label, font, width):
    """A bounded list summary; callers expose the complete text in details."""
    if font.size(label)[0] <= width:
        return label
    while label and font.size(label+'...')[0] > width:
        label = label[:-1]
    return label+'...'


def draw_text_view(surface, font, rect, messages, scroll=0):
    lines = wrapped_lines(messages, font, rect.width-8)
    height = max(11, font.get_linesize())
    footer_height = max(12, font.get_linesize() + 2)
    count = max(1, (rect.height-footer_height)//height)
    scroll = max(0, min(scroll, max(0, len(lines)-count)))
    old = surface.get_clip()
    surface.set_clip(old.clip(rect))
    for index, line in enumerate(lines[scroll:scroll+count]):
        surface.blit(font.render(line, False, (220, 215, 199)), (rect.x+4, rect.y+index*height))
    surface.blit(font.render(f'PgUp/PgDn  {scroll+1}-{min(len(lines), scroll+count)}/{len(lines)}', False,
                            (163, 175, 192)), (rect.x+4, rect.bottom-footer_height))
    surface.set_clip(old)
    return scroll
