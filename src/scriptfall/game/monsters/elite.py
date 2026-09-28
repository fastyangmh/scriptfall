"""On-hit elite behavior uses ordinary damage, healing and refreshable effects."""
from scriptfall.game.combat.actions import heal
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.monsters.definitions import ELITE_DEFINITIONS
from scriptfall.game.skills import DamageType


def on_hit(game, enemy, event) -> None:
    for id in enemy.elite_modifiers:
        modifier = ELITE_DEFINITIONS[id]
        if modifier.life_steal:
            heal(enemy, event.amount * modifier.life_steal)
        if modifier.bonus_fire and game.player.hp > 0:
            game.enemy_damage(enemy, DamageType.FIRE, modifier.bonus_fire)
        if modifier.slow_duration and game.player.hp > 0:
            game.player.effects[:] = [e for e in game.player.effects if e.id != 'elite_frozen']
            source = enemy.id if game.world.visible((game.player.x, game.player.y), (enemy.x, enemy.y)) else 'unseen'
            game.player.effects.append(StatusEffect('elite_frozen', modifier.slow_duration,
                source, modifier.slow_duration, modifier.slow_multiplier))
