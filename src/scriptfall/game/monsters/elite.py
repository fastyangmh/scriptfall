"""On-hit elite behavior uses ordinary damage, healing and refreshable effects."""
from scriptfall.game.combat.actions import heal
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.monsters.definitions import ELITE_DEFINITIONS
from scriptfall.game.skills import DamageType


def on_hit(game, enemy, event, target=None) -> None:
    # A direct hit may synchronously trigger Counter/retaliation and kill the
    # attacker. Its remaining affix procs cannot act after death cleanup.
    if event.dodged:
        return
    target = game.player if target is None else target
    for id in enemy.elite_modifiers:
        if enemy.hp <= 0:
            break
        modifier = ELITE_DEFINITIONS[id]
        if modifier.life_steal:
            heal(enemy, event.amount * modifier.life_steal)
        if modifier.bonus_fire and target.hp > 0:
            game.enemy_damage(enemy, DamageType.FIRE, modifier.bonus_fire, target=target)
        if modifier.slow_duration and target.hp > 0:
            target.effects[:] = [e for e in target.effects if e.id != 'elite_frozen']
            source = enemy.id if game.world.visible((game.player.x, game.player.y), (enemy.x, enemy.y)) else 'unseen'
            target.effects.append(StatusEffect('elite_frozen', modifier.slow_duration,
                source, modifier.slow_duration, modifier.slow_multiplier))
