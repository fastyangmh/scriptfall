"""Skill state and execution; all victims go through the damage pipeline."""
from dataclasses import replace
from math import hypot
from random import Random
from scriptfall.game.commands import CastSkill
from scriptfall.game.gems import GemBoard
from scriptfall.game.progression import SKILL_POINTS_PER_LEVEL
from scriptfall.game.combat.damage import DamageEvent, DamageRequest, calculate_damage
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.combat.targeting import CastRejected, select_targets, fork_targets
from scriptfall.game.models import Entity
from scriptfall.game.skills import SKILLS, SkillView, SkillCategory, Targeting, CLASS_PASSIVES, CLASS_ACTIVES, F19_SKILLS, rank_requirement, rank_point_cost
from scriptfall.game.combat.legendary import LegendaryEffects
from scriptfall.game.combat.mechanics import CombatMechanics


class SkillBook:
    """Own mastery and the equipped board. Four manual keys are board bindings."""
    def __init__(self, skill_ids, cooldowns=None, level=20, ranks=None, slots=None,
                 skill_points=None, class_id='', persist=None, talent_allocations=(), board=None):
        from scriptfall.game.classes import CLASSES
        if not class_id:
            class_id = next((key for key, definition in CLASSES.items()
                             if set(skill_ids) <= set(definition.skills)), '')
        self.class_id, self.skill_ids, self.level = class_id, skill_ids, level
        self.cooldowns = {} if cooldowns is None else cooldowns
        self.ranks = ranks if ranks else dict.fromkeys(skill_ids, 1)
        self.skill_points = SKILL_POINTS_PER_LEVEL * level if skill_points is None else skill_points
        self.persist = persist if persist is not None else lambda: True
        self.talent_allocations = talent_allocations
        self.mechanics = CombatMechanics(class_id)
        self.action_sequence = 0
        self._definitions, self._views = {}, {}
        if board is None:
            initial = tuple(skill_ids[:4])
            bindings = slots if slots is not None else initial + (None,) * (4 - len(initial))
            board = GemBoard.from_legacy(class_id, bindings)
        self.restore_board(board, slots)
        self.validate_build()

    @property
    def slots(self):
        """Detached legacy projection of the four manual key bindings."""
        return list(self.board.bindings)

    @property
    def equipped_ids(self):
        return self._equipped_ids

    def restore_board(self, board, slots=None):
        if slots is not None and tuple(slots) != board.bindings:
            raise ValueError('Quick bindings do not match the saved gem board')
        self.set_board(board)

    def set_board(self, board):
        if board.class_id != self.class_id:
            raise ValueError('Skill gems belong to a different class')
        board.validate(self.ranks)
        for skill_id in board.placed_skills:
            if skill_id not in self.skill_ids and self.level < SKILLS[skill_id].unlock_level:
                raise ValueError(f'Skill gem requires level {SKILLS[skill_id].unlock_level}')
        old = getattr(self, 'board', None)
        self.board = board
        self._equipped_ids = board.placed_skills
        # Currency and spare copies from a kill cannot change the combat plan.
        if old is None or old.placements != board.placements or old.variants != board.variants:
            self._definitions.clear()
            self._views.clear()
        elif old.bindings != board.bindings:
            self._views.clear()

    @property
    def catalog(self):
        return self.skill_ids + CLASS_PASSIVES.get(self.class_id, ()) + CLASS_ACTIVES.get(self.class_id, ())

    def validate_build(self):
        if (type(self.skill_points) is not int or self.skill_points < 0
            or any(type(r) is not int or s not in self.catalog or not 1 <= r <= SKILLS[s].max_rank for s, r in self.ranks.items())
            or any(self.ranks.get(s, 0) < 1 for s in self.skill_ids)):
            raise ValueError('Invalid skill build')
        self.board.validate(self.ranks)
        for s, rank in self.ranks.items():
            if (rank > 1 or s not in self.skill_ids) and self.level < rank_requirement(SKILLS[s], rank):
                raise ValueError(f'{s} requires level {rank_requirement(SKILLS[s], rank)}')
        spent = self.investment_cost(self.ranks)
        if spent + self.skill_points != SKILL_POINTS_PER_LEVEL * self.level:
            raise ValueError('Invalid skill point budget')

    def investment_cost(self, ranks):
        """Current paid ranks/learning cost, excluding free starter ranks."""
        return sum(sum(rank_point_cost(n) for n in range(1, r + 1)) - (1 if s in self.skill_ids else 0) for s, r in ranks.items())

    def definition(self, skill_id):
        return self._rank_definition(skill_id, self.ranks.get(skill_id, 1))

    def _rank_definition(self, skill_id, rank):
        key = (skill_id, rank)
        if key not in self._definitions:
            self._definitions[key] = self.board.effective(SKILLS[skill_id].at_rank(rank))
        return self._definitions[key]

    def passive_modifiers(self):
        return tuple(m for s in self.equipped_ids if self.level >= SKILLS[s].unlock_level
                     and SKILLS[s].category == SkillCategory.PASSIVE
                     for m in self.definition(s).passive_modifiers)

    def execute(self, command, *, in_town):
        from scriptfall.game.commands import LearnSkill, UpgradeSkill, EquipSkill, UnequipSkill, RespecSkills
        if not in_town:
            raise ValueError('Build changes require town')
        if isinstance(command, RespecSkills):
            ranks = dict.fromkeys(self.skill_ids, 1)
            board = replace(self.board, placements=(), bindings=(None,) * 4)
            for index, skill_id in enumerate(self.skill_ids[:4]):
                board = board.legacy_equip(skill_id, index, learned=ranks)
            self.ranks = ranks
            self.set_board(board)
            self.skill_points = SKILL_POINTS_PER_LEVEL * self.level
            return
        if isinstance(command, (EquipSkill, UnequipSkill)):
            if type(command.slot) is not int or not 0 <= command.slot < 4:
                raise ValueError('Skill slot must be 0 through 3')
            if isinstance(command, UnequipSkill):
                old = self.board.bindings[command.slot]
                if old is not None:
                    self.set_board(self.board.remove(old))
                return
        s = command.skill_id
        if s not in self.catalog:
            raise ValueError('Skill belongs to another class or is unknown')
        if self.level < SKILLS[s].unlock_level:
            raise ValueError('Skill level requirement not met')
        rank = self.ranks.get(s, 0)
        if isinstance(command, EquipSkill):
            self.set_board(self.board.legacy_equip(s, command.slot, learned=self.ranks))
        elif isinstance(command, (LearnSkill, UpgradeSkill)):
            if isinstance(command, LearnSkill) and rank:
                raise ValueError('Skill already learned; use upgrade')
            if isinstance(command, UpgradeSkill) and not rank:
                raise ValueError('Skill must be learned')
            if rank >= SKILLS[s].max_rank:
                raise ValueError('Maximum skill rank')
            required = rank_requirement(SKILLS[s], rank + 1)
            if self.level < required:
                raise ValueError(f'{s} requires level {required}')
            cost = rank_point_cost(rank + 1)
            if self.skill_points < cost:
                raise ValueError('Insufficient skill points')
            self.ranks[s] = rank + 1
            self.skill_points -= cost

    def _view_context(self, caster, powers, sets):
        if caster is None:
            return None
        return (caster.stats.derived, tuple(self.ranks.items()), self.board.bindings, self.level,
                self.talent_allocations,
                (self.mechanics.mark.owner_id, self.mechanics.mark.preparation_remaining > 1e-9,
                 self.mechanics.mark.ready_remaining > 1e-9) if self.talent_allocations and self.mechanics.mark else None,
                self.mechanics.talent_previous, self.mechanics.talent_sequence_remaining > 1e-9,
                self.mechanics.talent_counter_remaining > 1e-9, self.mechanics.talent_command_remaining > 1e-9,
                self.mechanics.combo_points, self.mechanics.flow, self.mechanics.mark is not None,
                (caster.x, caster.y) if 'sanctuary_momentum' in self.equipped_ids or self.talent_allocations else None,
                tuple((e.id, e.remaining > 1e-9) for e in caster.effects),
                tuple(powers.active) if powers else (), tuple(sets.active) if sets else ())

    def catalog_views(self, caster=None, powers=None, sets=None):
        # Shared immutable inputs are identical for this pure catalog pass.
        context = self._view_context(caster, powers, sets)
        return tuple(self._view(s, caster, powers, sets, context) for s in self.catalog)

    def _view(self, s, caster=None, powers=None, sets=None, context=None):
        rank = self.ranks.get(s, 0)
        cooldown = self.cooldowns.get(s, 0)
        unlocked = self.level >= SKILLS[s].unlock_level
        slot = self.board.bindings.index(s) if s in self.board.bindings else None
        socketed = s in self.equipped_ids
        effective = None
        effective_cooldown = None
        reason = ''
        if caster is not None:
            if context is None:
                context = self._view_context(caster, powers, sets)
            context = (context, self.mechanics.mark.preparation_remaining > 1e-9
                       if s == 'prepared_dart' and self.mechanics.mark else None)
            if socketed and SKILLS[s].category == SkillCategory.PASSIVE and rank < SKILLS[s].max_rank:
                # Equal current stats can have different next-rank results.
                # Retain immutable resolver inputs, not just their derived sum.
                stats = caster.stats
                context = (context, stats.base, stats.primary, stats.modifiers,
                           stats.level_modifiers, stats.equipment_modifiers,
                           stats.effect_modifiers, stats.allocation_modifiers, stats.paragon_modifiers)
        active = next((e.remaining for e in caster.effects if e.id == 'berserk' and e.remaining > 1e-9), 0) if caster is not None and s == 'berserk' else 0
        if s == 'berserk':
            context = (context, active)
        previous = self._views.get(s)
        base_signature = (rank, cooldown, unlocked, slot, SKILLS[s].max_rank, self.skill_points, context)
        if previous is not None and previous[0] == base_signature:
            return previous[1]
        if caster is not None and SKILLS[s].category != SkillCategory.PASSIVE:
            try:
                effective = prepare_skill(self.definition(s), caster, self, powers, sets)
                effective_cooldown = skill_cooldown(effective, caster)
            except CastRejected as error:
                reason = str(error)
        view = SkillView(self.definition(s), cooldown, unlocked, rank, slot,
            self._rank_definition(s, rank + 1) if rank < SKILLS[s].max_rank else None,
            effective, effective_cooldown, reason, active_remaining=active,
            recovery_remaining=max(0, cooldown-active) if s == 'berserk' else 0, socketed=socketed)
        if view.next_rank:
            required = rank_requirement(SKILLS[s], rank + 1)
            cost = rank_point_cost(rank + 1)
            upgrade_reason = (f'Requires level {required}' if self.level < required else
                              'Insufficient skill points' if self.skill_points < cost else '')
            next_effective = None
            next_cooldown = None
            if caster is not None and SKILLS[s].category != SkillCategory.PASSIVE:
                try:
                    next_effective = prepare_skill(view.next_rank, caster, self, powers, sets)
                    next_cooldown = skill_cooldown(next_effective, caster)
                except CastRejected:
                    pass
            next_stats = None
            capped = ()
            if caster is not None and socketed and SKILLS[s].category == SkillCategory.PASSIVE:
                from scriptfall.game.stats import calculate_stats, StatModifier
                current_mods = view.definition.passive_modifiers
                next_mods = view.next_rank.passive_modifiers
                delta = tuple(StatModifier(m.stat, -m.flat, -m.percent) for m in current_mods) + next_mods
                if s == 'steadfast':
                    from scriptfall.game.combat.effects import knight_position_modifiers
                    position = (caster.x, caster.y)
                    old_position = knight_position_modifiers(caster.effects, position, self.equipped_ids, self.ranks)
                    next_position = knight_position_modifiers(caster.effects, position, self.equipped_ids, {**self.ranks, s: rank+1})
                    delta += tuple(StatModifier(m.stat, -m.flat, -m.percent) for m in old_position) + next_position
                stats = caster.stats
                next_stats = calculate_stats(stats.base, stats.primary, stats.modifiers + stats.level_modifiers +
                    stats.equipment_modifiers + stats.effect_modifiers + stats.allocation_modifiers + stats.paragon_modifiers + delta)
                capped = tuple(dict.fromkeys(m.stat for m in next_mods
                    if getattr(next_stats, m.stat) == getattr(stats.derived, m.stat)))
            view = replace(view, next_rank_level=required, next_rank_cost=cost,
                           upgrade_reason=upgrade_reason, next_effective_definition=next_effective,
                           next_effective_cooldown=next_cooldown, next_effective_stats=next_stats, capped_stat_fields=capped)
        else:
            view = replace(view, upgrade_reason='Maximum skill rank')
        self._views[s] = (base_signature, view)
        return self._views[s][1]

    def advance(self, dt: float) -> None:
        for skill_id in self.cooldowns:
            self.cooldowns[skill_id] = max(0, self.cooldowns[skill_id] - dt)

    def views(self) -> tuple[SkillView, ...]:
        return tuple(self._view(s) for s in self.equipped_ids)


