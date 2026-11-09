"""Catalog-wide geometry and physical inventory conservation regression checks."""
import pytest

from scriptfall.game.classes import CLASSES
from tools.gem_invariants import crafting_checks, geometry_checks, support_checks


@pytest.mark.parametrize('class_id', CLASSES)
def test_every_class_gem_rotates_fits_and_roundtrips_without_losing_inventory(class_id):
    result = geometry_checks(class_id)
    assert result['placed_roundtrips'] > 0
    assert result['rejected_origins'] > 0


@pytest.mark.parametrize('class_id', CLASSES)
def test_every_class_gem_preserves_physical_copies_through_repeated_crafting(class_id):
    result = crafting_checks(class_id)
    assert result['crafts'] > result['inventory_sequences']
    assert result['rejected_insufficient_copies'] == result['inventory_sequences']


@pytest.mark.parametrize('class_id', CLASSES)
def test_every_class_skill_and_support_obeys_geometry_tags_and_prism_ownership(class_id):
    result = support_checks(class_id)
    assert result['link_layouts'] > 0
    assert result['prism_layouts'] > 0
    assert result['rejected_overlaps'] > 0
