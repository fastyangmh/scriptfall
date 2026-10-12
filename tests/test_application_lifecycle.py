"""Application reconstruction preserves transactional ownership and encounter cleanup."""
from dataclasses import replace
from random import Random

import pytest
from sqlalchemy import event
from sqlalchemy.exc import SQLAlchemyError

from scriptfall.application import Application
from scriptfall.game.commands import (
    AllocateAttribute, AllocateParagon, AllocateTalent, CastSkill, DepositItem,
    EnterDungeon, Move, SaveBuildPreset, SellItem, UpgradeSkill,
)
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.paragon import XP_TABLE as PARAGON_XP_TABLE
from scriptfall.game.progression import XP_TABLE
from scriptfall.game.town import NPCS
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.database import Database
from scriptfall.persistence.mappers import logical_snapshot
from scriptfall.persistence.repositories import SaveRepository


TRANSACTIONS = (
    ('economy', 'item_sold', 'economy_rejected'),
    ('talents', 'talents_changed', 'talents_rejected'),
    ('attributes', 'attributes_changed', 'attributes_rejected'),
    ('paragon', 'paragon_changed', 'paragon_rejected'),
    ('presets', 'preset_changed', 'preset_rejected'),
    ('skills', 'build_changed', 'build_rejected'),
    ('stash', 'item_deposited', 'stash_rejected'),
)


def read_state(app):
    database = Database(app.database.path, log=lambda _: None)
    try:
        return SaveRepository(database).load(app.state.character_id)
    finally:
        database.close()


def transaction_command(game, domain):
    if domain in ('economy', 'stash'):
        service = 'merchant' if domain == 'economy' else 'stash'
        game.player.x, game.player.y = NPCS['town:' + service].position
        item = game.items.inventory.items()[0]
        return (SellItem(item.id, game.economy.sequence) if domain == 'economy'
                else DepositItem(item.id, game.character_id))
    return {
        'talents': AllocateTalent('warrior.juggernaut.stout_frame'),
        'attributes': AllocateAttribute('strength'),
        'paragon': AllocateParagon('armor'),
        'presets': SaveBuildPreset('Current character'),
        'skills': UpgradeSkill('slash'),
    }[domain]


@pytest.fixture(params=('new', 'restarted', 'reopened'))
def app(request, tmp_path):
    result = Application.open(tmp_path / 'lifecycle.db', log=lambda _: None)
    game = result.simulation
    game.grant_xp(sum(XP_TABLE) + PARAGON_XP_TABLE[0], 'initialized lifecycle fixture')
    game.items.inventory.add(generate_item('iron_sword', Rarity.RARE, 10, Random(7)))
    preferences = replace(result.preferences, auto_loot=True,
                          loot_show_common=False, loot_auto_rare=True)
    result.set_preferences(presentation=preferences)
    assert not result.pending_save
    if request.param == 'restarted':
        for _ in range(2):
            previous = result.simulation
            result.restart()
            assert result.simulation is not previous
    elif request.param == 'reopened':
        identity = result.state.character_id
        result.database.close()
        result = Application.open(tmp_path / 'lifecycle.db', character_id=identity,
                                  log=lambda _: None)
    try:
        yield result
    finally:
        # A close-time save must not hide missing transaction callbacks.
        result.database.close()


@pytest.mark.parametrize('domain,accepted,rejected', TRANSACTIONS,
                         ids=[row[0] for row in TRANSACTIONS])
def test_management_commits_the_current_simulation_without_another_tick(app, domain, accepted, rejected):
    game = app.simulation
    before = logical_snapshot(read_state(app))
    game._command(transaction_command(game, domain))
    after = logical_snapshot(read_state(app))
    assert after != before
    assert after == logical_snapshot(app.capture())
    assert game.events.views()[-1].type == accepted
    assert not app.pending_save
    assert game.ticks == 0
    assert game.auto_loot_enabled and game.auto_loot_policy.rare
    assert not game.loot_filter.common


@pytest.mark.parametrize('domain,accepted,rejected', TRANSACTIONS,
                         ids=[row[0] for row in TRANSACTIONS])
def test_transaction_failure_rolls_back_without_queuing_a_provisional_save(app, domain, accepted, rejected):
    game = app.simulation
    before = logical_snapshot(read_state(app))
    command = transaction_command(game, domain)
    vitals = game.player.hp, game.player.stats.resource
    attempts = []

    def fail(connection):
        attempts.append('commit')
        raise SQLAlchemyError('injected lifecycle transaction failure')

    event.listen(app.database.engine, 'commit', fail)
    try:
        game._command(command)
        assert attempts == ['commit']
        assert game.events.views()[-1].type == rejected
        assert logical_snapshot(app.capture()) == before
        assert logical_snapshot(read_state(app)) == before
        assert (game.player.hp, game.player.stats.resource) == vitals
        assert not app.pending_save and not app.invalidated
        app.flush_management()
        assert attempts == ['commit']
    finally:
        event.remove(app.database.engine, 'commit', fail)
    game._command(command)
    assert game.events.views()[-1].type == accepted
    assert logical_snapshot(read_state(app)) == logical_snapshot(app.capture())
    assert logical_snapshot(read_state(app)) != before


def active_encounter(app):
    game = app.simulation
    game._command(EnterDungeon(seed=2))
    assert game.world.kind == 'dungeon' and game.world.objective is not None
    game._command(CastSkill('summon_guard'))
    assert len(game.minions.owned) == 1
    game.evade.consume()
    game.commands.submit(Move(1, 0))
    assert app.save()
    return game


def test_failed_restart_preserves_encounter_and_success_discards_old_references(tmp_path):
    app = Application.open(tmp_path / 'restart.db', class_id='summoner', log=lambda _: None)
    try:
        game = active_encounter(app)
        objective = game.world.objective
        minion = game.minions.owned[0]

        def fail(connection):
            raise SQLAlchemyError('injected restart commit failure')

        event.listen(app.database.engine, 'commit', fail)
        try:
            with pytest.raises(PersistenceError, match='Cannot restart: save failed'):
                app.restart()
        finally:
            event.remove(app.database.engine, 'commit', fail)
        assert app.simulation is game
        assert game.evade.active and game.minions.owned == [minion]
        assert game.world.objective is objective and game.commands.pending()
        assert app.pending_save
        app.restart()
        assert app.simulation is not game and app.simulation.world.kind == 'town'
        assert not game.evade.active and not game.minions.owned
        assert game.world.objective is None and not game.commands.pending()
        assert not app.simulation.minions.owned and not app.simulation.evade.active
        assert logical_snapshot(read_state(app)) == logical_snapshot(app.capture())
        assert not app.pending_save
    finally:
        app.database.close()


@pytest.mark.parametrize('save_failure', (False, True))
def test_close_discards_retained_encounter_even_when_save_fails(tmp_path, save_failure):
    app = Application.open(tmp_path / 'close.db', class_id='summoner', log=lambda _: None)
    game = active_encounter(app)
    before = logical_snapshot(read_state(app))

    def fail(connection):
        raise SQLAlchemyError('injected close commit failure')

    if save_failure:
        event.listen(app.database.engine, 'commit', fail)
    try:
        assert app.close() is not save_failure
    finally:
        if save_failure:
            event.remove(app.database.engine, 'commit', fail)
        app.database.close()
    assert app.simulation is game
    assert not game.evade.active and not game.minions.owned
    assert game.world.objective is None and not game.commands.pending()
    assert logical_snapshot(read_state(app)) == before