def apply_damage(request: DamageRequest, attacker: Entity, target: Entity,
                 rng: Random, *, book=None, skill=None, command=None) -> DamageEvent:
    event = calculate_damage(request, attacker.stats.derived, target.stats.derived, rng)
    if any(e.id == 'warden_active' and e.remaining > 1e-9 for e in target.effects):
        event = replace(event, amount=event.amount * .5)
    if any(e.id == 'keeper_cover' and e.remaining > 1e-9 for e in target.effects):
        event = replace(event, amount=event.amount * .85)
    if book is not None and book.mechanics.mark is not None:
        # The Mark's public bonus fact describes resolved damage, including
        # temporary target defenses, before health clamps overkill.
        from scriptfall.game.combat.assassin import consume_mark
        event = consume_mark(event, attacker, skill, command, book)
    target.hp -= event.amount
    return event


def prepare_skill(skill, caster, book, powers=None, sets=None):
    """Pure cast preparation, shared by execution and observed previews.

    Target-dependent damage, refunds and future procs are deliberately excluded.
    """
    ranked_skill = skill
    if skill.id == 'patient_mark' and book.mechanics.mark is not None:
        raise CastRejected('one mark already active; wait for consumption or expiry')
    if skill.id == 'prepared_dart' and (book.mechanics.mark is None or
            book.mechanics.mark.owner_id != caster.id or book.mechanics.mark.preparation_remaining <= 1e-9):
        raise CastRejected('Prepared Dart requires an owned preparing Mark')
    if skill.id == 'berserk' and any(e.id == 'berserk' and e.remaining > 1e-9 for e in caster.effects):
        raise CastRejected('Berserk is active; benefit and drawback expire together')
    if skill.id == 'patient_mark':
        from scriptfall.game.combat.assassin import MARK_PREPARATION, MARK_WINDOW, MARK_BONUS
        skill = replace(skill, buff_duration=MARK_PREPARATION, slow_duration=MARK_WINDOW + book.mechanics.value(book, 'mark_window'), status_bonus=MARK_BONUS)
    if powers is not None:
        skill = powers.prepare(skill, caster)
    skill = book.mechanics.prepare(skill, book, caster)
    if book.talent_allocations:
        from scriptfall.game.talents import prepare
        skill = prepare(skill, book, caster, ranked_skill=ranked_skill)
    if sets is not None:
        skill = sets.prepare(skill, book.mechanics, caster)
    if skill.guard_duration or skill.zone_duration:
        # Attack speed has no global upper cap. Shorten defensive windows in
        # the shared preview/action preparation, never alter cooldown rules.
        limit = skill_cooldown(skill, caster) * .6
        skill = replace(skill, guard_duration=min(skill.guard_duration, limit),
                        zone_duration=min(skill.zone_duration, limit))
    return skill


