"""Shared text layout preserves content without repeatedly measuring each glyph."""
import pygame
import pytest

from scriptfall.ui.navigation import wrapped_lines


class MeasuredFont:
    """Deterministic variable glyph widths, with a count of metric requests."""
    def __init__(self):
        self.calls = 0

    def size(self, text):
        self.calls += 1
        return sum(4 if char in ' il.' else 12 if ord(char) > 127 else 8 for char in text), 16


def test_fitting_words_do_not_require_a_metric_call_for_each_character():
    message = ('Press the arrow keys to move and use your selected skill '
               'to defeat the nearest visible enemy.')
    font = MeasuredFont()
    assert wrapped_lines([message], font, 1000) == [message]
    # The common HUD path should scale with words; leave room for more than
    # one measurement per word without imposing an exact implementation.
    assert font.calls <= 2 * len(message.split())


@pytest.mark.parametrize(('messages', 'width', 'expected'), (
    (['alpha beta gamma'], 80, ['alpha beta', 'gamma']),
    (['abcdefghijkl'], 24, ['abc', 'def', 'ghi', 'jkl']),
    (['玩家需要完整資訊'], 36, ['玩家需', '要完整', '資訊']),
    (['a\n\nb', ''], 100, ['a', '', 'b', '']),
    (['  alpha  beta   gamma  '], 75, ['alpha ', 'beta  ', 'gamma  ']),
    (['abc'], 0, ['a', 'b', 'c']),
    ([''], -1, ['']),
))
def test_word_fast_path_retains_wrapping_spacing_and_long_token_content(messages, width, expected):
    assert wrapped_lines(messages, MeasuredFont(), width) == expected


@pytest.mark.parametrize('width', (48, 91, 248, 900))
def test_actual_font_wrapping_keeps_every_character_and_fits_lines(width):
    pygame.font.init()
    font = pygame.font.Font(None, 18)
    messages = ['XP 123 / 456  Requires level 40',
                '00000000-0000-4000-8000-123456789012',
                'AV To Wa ffi\n完整資訊 / 123']
    lines = wrapped_lines(messages, font, width)
    assert ''.join(lines).replace(' ', '') == ''.join(messages).replace(' ', '').replace('\n', '')
    assert all(font.size(line)[0] <= width for line in lines)
