"""Focused documentation contracts and packaging-source checks."""
from pathlib import Path
import json
import pytest

from tools.check_docs import check_current_claims, check_links, main
from tools.build_release import configuration, prepare_documentation


def test_documentation_links_api_and_examples():
    main()


def test_link_checker_reports_missing_relative_files_and_allows_external_links(tmp_path):
    (tmp_path / 'a file.md').write_text('# Existing\n')
    page = tmp_path / 'guide.md'
    page.write_text('[existing](a%20file.md)\n[missing](lost.md)\n'
                    '[web](https://example.com)\n[section](#heading)\n')
    # The checker reports paths relative to its configured repository root.
    import tools.check_docs as checker
    original = checker.ROOT
    try:
        checker.ROOT = tmp_path
        assert check_links([page]) == ['guide.md: missing lost.md']
    finally:
        checker.ROOT = original


def test_release_documentation_preserves_current_guides_without_historical_copies(tmp_path):
    documentation = prepare_documentation(tmp_path / 'documentation')
    _, command = configuration('macos')
    sources = [command[i + 1].rsplit(':', 1)[0]
               for i, argument in enumerate(command) if argument == '--add-data']
    assert str(Path('build/release-documentation').resolve()) in sources
    assert (documentation / 'CONTRIBUTING.md').read_bytes() == Path('CONTRIBUTING.md').read_bytes()
    for relative in Path('docs').rglob('*.md'):
        assert (documentation / relative).read_bytes() == relative.read_bytes()
    for name in ('releases', 'reviews', 'compliance', 'lgpl-provenance'):
        assert not (documentation / 'docs' / name).exists()
    for alias in ('RELEASE_NOTES.md', 'PROGRESSION.md', 'MONSTERS.md', 'releases', 'gameplay', 'examples/README.md'):
        assert not (documentation / alias).exists()
    assert (documentation / 'CONTROLS.md').is_file()
    assert check_links(documentation.rglob('*.md'), root=documentation) == []
    from tools.check_docs import check_anchors
    assert check_anchors(documentation.rglob('*.md'), root=documentation) == []


def test_release_documentation_rejects_missing_link_targets(tmp_path, monkeypatch):
    import tools.build_release as builder

    root = prepare_documentation(tmp_path / 'checkout')
    (root / 'README.md').write_text('[missing](missing.md)\n')
    monkeypatch.setattr(builder, 'ROOT', root)
    with pytest.raises(ValueError, match='README.md: missing missing.md'):
        builder.prepare_documentation(tmp_path / 'documentation')


@pytest.mark.parametrize('category', ['sprites', 'sounds'])
@pytest.mark.parametrize('invalid', ['missing', 'parent', 'symlink'])
def test_release_asset_validation_rejects_missing_or_external_files(tmp_path, monkeypatch, category, invalid):
    import tools.build_release as builder

    root = tmp_path / 'src/scriptfall/assets'
    root.mkdir(parents=True)
    external = tmp_path / 'outside.png'
    external.write_bytes(b'placeholder')
    relative = {'missing': 'missing.png', 'parent': '../../../outside.png', 'symlink': 'linked.png'}[invalid]
    if invalid == 'symlink':
        (root / relative).symlink_to(external)
    manifest = {'sprites': {}, 'sounds': {}}
    manifest[category]['fixture'] = relative
    (root / 'manifest.json').write_text(json.dumps(manifest))
    monkeypatch.setattr(builder, 'ROOT', tmp_path)
    with pytest.raises(ValueError, match=f'production {category}: fixture'):
        builder.validate_assets()


def test_readme_tracks_authoritative_version_and_schema():
    from scriptfall.version import __version__
    from scriptfall.persistence.migrations import CURRENT_VERSION
    readme = Path('README.md').read_text()
    assert f'**{__version__}**' in readme
    assert f'save schema **{CURRENT_VERSION}**' in readme


