"""Build space, linked skill effects, and resource-conserving gem crafting."""
from dataclasses import replace
import json

import pytest

from scriptfall.game.classes import CLASSES
from scriptfall.game.gems import BOARD_SIZE, BRIDGE_ID, REROLL_ASH, GemBoard, GemLayout, gem_shape
from scriptfall.game.skills import SKILLS


@pytest.mark.parametrize('class_id', CLASSES)
def test_legacy_class_loadout_retains_holes_and_every_skill_across_json(class_id):
    a, b = CLASSES[class_id].skills[:2]
    old = (a, None, None, b)
    board = GemBoard.from_legacy(class_id, old)
    assert board.bindings == old and board.placed_skills == (a, b)
    assert not board.auto_cast
    assert GemBoard.from_dict(json.loads(json.dumps(board.to_dict())), class_id=class_id, learned=(a, b)) == board
    with pytest.raises(ValueError, match='not learned'):
        board.validate((a,))


def test_board_area_and_shapes_determine_loadout_independently_from_four_hotkeys():
    learned = CLASSES['mage'].active_skills[:5]
    board = GemBoard('mage')
    for skill, (x, y) in zip(learned, ((0, 0), (3, 0), (0, 3), (3, 3), (2, 2))):
        board = board.place(skill, x, y, learned=learned)
    assert set(board.placed_skills) == set(learned)
    assert board.bindings == learned[:4]
    rebound = board.bind(learned[-1], 0)
    assert set(rebound.placed_skills) == set(learned)
    assert rebound.bindings[0] == learned[-1]


def test_rotation_and_geometry_reject_overlap_and_edges_without_dislodging_parts():
    board = GemBoard('mage').place('fireball', 1, 1, learned=['fireball'])
    assert set(board.shape('fireball')) == {(0,0),(1,0),(0,1)}
    assert set(board.shape('fireball',1)) == {(0,0),(1,0),(1,1)}
    with pytest.raises(ValueError, match='overlap'):
        board.place('wide_link',1,1,learned=['fireball'])
    with pytest.raises(ValueError, match='outside'):
        board.place('fireball',BOARD_SIZE-1,BOARD_SIZE-1,learned=['fireball'])
    assert board.placements[0].x == 1 and board.placements[0].y == 1
    assert gem_shape('wide_link',1) == ((0,0),(0,1))


def test_links_require_edge_contact_and_matching_tag_once_per_distinct_gem():
    learned = ('fireball', 'teleport')
    fire = SKILLS['fireball'].at_rank(3)
    board = GemBoard('mage').place('fireball',1,1,learned=learned)
    board = board.place('teleport',3,0,learned=learned)
    board = board.place('wide_link',1,0,learned=learned)
    assert board.links('fireball') == ('wide_link',)  # two edges touch the same gem
    assert board.links('teleport') == ()               # touching but not an area skill
    resolved = board.effective(fire)
    assert resolved.area_of_effect == pytest.approx(fire.area_of_effect*1.4)
    assert resolved.damage_multiplier == pytest.approx(fire.damage_multiplier*.85)
    diagonal = board.place('wide_link',3,2,learned=learned)
    assert diagonal.links('fireball') == () and diagonal.effective(fire) is fire


def test_one_link_can_affect_two_equipped_skills_but_never_passives():
    learned = ('fireball','frost_nova')
    board = GemBoard('mage').place('fireball',0,0,learned=learned).place('frost_nova',3,0,learned=learned)
    board = board.place('swift_link',2,0,1,learned=learned)
    for key in learned:
        assert board.links(key) == ('swift_link',)
        assert board.effective(SKILLS[key]).cooldown == pytest.approx(SKILLS[key].cooldown*.8)
    passive = CLASSES['mage'].passives[0]
    board = board.place(passive,2,2,learned=(*learned,passive))
    assert board.links(passive) == ()


def test_foreign_link_needs_a_prism_touching_that_support_not_just_the_skill():
    learned = ('fireball',)
    board = GemBoard('mage', stock=((BRIDGE_ID,1),('fork_link',1)))
    board = board.place('fireball',0,0,learned=learned).place('fork_link',2,0,learned=learned)
    assert board.links('fireball') == () and not board.support_enabled('fork_link')
    prism_by_skill = board.place(BRIDGE_ID,0,2,learned=learned)
    assert prism_by_skill.links('fireball') == ()
    linked = prism_by_skill.place(BRIDGE_ID,4,0,learned=learned)
    assert linked.support_enabled('fork_link') and linked.links('fireball') == ('fork_link',)
    assert linked.remove(BRIDGE_ID).links('fireball') == ()
    with pytest.raises(ValueError, match='not owned or learned'):
        linked.place('basic_shot',0,4,learned=('basic_shot',))


