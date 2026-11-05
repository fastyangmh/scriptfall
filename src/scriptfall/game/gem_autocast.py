"""Choose at most one legal board cast per automatic decision, without spending or rolling RNG."""
from scriptfall.game.commands import CastSkill
from scriptfall.game.geometry import ring_aim_points
from scriptfall.game.combat.actions import cast_targets, prepare_skill
from scriptfall.game.combat.targeting import CastRejected
from scriptfall.game.skills import SkillCategory, Targeting


def _aims(skill, enemies, game):
    caster, book = game.player, game.skills
    if skill.targeting == Targeting.SELF:
        yield CastSkill(skill.id, target_self=True)
    elif skill.targeting == Targeting.AROUND_PLAYER:
        yield CastSkill(skill.id)
    else:
        for enemy in enemies:
            if skill.id == 'prepared_dart' and enemy.id != book.mechanics.mark.target_id:
                continue
            if skill.targeting == Targeting.POSITION:
                if skill.inner_radius_ratio:
                    terrain = game.world.terrain
                    for center in ring_aim_points((caster.x, caster.y), (enemy.x, enemy.y), skill.range,
                                                  skill.area_of_effect, skill.inner_radius_ratio,
                                                  terrain.tile_size if terrain else None):
                        yield CastSkill(skill.id, position=center)
                else:
                    yield CastSkill(skill.id, position=(enemy.x, enemy.y))
            else:
                yield CastSkill(skill.id, target_id=enemy.id)


def _legal_aim(game, skill, command, enemies):
    try:
        centers = game.minions.pulse_centers(game) if skill.id == 'lantern_concord' else ()
        victims = cast_targets(skill, command, game.player, enemies, summon_centers=centers,
                               prepare_placement=game._validate_skill_placement)
        if not victims and (skill.damage or skill.damage_multiplier) and not skill.trap_lifetime:
            return False
        if skill.trap_lifetime:
            game._validate_skill_placement(command.position)
        if skill.movement_distance:
            game._prepare_skill_movement(skill, command, victims)
        if skill.summon_type or skill.id == 'directed_ward':
            game.minions.plan(game, skill)
    except CastRejected:
        return False
    return True


def auto_cast_command(game):
    """Row-major gems take priority; ties among visible targets break by stable entity ID."""
    book = game.skills
    if not book.board.auto_cast or game.halted or game.player.hp <= 0 or game.world.kind == 'town':
        return None
    enemies = sorted(game._visible_enemies(), key=lambda enemy: (game.player.distance(enemy), enemy.id))
    if not enemies:
        return None
    for skill_id in book.equipped_ids:
        definition = book.definition(skill_id)
        if (definition.category == SkillCategory.PASSIVE or book.level < definition.unlock_level
                or book.cooldowns.get(skill_id, 0) > 1e-9):
            continue
        try:
            skill = prepare_skill(definition, game.player, book, game.powers, game.sets)
        except CastRejected:
            continue
        if game.player.stats.resource < skill.resource_cost:
            continue
        for command in _aims(skill, enemies, game):
            if _legal_aim(game, skill, command, enemies):
                return command
    return None