def test_current_claims_detect_stale_guides_including_documentation_index(tmp_path):
    from scriptfall.persistence.migrations import CURRENT_VERSION

    examples = tmp_path / 'scripts/examples'
    examples.mkdir(parents=True)
    (examples / 'catalog.json').write_text('[]')
    gameplay = tmp_path / 'docs/gameplay'
    gameplay.mkdir(parents=True)
    (gameplay / 'MONSTERS.md').write_text('Current save schema is **1**.\n')
    (tmp_path / 'SCRIPTING.md').write_text('Resources: 45 retained scripts\n')
    (examples / 'README.md').write_text('All 45 Python examples\n')
    (tmp_path / 'docs/README.md').write_text('Current save schema is **1**.\n')
    errors = check_current_claims(tmp_path)
    assert len(errors) == 4
    assert any('docs/README.md: stale current schema 1' in error for error in errors)
    assert any('MONSTERS.md: stale current schema 1' in error for error in errors)
    assert any('SCRIPTING.md: stale example count 45' in error for error in errors)
    assert any('scripts/examples/README.md: stale example count 45' in error for error in errors)
    (gameplay / 'MONSTERS.md').write_text(f'Current save schema is **{CURRENT_VERSION}**.\n'
                                        'Schema 1 introduced the original layout.\n')
    (tmp_path / 'SCRIPTING.md').write_text('Resources: 0 examples\n')
    (examples / 'README.md').write_text('All 0 Python examples\n')
    (tmp_path / 'docs/README.md').write_text(f'Current save schema is **{CURRENT_VERSION}**.\n')
    assert check_current_claims(tmp_path) == []


def test_validation_outputs_stay_out_of_docs(tmp_path):
    from tools.check_docs import check_validation_destinations
    tools = tmp_path / 'tools'
    docs = tmp_path / 'docs'
    tools.mkdir()
    docs.mkdir()
    probe = tools / 'probe.py'
    probe.write_text("output = Path('build/validation/probe.json')\n"
                     "source = Path('src/scriptfall/resources/licenses/python-native/inventory.json')\n"
                     "controls = Path('docs/controls/CONTROLS.md')\n")
    assert check_validation_destinations(tmp_path) == []
    probe.write_text("output = Path('docs/generated/rc1/probe.json')\n")
    (docs / 'v020-probe.png').write_bytes(b'old output')
    errors = check_validation_destinations(tmp_path)
    assert len(errors) == 2
    assert any('obsolete validation path' in error for error in errors)
    assert any('loose historical output' in error for error in errors)


@pytest.mark.parametrize('name', ['compliance', 'lgpl-provenance', 'releases', 'reviews'])
def test_retired_documentation_directories_and_tool_references_are_rejected(tmp_path, name):
    from tools.check_docs import check_validation_destinations
    (tmp_path / 'tools').mkdir()
    (tmp_path / 'docs' / name).mkdir(parents=True)
    (tmp_path / 'tools/probe.py').write_text(f"source = 'docs/{name}/probe.json'\n")
    errors = check_validation_destinations(tmp_path)
    assert len(errors) == 2
    assert any('obsolete validation path' in error for error in errors)
    assert any('reports and validation output belong under build/validation' in error for error in errors)


def test_local_heading_links_detect_missing_fragments_and_duplicate_slugs(tmp_path):
    from tools.check_docs import check_anchors
    target = tmp_path / 'target.md'
    target.write_text('# Optional events (F5.1 / F5.2)\n## Same\n## Same\n## 中文標題\n')
    page = tmp_path / 'guide.md'
    page.write_text('[valid](target.md#optional-events-f51--f52)\n'
                    '[duplicate](target.md#same-1)\n[unicode](target.md#中文標題)\n'
                    '[missing](target.md#optional-events-f51)\n'
                    '[remote](https://example.com/#anything)\n'
                    '```python\nsource = "[ignored](target.md#missing)"\n```\n')
    assert check_anchors([page, target], root=tmp_path) == [
        'guide.md: missing section target.md#optional-events-f51']


def test_local_reference_style_and_same_page_fragments(tmp_path):
    from tools.check_docs import check_anchors
    page = tmp_path / 'page.md'
    page.write_text('# Valid\n[good](#valid)\n[bad](#lost)\n[reference][ref]\n'
                    '[ref]: page.md#absent\n')
    assert check_anchors([page], root=tmp_path) == [
        'page.md: missing section #lost', 'page.md: missing section page.md#absent']