def test_skill_and_support_crafts_consume_three_to_make_one_atomic_stashed_variant():
    learned = ('fireball',)
    board = GemBoard('mage', stock=(('fireball',2), ('swift_link',3)), ash=REROLL_ASH*2)
    board = board.place('fireball',0,0,learned=learned).place('swift_link',2,0,learned=learned)
    crafted = board.reroll('fireball',learned=learned)
    assert crafted.copies('fireball',learned) == 1 and crafted.ash == REROLL_ASH
    assert crafted.craft_sequence == 1 and crafted.placed_skills == () and crafted.bindings == (None,)*4
    assert dict(crafted.variants)['fireball'] in ('bent','compact','bulky')
    assert crafted.placements[0].gem_id == 'swift_link'
    restored = GemBoard.from_dict(crafted.to_dict(),class_id='mage',learned=learned)
    rerolled = restored.reroll('swift_link',learned=learned)
    assert rerolled == crafted.reroll('swift_link',learned=learned)
    assert rerolled.copies('swift_link',learned)==1 and rerolled.ash==0 and not rerolled.placements
    with pytest.raises(ValueError,match='three copies'):
        restored.reroll('fireball',learned=learned)
    with pytest.raises(ValueError,match='ash'):
        replace(board,ash=0).reroll('fireball',learned=learned)
    assert board.ash == 2*REROLL_ASH and len(board.placements)==2


def test_layout_cannot_restore_currency_or_grant_missing_inventory():
    earned = ('fireball',)
    richer = GemBoard('mage',stock=(('fork_link',1),),ash=1700).place('fork_link',0,0,learned=earned)
    preset = GemLayout.from_dict(richer.layout_dict())
    poorer = GemBoard('mage',stock=(),ash=5)
    with pytest.raises(ValueError, match='not owned'):
        poorer.with_layout(preset,learned=earned)
    new = richer.with_layout(poorer.layout,learned=earned)
    assert new.stock == richer.stock and new.ash == richer.ash
    assert new.placements == ()
    with pytest.raises(ValueError):
        poorer.with_layout(richer.to_dict(),learned=earned)


@pytest.mark.parametrize('damage', ('boolean_rotation','foreign_skill','bound_without_placement','negative_stock','duplicate','oversized'))
def test_save_rejects_malformed_or_unowned_placements(damage):
    b = GemBoard.from_legacy('mage',('fireball',None,None,None))
    data = b.to_dict()
    if damage == 'boolean_rotation':
        data['placements'][0]['rotation']=False
    elif damage == 'foreign_skill':
        data['placements'][0]['gem_id']='slash';data['bindings'][0]='slash'
    elif damage == 'bound_without_placement':
        data['placements']=[]
    elif damage == 'negative_stock':
        data['stock']['fork_link']=-2
    elif damage == 'duplicate':
        data['placements']*=2
    else:
        data['placements']*=26
    with pytest.raises(ValueError):
        GemBoard.from_dict(data,class_id='mage',learned=('fireball','slash'))


def test_drops_are_seeded_and_bosses_can_earn_every_recipe_ingredient_without_outside_currency():
    b = GemBoard('knight')
    learned = CLASSES['knight'].skills
    for seed in range(100):
        prior = b
        b = b.reward(seed,boss=True,learned=learned)
        assert b == prior.reward(seed,boss=True,learned=reversed(learned))
    assert b.ash >= REROLL_ASH and b.copies(BRIDGE_ID,learned) > 0
    skill = next(s for s in learned if b.copies(s,learned) >= 3)
    result = b.reroll(skill, learned=learned)
    assert result.copies(skill,learned) == b.copies(skill,learned)-2


def test_looted_unmastered_skill_can_be_placed_and_survives_without_granting_mastery():
    learned = ('fireball',)
    board = GemBoard('mage')
    for seed in range(150):
        board = board.reward(seed, boss=True, learned=learned, level=8)
    drops = [key for key, _ in board.stock if key in CLASSES['mage'].active_skills and key not in learned]
    assert drops and all(SKILLS[key].unlock_level <= 8 for key in drops)
    skill = drops[0]
    equipped = board.place(skill, 0, 0, learned=learned)
    assert equipped.placed_skills == (skill,) and equipped.copies(skill, learned) == dict(board.stock)[skill]
    assert GemBoard.from_dict(equipped.to_dict(), class_id='mage', learned=learned) == equipped
    empty = GemBoard('mage')
    with pytest.raises(ValueError, match='not owned'):
        empty.with_layout(equipped.layout, learned=learned)


def test_craft_preserves_other_copies_and_future_drops_arrive_with_ordinary_shapes():
    # Three ordinary Hastes pay the recipe while the already-shaped copies survive.
    board = GemBoard('mage', stock=(('swift_link',6),),
                     variant_stock=(('swift_link','compact',2),('swift_link','bulky',1)), ash=REROLL_ASH)
    assert board.shape_counts('swift_link',()) == (('base',3),('compact',2),('bulky',1))
    crafted = board.reroll('swift_link',learned=())
    result = dict(crafted.variants)['swift_link']
    counts = dict(crafted.shape_counts('swift_link',()))
    assert crafted.copies('swift_link',()) == 4 and counts['compact'] >= 2 and counts['bulky'] >= 1
    assert counts[result] == {'bent':0, 'compact':2, 'bulky':1}[result] + 1
    for seed in range(200):
        new = crafted.reward(seed,boss=True)
        if new.copies('swift_link',()) > 4:
            break
    assert new.shape_counts('swift_link',()) == (('base',1), *crafted.shape_counts('swift_link',()))
    assert dict(new.variants)['swift_link'] == result
    assert 'base' not in crafted.owned_shapes('swift_link',())
    with pytest.raises(ValueError,match='not owned'):
        crafted.select_shape('swift_link','base',learned=())


