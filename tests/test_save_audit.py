"""Historical audit must migrate copies without changing owned source artifacts."""
from hashlib import sha256
from random import Random

import pytest

from scriptfall.application import Application
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.persistence import migrations
from tools.save_audit import copied_audit


@pytest.mark.parametrize('version', (9, 10, 11))
def test_audit_preserves_source_across_reordered_migration_columns(tmp_path, monkeypatch, version):
    path = tmp_path / 'save.db'
    app = Application.open(path, new=True, class_id='rogue', log=lambda _: None)
    app.simulation.items.inventory.add(generate_item('iron_sword', Rarity.RARE, 37, Random(14)))
    assert app.close()
    from tools.historical_save_fixture import historical_fixture
    historical_fixture(path, version)
    script = tmp_path / 'scripts' / 'custom.py'
    script.parent.mkdir()
    original_script = b'# custom Unicode and CRLF: \xe7\xad\x96\xe7\x95\xa5\r\ndef update():\r\n    pass\r\n'
    script.write_bytes(original_script)
    original_database = sha256(path.read_bytes()).hexdigest()
    result = copied_audit(path)
    assert result['source_schema'] == version
    assert result['result_schema'] == migrations.CURRENT_VERSION
    assert result['all_original_named_fields_preserved']
    assert result['characters'] == [{'class_id': 'rogue', 'level': 1, 'build_preserved': True}]
    assert sha256(path.read_bytes()).hexdigest() == original_database
    assert script.read_bytes() == original_script


@pytest.mark.parametrize('version', (5, 16, migrations.CURRENT_VERSION))
@pytest.mark.parametrize('legacy_layout', (False, True))
def test_audit_checks_scripts_in_current_and_legacy_installations(tmp_path, version, legacy_layout):
    path = tmp_path / ('saves/scriptfall.db' if legacy_layout else 'scriptfall.db')
    app = Application.open(path, new=True, log=lambda _: None)
    assert app.close()
    if version != migrations.CURRENT_VERSION:
        from tools.historical_save_fixture import historical_fixture
        historical_fixture(path, version)
    for name in ('player.py', 'character/player.py'):
        script = tmp_path / 'scripts' / name
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_bytes(b'# original strategy\r\ndef update(): pass\r\n')
    original_database = path.read_bytes()
    result = copied_audit(path)
    assert result['scripts_checked'] == 2
    assert result['source_scripts_preserved']
    assert path.read_bytes() == original_database


@pytest.mark.parametrize('version', (5, 16, migrations.CURRENT_VERSION))
def test_audit_detects_changed_legacy_script(tmp_path, monkeypatch, version):
    from scriptfall.persistence.repositories import SaveRepository
    path = tmp_path / 'saves/scriptfall.db'
    app = Application.open(path, new=True, log=lambda _: None)
    assert app.close()
    if version != migrations.CURRENT_VERSION:
        from tools.historical_save_fixture import historical_fixture
        historical_fixture(path, version)
    script = tmp_path / 'scripts/player.py'
    script.parent.mkdir()
    script.write_text('def update(): pass\n')
    original_check = SaveRepository.check_all
    def change_disposable_script(repository):
        original_check(repository)
        script.write_text('# changed during the controlled audit\n')
    monkeypatch.setattr(SaveRepository, 'check_all', change_disposable_script)
    with pytest.raises(AssertionError, match='Source script bytes changed'):
        copied_audit(path)
