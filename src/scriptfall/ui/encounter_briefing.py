"""Static tactical guidance; never reads undiscovered actors or predicts rolls."""
from scriptfall.game.dungeon.themes import DUNGEON_THEMES
from scriptfall.game.monsters.definitions import MONSTERS

ROLE_ADVICE = {
    'bone_skirmisher': 'Mobile ranged enemy: close the gap after its reposition, keeping an exit route.',
    'ossuary_brute': 'Heavy melee enemy: leave the slam area during its windup, then use its recovery.',
    'cinder_hexer': 'Area-denial caster: move out of marked ground before committing another attack.',
    'crypt_keeper': 'Support enemy: separate protected allies or focus the Keeper to remove its cover.',
    'crypt_mauler': 'Melee slam: leave its marked reach during preparation; attack after it resolves.',
    'ember_cantor': 'Support caster: its chant hastens nearby allies. Separate the pack or focus the caster.',
    'grave_warden': 'Melee boss with summons: manage the adds and save room to dodge its phase-two strike.',
    'ash_tyrant': 'Ranged fire boss: leave blast markers and reacquire its position after it repositions.',
}
THEME_ADVICE = {
    'ashen_catacombs': 'Mixed melee and ranged packs. Use doorways to separate threats before advancing.',
    'infernal_crypt': 'Fast melee enemies and elemental casters. Keep moving when ground warnings appear.',
    'winding_ossuary': 'More compact rooms and fewer loops. Watch doorways and avoid retreating into unexplored space.',
    'ember_halls': 'Larger rooms and more connecting routes. Use the extra space to flank ranged and support enemies.',
}


def enemy_advice(monster_id):
    """Public rules only; safe for a selected visible actor or static briefing."""
    definition = MONSTERS.get(monster_id)
    if definition is None:
        return ()
    if monster_id in ROLE_ADVICE:
        return (ROLE_ADVICE[monster_id],)
    if definition.reposition_period:
        return ('Repositioning enemy: reacquire its position before committing a skill.',)
    if definition.ranged:
        return ('Ranged enemy: use cover or close the distance; avoid standing between multiple firing lanes.',)
    return ('Melee enemy: keep space to retreat and avoid being surrounded.',)


def expedition_briefing(theme_id):
    theme = DUNGEON_THEMES.get(theme_id)
    if theme is None:
        return ()
    boss = MONSTERS[theme.boss_id]
    return (theme.name + ' / unlock level ' + str(theme.unlock_level),
            THEME_ADVICE[theme.id], 'Boss: ' + boss.name, *enemy_advice(boss.id),
            'Finish the generated objective, then use the active exit to complete the run.',
            'Optional events add risk. Read their choice before accepting; the event panel remains live.')
