"""Generate source-host glyph/advance comparison evidence without a display."""
import json
from pathlib import Path
import pygame
from scriptfall.ui.fonts import ui_font, programming_font

output = Path('build/validation')
output.mkdir(parents=True, exist_ok=True)
pygame.font.init()
old = pygame.font.SysFont('monospace', 11)
new = programming_font()
rows = [('Historical default UI', pygame.font.Font(None, 14)), ('Generic monospace', old),
        ('Candidate UI Arial / 12', ui_font()), ('Candidate dense UI / 10', ui_font(10)),
        ('Candidate code Menlo / 12', new)]
canvas = pygame.Surface((640, 222)); canvas.fill((20, 24, 35))
for index, (label, font) in enumerate(rows):
    canvas.blit(ui_font().render(label, False, 'white'), (5, 8 + index * 42))
    canvas.blit(font.render("0 O  1 l I  ' \"  : ;  , .  ( ) [ ] { } _ - = a A", False, 'white'),
                (5, 26 + index * 42))
pygame.image.save(pygame.transform.scale(canvas, (1280, 444)), str(output/'font-audit.png'))
(output/'font-audit.json').write_text(json.dumps({
    'generic_monospace_match': pygame.font.match_font('monospace'),
    'old_advances': old.metrics('0O1lI'), 'new_advances': new.metrics('0O1lI'),
    'ui_match': pygame.font.match_font('arial'), 'code_match': pygame.font.match_font('menlo'),
    'code_line_height': new.get_linesize(), 'ui_size': 12, 'dense_ui_size': 10, 'menu_size': 14,
    'dense_ink_height': ui_font(10).render('Agyp_:0', False, 'white').get_bounding_rect().height,
}, indent=2) + '\n')