def test_crafted_mastery_copy_cannot_be_cloned_by_refunding_and_learning_again():
    known = ('fireball',)
    board = GemBoard('mage',stock=(('fireball',2),),ash=REROLL_ASH)
    crafted = board.reroll('fireball',learned=known)
    made = dict(crafted.variants)['fireball']
    assert crafted.shape_counts('fireball',known) == ((made,1),)
    assert crafted.shape_counts('fireball',()) == ()
    # Finding an ordinary stone after a refund gives access only to that physical drop.
    found = replace(crafted,stock=(('fireball',1),))
    assert found.owned_shapes('fireball',()) == ('base',)
    placed = found.place('fireball',0,0,learned=())
    assert placed.layout.shapes == () and placed.shape('fireball') == gem_shape('fireball')
    with pytest.raises(ValueError,match='not owned'):
        found.select_shape('fireball',made,learned=())
    assert found.shape_counts('fireball',known) == (('base',1),(made,1))
    assert GemBoard.from_dict(found.to_dict(),class_id='mage',learned=()) == found


def test_switch_shape_in_place_is_atomic_and_preset_restores_only_an_owned_copy():
    known = ('fireball',)
    collection = GemBoard('mage',stock=(('fireball',1),('swift_link',1)),
                          variant_stock=(('fireball','compact',1),))
    compact = collection.select_shape('fireball','compact',learned=known)
    equipped = compact.place('fireball',0,0,learned=known).place('swift_link',0,1,learned=known)
    assert equipped.layout.shapes == (('fireball','compact'),)
    assert equipped.bindings[0] == 'fireball'
    with pytest.raises(ValueError, match='overlap'):
        equipped.select_shape('fireball','base',learned=known)
    assert equipped.shape('fireball') == gem_shape('fireball', variant='compact')
    expanded = equipped.remove('swift_link').select_shape('fireball','base',learned=known)
    assert expanded.bindings == equipped.bindings and expanded.placements[0] == equipped.placements[0]
    assert expanded.with_layout(equipped.layout_dict(),learned=known) == equipped
    poor = GemBoard('mage',stock=(('swift_link',1),))
    with pytest.raises(ValueError, match='not owned'):
        poor.with_layout(equipped.layout_dict(),learned=known)
    invalid = equipped.layout_dict()
    invalid['shapes']['fork_link'] = 'bulky'
    with pytest.raises(ValueError,match='shape'):
        GemLayout.from_dict(invalid)


@pytest.mark.parametrize('counterfeit', ('excess','duplicate','boolean','foreign','selected'))
def test_shape_payload_rejects_counterfeit_copies(counterfeit):
    board = GemBoard('mage',stock=(('swift_link',1),),variant_stock=(('swift_link','bent',1),))
    data = board.to_dict()
    if counterfeit == 'excess':
        data['variant_stock'][0][2] = 2
    elif counterfeit == 'duplicate':
        data['variant_stock'] *= 2
    elif counterfeit == 'boolean':
        data['variant_stock'][0][2] = True
    elif counterfeit == 'foreign':
        data['mastery_shapes']['slash'] = 'compact'
    else:
        data['variants']['swift_link'] = 'bulky'
    with pytest.raises(ValueError):
        GemBoard.from_dict(data,class_id='mage',learned=())


def test_prior_single_shape_receipt_migrates_counts_and_does_not_reshape_new_loot():
    data = GemBoard('mage',stock=(('fireball',1),('wide_link',2))).to_dict()
    data.update(version=1,variants={'fireball':'compact','wide_link':'bulky'})
    del data['variant_stock'], data['mastery_shapes']
    new = GemBoard.from_dict(data,class_id='mage',learned=('fireball',))
    assert new.shape_counts('fireball',('fireball',)) == (('compact',2),)
    assert new.shape_counts('wide_link',()) == (('bulky',2),)
    assert dict(new.reward(0,boss=True).variants) == dict(new.variants)
    assert GemBoard.from_dict(new.to_dict(),class_id='mage',learned=('fireball',)) == new


def test_rotation_of_deliberately_unbound_gem_preserves_shortcut_choice():
    known = ('fireball',)
    board = GemBoard('mage').place('fireball',0,0,learned=known).bind(None,0)
    moved = board.place('fireball',0,1,1,learned=known)
    assert moved.bindings == (None,)*4 and moved.placed_skills == known
