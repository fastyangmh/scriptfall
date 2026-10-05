"""Assassin mark contract. Owned by one runtime; no enemy references or persistence."""
from dataclasses import dataclass

MARK_RANGE = 100
MARK_PREPARATION = 1.0
MARK_WINDOW = 2.0
MARK_BONUS = .75
MARK_CONSUMERS = frozenset({'assassin_cut', 'precision_strike'})


@dataclass(frozen=True)
class MarkView:
    target_id: int | None
    preparation_remaining: float
    ready_remaining: float
    bonus: float

    @property
    def ready(self):
        return self.preparation_remaining <= 1e-9 and self.ready_remaining > 1e-9


@dataclass
class TargetMark:
    owner_id: int
    target_id: int
    preparation_remaining: float
    ready_remaining: float
    bonus: float
    action_id: int
    run: int | None = None

    def view(self, visible_ids):
        return MarkView(self.target_id if self.target_id in visible_ids else None,
                        self.preparation_remaining, self.ready_remaining, self.bonus)


def consume_mark(event, caster, skill, command, book):
    """Only the primary owner call supplies action metadata to apply_damage.

    Resolve RNG/damage once. Clear before downstream hooks can recurse; rejected
    actions never enter this boundary and zero events leave ownership intact.
    """
    mark = book.mechanics.mark
    eligible = (mark is not None and mark.owner_id == caster.id == event.source_id and
        mark.target_id == event.target_id == command.target_id and skill.id in MARK_CONSUMERS and
        mark.preparation_remaining <= 1e-9 and mark.ready_remaining > 1e-9 and
        book.action_sequence + 1 > mark.action_id and not event.legendary_power_id)
    if not eligible or event.amount <= 0:
        return event
    from dataclasses import replace
    bonus = event.amount * mark.bonus
    event = replace(event, amount=event.amount + bonus)
    book.mechanics.mark = None
    book.mechanics.fact('mark_consumed', 'marks_consumed', skill_id=skill.id,
        action_id=book.action_sequence + 1, bonus_damage=bonus)
    if book.mechanics.measure:
        book.mechanics.measure('qualifying_bonus_hits', 1)
    return event
