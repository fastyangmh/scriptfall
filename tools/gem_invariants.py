"""Deterministic board geometry, linking and physical-copy conservation checks.

These are initialized domain fixtures, not earned gameplay or native acceptance.
Run with ``python -m tools.gem_invariants --output NEW_FILE``.
"""
import argparse
from collections import Counter
from dataclasses import fields, replace
from itertools import product
import json
from math import acos, isclose, pi
from pathlib import Path
from time import perf_counter

from scriptfall.game.classes import CLASSES
from scriptfall.game.gems import BOARD_SIZE, BRIDGE_ID, REROLL_ASH, SUPPORTS, GemBoard, gem_shape
from scriptfall.game.skills import SKILLS, SkillCategory, Targeting
from tools.source_identity import environment_identity, source_identity


FORMS = ('base', 'bent', 'compact', 'bulky')
LEGACY_PROJECTILES = frozenset(('fireball', 'basic_shot', 'multishot', 'rain_of_arrows', 'spirit_bolt'))


def require(condition, case):
    if not condition:
        raise AssertionError(case)


def translated(shape, x, y):
    return {(x + dx, y + dy) for dx, dy in shape}


def touching(a, b):
    # Deliberately use Manhattan pair distances, independently of board linking.
    return any(abs(x - u) + abs(y - v) == 1 for x, y in a for u, v in b)


def fits(cells):
    return all(0 <= x < BOARD_SIZE and 0 <= y < BOARD_SIZE for x, y in cells)


def collection(class_id, gems, form):
    shaped = () if form == 'base' else tuple((key, form, 1) for key in gems)
    choices = () if form == 'base' else tuple((key, form) for key in gems)
    return GemBoard(class_id, stock=tuple((key, 1) for key in gems),
                    variant_stock=shaped, variants=choices)


def geometry_checks(class_id):
    """Every owned form/rotation at every origin on and just outside the board."""
    count = Counter()
    cls = CLASSES[class_id]
    for key, form in product((*cls.active_skills, *cls.passives, *SUPPORTS), FORMS):
        board = collection(class_id, (key,), form)
        previous = set(gem_shape(key, 3, form))
        for rotation in range(4):
            shape = set(gem_shape(key, rotation, form))
            turned = {(-y, x) for x, y in previous}
            left, top = min(x for x, _ in turned), min(y for _, y in turned)
            require(shape == {(x-left, y-top) for x, y in turned}, (key, form, rotation, 'rotation'))
            require(len(shape) == len(gem_shape(key, rotation, form)), (key, form, 'duplicate cells'))
            reached = {next(iter(shape))}
            while True:
                more = {cell for cell in shape - reached if touching({cell}, reached)}
                if not more:
                    break
                reached.update(more)
            require(reached == shape, (key, form, 'disconnected shape'))
            previous = shape
            count['shapes'] += 1
            for x, y in product(range(-1, BOARD_SIZE+1), repeat=2):
                valid = 0 <= x < BOARD_SIZE and 0 <= y < BOARD_SIZE and fits(translated(shape, x, y))
                try:
                    placed = board.place(key, x, y, rotation, learned=())
                except ValueError:
                    require(not valid, (key, form, rotation, x, y, 'rejected legal cells'))
                    count['rejected_origins'] += 1
                else:
                    require(valid, (key, form, rotation, x, y, 'accepted outside board'))
                    restored = GemBoard.from_dict(json.loads(json.dumps(placed.to_dict())),
                                                  class_id=class_id, learned=())
                    require(restored == placed, (key, form, rotation, x, y, 'round trip'))
                    require(placed.remove(key).stock == board.stock, (key, 'unsocket lost inventory'))
                    count['placed_roundtrips'] += 1
    return dict(count)


def eligible(skill, support):
    if skill.category != SkillCategory.ACTIVE:
        return False
    tags = set(skill.tags) | {'active'}
    if skill.id in LEGACY_PROJECTILES:
        tags.add('projectile')
    if skill.resource_cost > 0:
        tags.add('spender')
    return SUPPORTS[support].required_tag in tags


def check_effect(board, skill, support, linked, case):
    require(board.links(skill.id) == ((support,) if linked else ()), (*case, 'links'))
    effective = board.effective(skill)
    ratios = {
        'swift_link': {'cooldown': .8},
        'wide_link': {'area_of_effect': 1.4, 'damage': .85, 'damage_multiplier': .85},
        'focus_link': {'area_of_effect': .7, 'damage': 1.25, 'damage_multiplier': 1.25},
        'fork_link': {'damage': .7, 'damage_multiplier': .7},
        'vigor_link': {'damage': 1.2, 'damage_multiplier': 1.2, 'resource_cost': 1.15},
        'thrift_link': {'resource_cost': .75},
    }[support] if linked else {}
    for name, ratio in ratios.items():
        require(isclose(getattr(effective, name), getattr(skill, name)*ratio),
                (*case, name, 'support scalar'))
    require(effective.extra_projectiles == skill.extra_projectiles + int(linked and support == 'fork_link'),
            (*case, 'projectile count'))
    cone = linked and support in ('wide_link', 'focus_link') and skill.targeting == Targeting.DIRECTION
    if cone:
        expected_angle = min(pi, acos(skill.cone_cosine)*ratios['area_of_effect'])
        require(isclose(acos(effective.cone_cosine), expected_angle, abs_tol=1e-12), (*case, 'cone angle'))
    changed = set(ratios) | {'extra_projectiles'} | ({'cone_cosine'} if cone else set())
    for field in fields(skill):
        if field.name not in changed:
            require(getattr(effective, field.name) == getattr(skill, field.name),
                    (*case, field.name, 'unrelated metadata changed'))


