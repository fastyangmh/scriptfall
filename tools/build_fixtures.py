"""Fifteen declared fixtures; public strategies and ordinary generated equipment."""
from dataclasses import dataclass, replace
from pathlib import Path
import scriptfall
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.game.commands import UpgradeSkill
from scriptfall.persistence.mappers import restore
from tools.balance_report import benchmark_state

@dataclass(frozen=True)
class BuildFixture:
    class_id: str
    slots: tuple[str, ...]
    ranks: tuple[int, ...]
    power: str
    mechanic: str
    scenario: str
    equipment: str = 'benchmark_state: level 37, per-slot seeds 100..108'

    def script(self, name):
        return Path('scripts/examples') / (name + '.py')

BUILDS = {
    'warrior_whirlwind': BuildFixture('warrior', ('cleave', 'whirlwind', 'battle_reserves', 'sweeping_discipline'), (3, 5, 3, 3), 'whirlwind_echo', 'Rage generation and area spending', 'group'),
    'warrior_burst': BuildFixture('warrior', ('cleave', 'heavy_strike', 'rally', 'battle_reserves'), (3, 5, 3, 3), 'rallied_impact', 'Rally window before heavy impact', 'group'),
    'warrior_defensive': BuildFixture('warrior', ('slash', 'bulwark', 'retaliatory_guard', 'iron_skin'), (3, 5, 3, 3), 'iron_fortress', 'Armor window and visible-attacker retaliation', 'reactive'),
    'ranger_crit': BuildFixture('ranger', ('basic_shot', 'aimed_shot', 'keen_eye', 'lone_marksman'), (3, 5, 3, 3), 'splitting_arrows', 'Isolated priority targets and burst', 'single'),
    'ranger_aoe': BuildFixture('ranger', ('basic_shot', 'multishot', 'piercing_shot', 'efficient_volley'), (3, 5, 3, 3), 'endless_volley', 'Narrow corridor multihit versus wide volley', 'group'),
    'ranger_mobility': BuildFixture('ranger', ('basic_shot', 'binding_arrow', 'reposition', 'skirmisher'), (3, 5, 3, 3), 'moving_sights', 'Slow, reposition, then attack in a primed window', 'group'),
    'mage_fire': BuildFixture('mage', ('fireball', 'flame_wave', 'burning_soul', 'elemental_exposure'), (3, 5, 3, 3), 'lasting_embers', 'Maintain burn on visible groups', 'group'),
    'mage_frost': BuildFixture('mage', ('fireball', 'frost_nova', 'ice_lance', 'elemental_exposure'), (3, 5, 3, 3), 'frozen_heart', 'Establish slow before Ice Lance payoff', 'group'),
    'mage_lightning': BuildFixture('mage', ('arcane_pulse', 'lightning_orb', 'chain_lightning', 'storm_discipline'), (3, 5, 3, 3), 'chain_reaction', 'Close-range Mana generation and multi-target chains', 'group'),
    'rogue_crit': BuildFixture('rogue', ('crippling_cut', 'finisher', 'shadowstep', 'deadly_precision'), (3, 5, 3, 3), 'assassins_edge', 'Generate Combo, approach priority victim, spend', 'single'),
    'rogue_poison': BuildFixture('rogue', ('poison_blade', 'venom_burst', 'venom_mastery', 'toxic_momentum'), (3, 5, 3, 3), 'lingering_venom', 'Maintain poison and spend Combo to spread it', 'group'),
    'rogue_trap': BuildFixture('rogue', ('poison_trap', 'crippling_cut', 'venom_burst', 'prepared_traps'), (3, 5, 3, 3), 'prepared_ambush', 'Prepare a trap, control approach, spread poison', 'group'),
    'martial_flurry': BuildFixture('martial_artist', ('jab', 'palm_strike', 'flurry', 'thousand_hands'), (3, 5, 3, 3), 'flowing_fists', 'Alternate generators, sustain Flow, spend multihits', 'single'),
    'martial_counter': BuildFixture('martial_artist', ('jab', 'counter', 'palm_strike', 'patient_guard'), (3, 5, 3, 3), 'counter_rhythm', 'Watch nearby threats, arm Counter, restore Spirit on success', 'reactive'),
    'martial_spirit': BuildFixture('martial_artist', ('jab', 'palm_strike', 'spirit_burst', 'centering'), (3, 5, 3, 3), 'centered_force', 'Build Flow, center for Spirit, consume Flow burst', 'group'),
}

def prepare(name):
    fixture = BUILDS[name]
    state = benchmark_state(fixture.class_id, fixture.power)
    game = restore(state)
    scriptfall.bind(game)
    runtime = ScriptRuntime(fixture.script(name), game.logs.append)
    runtime.update()
    game.tick()
    assert tuple(game.skills.slots) == fixture.slots, tuple(game.logs)
    for skill, rank in zip(fixture.slots, fixture.ranks):
        for _ in range(rank - game.skills.ranks[skill]):
            game.commands.submit(UpgradeSkill(skill))
        game.tick()
    game.skills.validate_build()
    state = replace(state, skill_points=game.skills.skill_points,
                    skill_ranks=tuple(sorted(game.skills.ranks.items())), skill_slots=tuple(game.skills.slots), gem_board=game.skills.board)
    return game, runtime, state