def skill_cooldown(skill, caster):
    """Duration of a new cast; never recalculates an existing countdown."""
    duration = skill.cooldown * (1 - caster.stats.derived.cooldown_reduction) / caster.stats.derived.attack_speed
    if skill.id == 'berserk':
        from scriptfall.game.combat.barbarian import BERSERK_RECOVERY
        duration = max(duration, skill.buff_duration + BERSERK_RECOVERY)
    return duration


def cast_targets(skill, command, caster, enemies, *, summon_centers=(), prepare_placement=None, area_facts=None):
    """Resolve the same visible victims for automatic preflight and the committed cast."""
    if skill.id == 'lantern_concord':
        if command.target_id is not None or command.position is not None or command.direction is not None or command.target_self:
            raise CastRejected('Lantern Concord pulses from owned summons; no target required')
        centers = summon_centers
        if not centers:
            raise CastRejected('Lantern Concord requires living owned summons')
        # Iterate victims, not pulses: overlapping summon areas produce one hero hit.
        targets = tuple(enemy for enemy in enemies if enemy.hp > 0 and any(
            hypot(enemy.x - x, enemy.y - y) <= skill.area_of_effect for x, y in centers))
    else:
        targets = select_targets(skill, command, caster, enemies)
        if not skill.inner_radius_ratio:
            return targets
        if skill.targeting == Targeting.POSITION:
            if prepare_placement is None:
                raise CastRejected('ring requires map validation')
            prepare_placement(command.position)
            centers = (command.position,)
        else:
            centers = ((caster.x, caster.y),)
    if not targets:
        raise CastRejected('no visible enemy inside the effect area')
    if area_facts is not None:
        area_facts.update(area_centers=centers, area_radius=skill.area_of_effect,
                          inner_radius=skill.area_of_effect * skill.inner_radius_ratio)
    return targets