def support_checks(class_id):
    """All class skill/support pairs, each shared form/rotation and nearby origin.

Both stones rotate independently across this deterministic matrix. A foreign
support is also checked with a Prism beside it and, where possible, away from it.
This does not enumerate every possible multi-gem layout.
"""
    cls = CLASSES[class_id]
    count = Counter()
    for key, support in product((*cls.active_skills, *cls.passives), SUPPORTS):
        if support == BRIDGE_ID:
            continue
        count['skill_support_pairs'] += 1
        foreign = SUPPORTS[support].class_id not in (None, class_id)
        definitions = tuple(SKILLS[key].at_rank(rank) for rank in (1, SKILLS[key].max_rank))
        matches = eligible(SKILLS[key], support)
        for form_index, form in enumerate(FORMS):
            for rotation in range(4):
                # Cycle the partner's rotation independently for each form.
                partner_rotation = (rotation + form_index) % 4
                base = collection(class_id, (key, support), form)
                base = replace(base, stock=base.stock + ((BRIDGE_ID, 1),))
                board = base.place(key, 0, 0, rotation, learned=())
                skill_cells = set(gem_shape(key, rotation, form))
                support_shape = gem_shape(support, partner_rotation, form)
                for x, y in product(range(BOARD_SIZE), repeat=2):
                    cells = translated(support_shape, x, y)
                    if not fits(cells):
                        continue  # All single-stone boundary cases are checked above.
                    case = (class_id, key, support, form, rotation, x, y)
                    if skill_cells & cells:
                        try:
                            board.place(support, x, y, partner_rotation, learned=())
                        except ValueError:
                            count['rejected_overlaps'] += 1
                        else:
                            require(False, (*case, 'accepted overlapping gems'))
                        continue
                    linked_board = board.place(support, x, y, partner_rotation, learned=())
                    adjacent = touching(skill_cells, cells)
                    for definition in definitions:
                        check_effect(linked_board, definition, support, adjacent and matches and not foreign, case)
                    count['link_layouts'] += 1
                    if not foreign:
                        continue
                    occupied = skill_cells | cells
                    # One example of each Prism relationship for this layout.
                    choices = {}
                    for cell in product(range(BOARD_SIZE), repeat=2):
                        if cell not in occupied:
                            choices.setdefault(touching({cell}, cells), cell)
                    for by_support, cell in choices.items():
                        bridged = linked_board.place(BRIDGE_ID, *cell, learned=())
                        require(bridged.support_enabled(support) is by_support, (*case, cell, 'foreign support'))
                        for definition in definitions:
                            check_effect(bridged, definition, support, adjacent and matches and by_support, case)
                        require(bridged.remove(BRIDGE_ID) == linked_board, (*case, 'remove Prism'))
                        count['prism_layouts'] += 1
    return dict(count)


def crafting_checks(class_id):
    """Every gem with and without mastery, mixed physical forms, and repeated crafts."""
    cls = CLASSES[class_id]
    count = Counter()
    for key in (*cls.active_skills, *cls.passives, *SUPPORTS):
        for mastered in ((False,) if key in SUPPORTS else (False, True)):
            learned = (key,) if mastered else ()
            board = GemBoard(class_id, stock=((key, 8),),
                             variant_stock=tuple((key, form, 2) for form in FORMS[1:]), ash=5*REROLL_ASH)
            total = board.copies(key, learned)
            count['inventory_sequences'] += 1
            while total >= 3:
                before = board
                board = board.place(key, 0, 0, learned=learned).reroll(key, learned=learned)
                total -= 2
                require(board.copies(key, learned) == total, (key, mastered, 'craft copies'))
                require(sum(n for _, n in board.shape_counts(key, learned)) == total, (key, 'shape accounting'))
                require(board.ash == before.ash-REROLL_ASH, (key, 'craft ash'))
                require(board.craft_sequence == before.craft_sequence+1, (key, 'craft sequence'))
                require(not board.placements and not any(board.bindings), (key, 'craft must unsocket'))
                saved = json.loads(json.dumps(board.to_dict()))
                require(GemBoard.from_dict(saved, class_id=class_id, learned=learned) == board, (key, 'craft reload'))
                if mastered:
                    require(board.copies(key, ()) == total-1, (key, 'mastery refund'))
                    refunded = GemBoard.from_dict(saved, class_id=class_id, learned=())
                    require(refunded.copies(key, learned) == total, (key, 'relearn cloned gem'))
                count['crafts'] += 1
            try:
                board.reroll(key, learned=learned)
            except ValueError:
                count['rejected_insufficient_copies'] += 1
            else:
                require(False, (key, 'forged without three copies'))
    return dict(count)


def run(classes):
    return {class_id: dict(geometry=geometry_checks(class_id), supports=support_checks(class_id),
                          crafting=crafting_checks(class_id)) for class_id in classes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--classes', nargs='+', choices=tuple(CLASSES), default=tuple(CLASSES))
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Reserve the receipt before expensive work; never replace earlier evidence.
    with args.output.open('x') as output:
        root = Path(__file__).resolve().parents[1]
        identity, start = source_identity(root), perf_counter()
        report = dict(status='failed', kind='initialized domain invariants',
                      source_identity=identity, environment=environment_identity(root))
        try:
            report['classes'] = run(args.classes)
            require(source_identity(root) == identity, 'Source changed during invariant validation')
            report['status'] = 'passed'
        except Exception as error:
            report['error'] = repr(error)
            raise
        finally:
            report['elapsed_seconds'] = perf_counter()-start
            json.dump(report, output, indent=2)
            output.write('\n')
    print(json.dumps({key: value for key, value in report.items() if key not in ('source_identity', 'environment')}))


if __name__ == '__main__':
    main()
