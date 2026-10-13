"""Passive upgrade previews depend on modifier sources, not just final stats."""
import pytest

from scriptfall.game.combat.actions import SkillBook
from scriptfall.game.commands import EquipSkill, LearnSkill, UpgradeSkill
from scriptfall.game.models import Entity
from scriptfall.game.stats import CharacterStats, StatModifier, Stats


def build():
    book = SkillBook(('slash', 'whirlwind'), level=20, class_id='warrior')
    book.execute(LearnSkill('iron_skin'), in_town=True)
    book.execute(EquipSkill('iron_skin', 2), in_town=True)
    actor = Entity(0, 'Player', 40, 40, CharacterStats(Stats(armor=0)))
    actor.stats.set_effect_modifiers(book.passive_modifiers())
    return book, actor


def preview(book, actor):
    return next(view for view in book.catalog_views(actor) if view.id == 'iron_skin')


@pytest.mark.parametrize('setter', [
    'recalculate', 'set_equipment_modifiers', 'set_level_modifiers',
    'set_allocation_modifiers', 'set_paragon_modifiers',
])
def test_equal_current_stats_do_not_reuse_stale_next_rank_preview(setter):
    book, actor = build()
    set_source = getattr(actor.stats, setter)
    set_source((StatModifier('armor', flat=3),))
    first = preview(book, actor)
    current = actor.stats.derived
    assert current.armor == 6
    assert first.next_effective_stats.armor == 9
    assert preview(book, actor) is first

    # Both legal stat compositions give 6 current armor, but rank two is
    # (3 + 6) = 9 in the first build and (0 + 6) * 2 = 12 in the second.
    set_source((StatModifier('armor', percent=1),))
    assert actor.stats.derived == current
    health, resource = actor.hp, actor.stats.resource
    second = preview(book, actor)

    assert second.next_effective_stats.armor == 12
    assert first.next_effective_stats.armor == 9
    assert preview(book, actor) is second
    assert (actor.hp, actor.stats.resource) == (health, resource)
    assert book.ranks['iron_skin'] == 1
    book.execute(UpgradeSkill('iron_skin'), in_town=True)
    actor.stats.set_effect_modifiers(book.passive_modifiers())
    assert second.next_effective_stats == actor.stats.derived


def test_unchanged_sources_reuse_bounded_immutable_catalog_views():
    book, actor = build()
    before = book.catalog_views(actor)
    for _ in range(25):
        after = book.catalog_views(actor)
        assert all(left is right for left, right in zip(before, after))
    assert len(book._views) == len(book.catalog)
    assert actor.stats.derived.armor == 3
    assert book.ranks['iron_skin'] == 1
