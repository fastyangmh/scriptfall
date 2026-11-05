"""Transient friendly actors with explicit combat and order hooks.

Summons have no inventory, persistence or independent fog discovery.
"""
from dataclasses import dataclass
from math import hypot
from scriptfall.game.models import Entity
from scriptfall.game.stats import Stats, CharacterStats, calculate_stats
from scriptfall.game.skills import SKILLS, DamageType
from scriptfall.game.commands import FocusMinions
from scriptfall.game.combat.targeting import CastRejected
from scriptfall.game.combat.actions import apply_damage
from scriptfall.game.combat.damage import DamageRequest
from scriptfall.game.combat.effects import advance_effects

TOTAL_CAP, TYPE_CAP = 3, 2


@dataclass(frozen=True)
class MinionView:
    id: int
    type: str
    owner_id: str
    source_skill: str
    hp: float
    max_hp: float
    position: tuple[float, float] | None
    state: str
    target_id: int | None
    order: str


@dataclass
class OwnedMinion:
    actor: Entity
    type: str
    owner_id: str
    owner: Entity
    source_skill: str
    lifetime: tuple
    state: str = 'follow'
    target_id: int | None = None
    plan_remaining: float = 0
    goal: tuple | None = None
    signature: Stats | None = None
    attack_sequence: int = 0
    legendary_sequence: int = 0