def cast_skill(command: CastSkill, caster: Entity, enemies: list[Entity],
               book: SkillBook, rng: Random, prepare_movement=None,
               powers: LegendaryEffects | None = None, basic_attack: bool = False, prepare_placement=None, sets=None, prepare_summon=None,
               summon_centers=(), area_facts=None) -> tuple[DamageEvent, ...]:
    if caster.hp <= 0:
        raise CastRejected('player is dead')
    if command.skill_id not in book.ranks and command.skill_id not in book.equipped_ids:
        raise CastRejected('unknown or unlearned skill')
    if command.skill_id not in book.equipped_ids and not (basic_attack and command.skill_id == book.skill_ids[0]):
        raise CastRejected('skill is not equipped')
    skill = SKILLS[command.skill_id] if basic_attack and command.skill_id not in book.equipped_ids else book.definition(command.skill_id)
    if skill.category == SkillCategory.PASSIVE:
        raise CastRejected('passive skills cannot be cast')
    if book.level < skill.unlock_level:
        raise CastRejected(f'{skill.name} requires level {skill.unlock_level}')
    if book.cooldowns.get(skill.id, 0) > 1e-9:
        raise CastRejected('skill on cooldown')
    skill = prepare_skill(skill, caster, book, powers, sets)
    if caster.stats.resource < skill.resource_cost:
        raise CastRejected('insufficient resource')
    targets = cast_targets(skill, command, caster, enemies, summon_centers=summon_centers,
                          prepare_placement=prepare_placement, area_facts=area_facts)
    if skill.extra_projectiles:
        targets = fork_targets(skill, command, caster, enemies, targets)
    if skill.id == 'prepared_dart' and command.target_id != book.mechanics.mark.target_id:
        raise CastRejected('Prepared Dart requires the preparing Mark target')
    movement = None
    if skill.movement_distance:
        if prepare_movement is None:
            raise CastRejected('movement skill requires map validation')
        movement = prepare_movement(skill, command, targets)
    if skill.trap_lifetime:
        if prepare_placement is None:
            raise CastRejected('trap requires map validation')
        prepare_placement(command.position)
        targets = ()
    summon = None
    if skill.summon_type or skill.id == 'directed_ward':
        if prepare_summon is None:
            raise CastRejected('summon requires owned map validation')
        summon = prepare_summon(skill)
    if skill.guard_duration and command.target_id is not None:
        target = next(e for e in enemies if e.id == command.target_id)
        if target.x == caster.x and target.y == caster.y:
            raise CastRejected('invalid direction')
        command = replace(command, target_id=None, direction=(target.x-caster.x, target.y-caster.y))
    poisoned = any(any(e.id == 'poison' for e in t.effects) for t in targets)
    burning_before = {t.id for t in targets if any(e.id == 'burn' and e.remaining > 1e-9 for e in t.effects)}
    poison_before = {t.id for t in targets if any(e.id == 'poison' and e.source == caster.id and e.remaining > 1e-9 for e in t.effects)} if 'poison_extension' in book.equipped_ids else set()
    talent_nodes = ()
    if book.talent_allocations:
        from scriptfall.game.talents import active_nodes
        talent_nodes = active_nodes(skill,book,caster)
    book.mechanics.talent_refund_remaining = skill.resource_cost * .75 if book.talent_allocations else None
    caster.stats.resource -= skill.resource_cost
    if any(pair[1] in book.equipped_ids for pair in F19_SKILLS.values()) and book.mechanics.conditional_efficiency(skill, book, caster):
        book.mechanics.fact('passive_triggered', 'passive_triggers', hook='conditional_efficiency', skill_id=skill.id, action_id=book.action_sequence + 1)
    if skill.resource_cost and any(book.definition(s).passive_hook == 'tag_efficiency' and
            book.definition(s).passive_tag in skill.tags for s in book.equipped_ids if s and book.level >= book.definition(s).unlock_level):
        book.mechanics.fact('passive_triggered', 'passive_triggers', hook='tag_efficiency', skill_id=skill.id)
    if book.mechanics.measure:
        book.mechanics.measure('resource_spent', skill.resource_cost)
    book.cooldowns[skill.id] = skill_cooldown(skill, caster)
    if summon:
        summon()
    if movement:
        movement()
    if skill.id == 'patient_mark':
        from scriptfall.game.combat.assassin import TargetMark
        book.mechanics.mark = TargetMark(caster.id, targets[0].id, skill.buff_duration, skill.slow_duration, skill.status_bonus, book.action_sequence + 1)
        book.mechanics.fact('mark_applied', 'marks_applied', preparation=skill.buff_duration, window=skill.slow_duration)
    if skill.buff_duration and skill.id not in ('patient_mark', 'directed_ward'):
        caster.effects[:] = [e for e in caster.effects if e.id != skill.id]
        caster.effects.append(StatusEffect(skill.id, skill.buff_duration, caster.id, skill.buff_duration, 1, skill.buff_modifiers))
    mark_before = book.mechanics.mark
    events = []
    for target in targets:
        if skill.damage == 0 and skill.damage_multiplier == 0:
            continue
        factor = book.mechanics.target_factor(target, enemies, book, skill, caster)
        for _ in range(skill.hits):
            if target.hp <= 0:
                break
            request = DamageRequest(caster.id, target.id, skill.damage_type,
                                    skill.damage * factor, skill.damage_multiplier * factor)
            events.append(apply_damage(request, caster, target, rng,
                book=book, skill=skill, command=command))
        book.mechanics.poison(target, caster, skill, caster.damage * skill.poison_multiplier)
        book.mechanics.burn(target, caster, skill, caster.damage * skill.burn_multiplier)
        if skill.slow_duration and target.hp > 0:
            # Refresh this effect rather than multiplying slows indefinitely.
            target.effects[:] = [e for e in target.effects if e.id != 'frost_slow']
            target.effects.append(StatusEffect('frost_slow', skill.slow_duration, caster.id,
                                               skill.slow_duration, skill.slow_multiplier))
    book.action_sequence += 1
    if book.talent_allocations:
        from scriptfall.game.talents import committed
        committed(skill, book, caster, talent_nodes, events)
    book.mechanics.after_cast(command, skill, caster, targets, events, book, poisoned, action_id=book.action_sequence)
    if any(pair[1] in book.equipped_ids for pair in F19_SKILLS.values()):
        book.mechanics.expansion_outcome(skill, caster, targets, events, book, burning_before, poison_before)
    if sets is not None:
        sets.after_cast(skill, caster, events, book.mechanics, burning_before)
        sets.committed(skill, caster, events, book, mark_before is not None and book.mechanics.mark is None)
    if powers is not None:
        for request in powers.after_cast(command, skill, caster, targets, enemies):
            target = next(e for e in enemies if e.id == request.target_id)
            if target.hp > 0:
                events.append(apply_damage(request, caster, target, rng))
        powers.on_kills(skill, targets, book)
        if mark_before is not None and book.mechanics.mark is None:
            from scriptfall.game.items.powers import PowerHook
            for power_id in powers.trigger(PowerHook.MARK_PRIME, caster) or ():
                book.mechanics.fact('legendary_triggered', 'legendary_activations',
                                    power_id=power_id, action_id=book.action_sequence)
    book.mechanics.talent_refund_remaining = None
    return tuple(events)


def heal(target: Entity, amount: float) -> float:
    """Healing uses the same clamped vitals ownership as damage."""
    if target.hp <= 0:
        return 0
    before = target.hp
    target.hp += max(0, amount)
    return target.hp - before