def test_generated_controls_are_checked_by_main_documentation_gate(monkeypatch, tmp_path):
    from tools import check_docs
    import tools.controls_docs as controls_docs

    expected = controls_docs.markdown()
    (tmp_path / 'docs/controls').mkdir(parents=True)
    (tmp_path / 'src/scriptfall/resources').mkdir(parents=True)
    for name in ('docs/controls/CONTROLS.md', 'src/scriptfall/resources/CONTROLS.md'):
        (tmp_path / name).write_text(expected, encoding='utf-8')
    # The combined documentation command should reject stale controls even if
    # the standalone --check command was not run by the contributor.
    from tools.skill_catalog_docs import GUIDE, START, END, tables
    catalog = tmp_path / GUIDE
    catalog.parent.mkdir(parents=True)
    catalog.write_text(f'{START}\n\n{tables()}\n\n{END}\n', encoding='utf-8')
    monkeypatch.setattr(check_docs, 'ROOT', tmp_path)
    monkeypatch.setattr(check_docs, 'documentation_files', lambda: [])
    monkeypatch.setattr(check_docs, 'check_validation_destinations', lambda: [])
    monkeypatch.setattr(check_docs, 'check_current_claims', lambda: [])
    monkeypatch.setattr(check_docs, 'check_links', lambda *args: [])
    monkeypatch.setattr(check_docs, 'check_anchors', lambda *args: [])
    from scriptfall.scripting.reference import markdown as api_markdown
    for name in ('API_REFERENCE.md', 'src/scriptfall/resources/API_REFERENCE.md'):
        (tmp_path / name).write_text(api_markdown(), encoding='utf-8')
    license_dir = tmp_path / 'src/scriptfall/resources/licenses'
    license_dir.mkdir(parents=True)
    for name in ('PYTHON-LICENSE.txt', 'PYGAME-COPYRIGHT.txt', 'PYGAME-LGPL.txt', 'README.md'):
        (license_dir / name).write_text('', encoding='utf-8')
    (tmp_path / 'scripts/examples').mkdir(parents=True)
    check_docs.main()
    (tmp_path / 'src/scriptfall/resources/CONTROLS.md').write_text('stale', encoding='utf-8')
    with pytest.raises(SystemExit, match='src/scriptfall/resources/CONTROLS.md: differs'):
        check_docs.main()


@pytest.mark.parametrize('source, expected', [
    ('player.nearest_enemy()', 'unknown player.nearest_enemy'),
    ('world.give_gold(100)', 'unknown world.give_gold'),
    ('events.missing', 'unknown events.missing'),
    ('player.hp()', 'player.hp is not callable'),
    ('player.attack()', 'invalid player.attack call'),
    ('player.move_to(1)', 'invalid player.move_to call'),
    ('player.move_to(1, 2, 3)', 'invalid player.move_to call'),
    ('player.cast("slash", nonexistent=True)', 'invalid player.cast call'),
    ('player.move_to(1, 2, x=3)', 'invalid player.move_to call'),
    ('events.recent(nonexistent=1)', 'invalid events.recent call'),
    ('player.missing(*args, **kwargs)', 'unknown player.missing'),
])
def test_documented_api_checks_reject_invalid_members_and_signatures(source, expected):
    import ast
    from tools.check_docs import check_api_usage

    errors = check_api_usage(ast.parse(source), 'guide.md:snippet-1')
    assert len(errors) == 1
    assert errors[0].startswith('guide.md:snippet-1:1: ')
    assert expected in errors[0]


@pytest.mark.parametrize('source', [
    'print(player.hp, world.nearest_enemy(), events.recent())',
    'player.move_to(x=1, y=2)',
    'player.cast("slash", target=enemy)',
    'world.enter_dungeon(seed=0, tier=1)',
    'callback = player.attack',
    'player.cast(*args, **kwargs)',
    'other.custom_method(unknown=True)',
    'text = "player.missing()"',
])
def test_documented_api_checks_allow_valid_calls_without_executing_them(source):
    import ast
    from tools.check_docs import check_api_usage

    # enemy/args/kwargs/other need not exist: this must never run a player snippet.
    assert check_api_usage(ast.parse(source), 'guide.md:snippet-1') == []


def test_chinese_player_skill_index_rejects_stale_names_and_ids(tmp_path):
    from tools.skill_catalog_docs import check, GUIDE, START, END, tables
    catalog = tmp_path / GUIDE
    catalog.parent.mkdir(parents=True)
    catalog.write_text(f'{START}\n\n{tables()}\n\n{END}\n')
    assert check(tmp_path) == []
    catalog.write_text(catalog.read_text().replace('Cinder Reach | `cinder_reach`', 'Old Name | `old_skill`'))
    assert any('catalog differs' in message for message in check(tmp_path))