class Minions:
    def __init__(self):
        self.owned: list[OwnedMinion] = []
        self.order, self.focus = 'follow', None
        self._next_id = -100
        self._owner_signature = None
        self._owner_stats = None
        self.stat_refreshes = self.plans = 0

    @staticmethod
    def lifetime(game):
        return id(game.world.terrain), game.world.kind, game.world.run

    def clear(self, game):
        for m in self.owned:
            game.navigator.clear(m.actor.id)
        self.owned.clear()
        self.order, self.focus = 'follow', None

    def _eligible(self, game, m):
        return (m.owner is game.player and m.owner_id == game.character_id and game.player.hp > 0
                and m.actor.hp > 0 and m.lifetime == self.lifetime(game)
                and m.source_skill in game.skills.equipped_ids and game.skills.level >= SKILLS[m.source_skill].unlock_level)

    def pulse_centers(self, game):
        """Pure query: a rejected command must not reconcile or mutate the roster."""
        return tuple((m.actor.x, m.actor.y) for m in self.owned if self._eligible(game, m))

    def reconcile(self, game):
        for m in tuple(self.owned):
            if not self._eligible(game, m):
                self.owned.remove(m)
                game.navigator.clear(m.actor.id)
        guards = {m.actor.id for m in self.owned if m.type == 'guard'}
        for enemy in game.enemies:
            enemy.effects[:] = [e for e in enemy.effects if e.id != 'concord_guard' or e.source in guards]
        if not self.owned:
            self.order, self.focus = 'follow', None

    def owner_stats(self, game):
        s = game.player.stats
        # Explicitly exclude temporary effects and combat procs.
        # Equipment's ordinary stats remain inherited; no combat hook runs here.
        signature = (s.base, s.primary, s.modifiers, s.level_modifiers, s.equipment_modifiers,
                     s.allocation_modifiers, s.paragon_modifiers)
        if signature != self._owner_signature:
            self._owner_signature = signature
            self._owner_stats = calculate_stats(s.base, s.primary, s.modifiers + s.level_modifiers +
                s.equipment_modifiers + s.allocation_modifiers + s.paragon_modifiers)
        return self._owner_stats

    def stats(self, game, type, source):
        owner = self.owner_stats(game)
        power = game.skills.definition(source).summon_power
        def passive(hook):
            return sum(game.skills.definition(s).passive_value for s in game.skills.equipped_ids if s
                       and game.skills.level >= SKILLS[s].unlock_level and SKILLS[s].passive_hook == hook)
        guard = type == 'guard'
        return Stats(max_health=((45 if guard else 28) + owner.max_health * (.45 if guard else .25))
                         * power * (1 + passive('minion_health'))
                         * (1 + sum(b.value for b in game.sets.active if b.hook == 'minion_health')),
                     attack_power=((3 if guard else 4) + owner.attack_power * (.45 if guard else .55))
                         * power * (1 + passive('minion_damage')),
                     armor=(6 if guard else 2) + owner.armor * (.35 if guard else .15),
                     movement_speed=90, attack_speed=.9 if guard else .75,
                     critical_chance=0, max_resource=0)

    def refresh(self, game, m):
        stats = self.stats(game, m.type, m.source_skill)
        if stats != m.signature:
            m.signature = stats
            m.actor.stats.base = stats
            m.actor.stats.recalculate(())  # clamps existing HP, never heals
            self.stat_refreshes += 1

    def prepare(self, game, skill):
        if skill.id != 'directed_ward':
            self.reconcile(game)
        return self.plan(game, skill)

    def plan(self, game, skill):
        """Validate placement and return the deferred action without committing a summon."""
        if skill.id == 'directed_ward':
            # Validate without mutation: rejected commands are atomic.
            recipients = tuple(m for m in self.owned if self._eligible(game, m))
            if game.class_definition.id != 'summoner' or not recipients:
                raise CastRejected('Directed Ward requires existing living owned summons')
            def command():
                from scriptfall.game.combat.effects import StatusEffect
                for m in recipients:
                    m.actor.effects[:] = [e for e in m.actor.effects if e.id != skill.id]
                    m.actor.effects.append(StatusEffect(skill.id, skill.buff_duration, game.player.id,
                        skill.buff_duration, 1, skill.buff_modifiers))
                    m.actor.stats.set_effect_modifiers(tuple(mod for e in m.actor.effects for mod in e.stat_modifiers))
                game.skills.mechanics.fact('minion_ward', recipients=tuple(m.actor.id for m in recipients), duration=skill.buff_duration)
            return command
        if game.class_definition.id != 'summoner' or game.player.hp <= 0:
            raise CastRejected('summoning requires a living Summoner')
        if len(self.owned) >= TOTAL_CAP:
            raise CastRejected('summon cap reached (3 total)')
        if sum(m.type == skill.summon_type for m in self.owned) >= TYPE_CAP:
            raise CastRejected('summon type cap reached (2)')
        position = None
        actors = (game.player, *game.enemies, *(m.actor for m in self.owned))
        for dx, dy in ((16, 0), (0, 16), (-16, 0), (0, -16), (16, 16), (-16, 16), (-16, -16), (16, -16)):
            p = game.player.x + dx, game.player.y + dy
            try:
                game._validate_skill_placement(p)
            except CastRejected:
                continue
            if any(a.hp > 0 and hypot(a.x - p[0], a.y - p[1]) < 14 for a in actors):
                continue
            if any(o.kind == 'npc' and hypot(o.position[0]-p[0], o.position[1]-p[1]) < 14
                   for o in game.world.object_views()):
                continue
            position = p
            break
        if position is None:
            raise CastRejected('no legal unoccupied summon position')
        stats = self.stats(game, skill.summon_type, skill.id)
        def spawn():
            self._next_id -= 1
            actor = Entity(self._next_id, skill.name, *position, CharacterStats(stats),
                           reach=18 if skill.summon_type == 'guard' else 90,
                           damage_type=DamageType.PHYSICAL if skill.summon_type == 'guard' else DamageType.LIGHTNING)
            self.owned.append(OwnedMinion(actor, skill.summon_type, game.character_id, game.player,
                skill.id, self.lifetime(game), signature=stats))
            game.emit('minion_summoned', 0, actor.id, minion_type=skill.summon_type, source_skill=skill.id, position=position)
        return spawn

    def directive(self, game, command):
        self.reconcile(game)
        try:
            if game.class_definition.id != 'summoner' or game.player.hp <= 0 or not self.owned:
                raise ValueError('orders require a living Summoner with active minions')
            if isinstance(command, FocusMinions):
                if not any(e.id == command.target_id for e in game._visible_enemies()):
                    raise ValueError('focus requires an eligible visible enemy')
                self.order, self.focus = 'focus', command.target_id
            else:
                self.order, self.focus = 'regroup', None
            for m in self.owned:
                m.target_id, m.goal, m.plan_remaining = None, None, 0
                game.navigator.clear(m.actor.id)
            if self.order == 'focus':
                game.sets.focus(game)
            if self.order == 'regroup':
                game.powers.regroup(game)
            mechanics = game.skills.mechanics
            if ('summoner.commander.command_window' in dict(game.talents.allocations)
                    and mechanics.talent_command_cooldown <= 1e-9):
                mechanics.talent_command_remaining = 3
                mechanics.talent_command_cooldown = 6
            game.emit('minion_order', 0, self.focus, order=self.order)
        except ValueError as error:
            game.logs.append('[Minions] rejected: ' + str(error))
            game.emit('minion_order_rejected', 0, message=str(error))

    def views(self, game, *, visible_enemy_ids=None):
        if not self.owned:
            return ()
        visible = ({e.id for e in game._visible_enemies()}
                   if visible_enemy_ids is None else visible_enemy_ids)
        return tuple(MinionView(m.actor.id, m.type, m.owner_id, m.source_skill, m.actor.hp,
                     m.actor.max_hp, (m.actor.x, m.actor.y) if game._can_observe((m.actor.x, m.actor.y)) else None,
                     m.state, m.target_id if m.target_id in visible else None, self.order) for m in self.owned)

    def move(self, game, actor, dx, dy, dt):
        before = actor.x, actor.y
        game._move(actor, dx, dy, dt)
        others = (game.player, *game.enemies, *(m.actor for m in self.owned if m.actor is not actor))
        # Existing terrain stepping, plus small actor separation. Allow escape
        # from an overlap caused by another actor walking into this minion.
        if any(a.hp > 0 and actor.distance(a) < 7 and
               actor.distance(a) < hypot(before[0]-a.x, before[1]-a.y) for a in others):
            actor.x, actor.y = before

    def update(self, game, dt):
        self.reconcile(game)
        if not self.owned:
            return
        visible = game._visible_enemies()
        if self.focus is not None and not any(e.id == self.focus for e in visible):
            self.order, self.focus = 'follow', None
        active_ids = {'power:' + p.id for p in game.powers.active}
        for m in tuple(self.owned):
            m.actor.effects[:] = [e for e in m.actor.effects if not e.id.startswith('power:') or e.id in active_ids]
            self.refresh(game, m)
            a = m.actor
            for request in advance_effects(a, dt):
                attacker = next((e for e in game.enemies if e.id == request.source_id), game.player)
                game._record_damage(apply_damage(request, attacker, a, game.rng))
            if a.hp <= 0:
                continue
            modifiers = tuple(mod for effect in a.effects for mod in effect.stat_modifiers)
            if modifiers != a.stats.effect_modifiers:
                a.stats.set_effect_modifiers(modifiers)
            a.cooldown = max(0, a.cooldown - dt)
            m.plan_remaining -= dt
            if m.plan_remaining <= 0:
                self.plans += 1
                m.plan_remaining = .25
                targets = [] if self.order == 'regroup' else [e for e in visible if e.hp > 0 and a.distance(e) <= 150
                    and game.player.distance(e) <= 150 and (self.focus is None or e.id == self.focus)]
                target = min(targets, key=lambda e: (a.distance(e), e.id), default=None)
                m.target_id = target.id if target else None
                m.goal = (target.x, target.y) if target else (game.player.x, game.player.y)
                game.navigator.clear(a.id) if m.state == 'idle' else None
            target = next((e for e in visible if e.id == m.target_id and e.hp > 0), None)
            terrain = game.world.terrain
            clear = target is not None and (terrain is None or terrain.line_clear(
                terrain.cell(a.x, a.y), terrain.cell(target.x, target.y), game.world.closed_doors))
            if target and a.distance(target) <= a.reach and clear and self.order != 'regroup':
                m.state = 'engage'
                if a.cooldown <= 1e-9:
                    a.cooldown = 1 / a.stats.derived.attack_speed
                    m.attack_sequence += 1
                    event = apply_damage(DamageRequest(a.id, target.id, a.damage_type, 0, 1), a, target, game.rng)
                    game.powers.minion_hit(game, m, target, event)
                    game._record_damage(event)
            elif m.goal and (target is not None or a.distance(game.player) > 28):
                m.state = 'regroup' if self.order == 'regroup' else 'follow'
                # Failed searches retry only on the planning interval.
                if a.id in game.navigator.routes or m.plan_remaining == .25:
                    if not game.navigator.advance(a, m.goal, dt, game.world, lambda a, x, y, step: self.move(game, a, x, y, step), player=True, chase=True):
                        m.state = 'idle'
            else:
                m.state = 'idle'
