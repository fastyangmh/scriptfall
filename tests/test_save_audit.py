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
    with monkeypatch.context() as patch:
        patch.setattr(migrations, 'MIGRATIONS', migrations.MIGRATIONS[:version])
        patch.setattr(migrations, 'CURRENT_VERSION', version)
        app = Application.open(path, new=True, class_id='rogue', log=lambda _: None)
        app.simulation.items.inventory.add(generate_item('iron_sword', Rarity.RARE, 37, Random(14)))
        assert app.close()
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
