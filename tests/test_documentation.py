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


def test_release_documentation_preserves_links_and_current_notes(tmp_path):
    documentation = prepare_documentation(tmp_path / 'documentation')
    _, command = configuration('macos')
    sources = [command[i + 1].rsplit(':', 1)[0]
               for i, argument in enumerate(command) if argument == '--add-data']
    assert str(Path('build/release-documentation').resolve()) in sources
    assert (documentation / 'CONTRIBUTING.md').read_bytes() == Path('CONTRIBUTING.md').read_bytes()
    for version in ('v0.2.0', 'v0.3.0', 'v0.4.0'):
        relative = Path(f'docs/releases/{version}/RELEASE_NOTES.md')
        assert (documentation / relative).read_bytes() == relative.read_bytes()
    assert check_links(documentation.rglob('*.md'), root=documentation) == []
    current = (documentation / 'RELEASE_NOTES.md').read_text()
    assert '# Scriptfall v0.4.0 release notes' in current
    assert '(docs/gameplay/PROGRESSION.md)' in current
    assert '(docs/gameplay/MONSTERS.md)' in current
    assert '(docs/releases/v0.4.0/STABILIZATION_ACCEPTANCE.md)' in current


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


def test_current_claims_detect_stale_guides_and_preserve_historical_records(tmp_path):
    from scriptfall.persistence.migrations import CURRENT_VERSION

    examples = tmp_path / 'scripts/examples'
    examples.mkdir(parents=True)
    (examples / 'catalog.json').write_text('[]')
    gameplay = tmp_path / 'docs/gameplay'
    gameplay.mkdir(parents=True)
    (gameplay / 'MONSTERS.md').write_text('Current save schema is **1**.\n')
    (tmp_path / 'SCRIPTING.md').write_text('Resources: 45 examples\n')
    (examples / 'README.md').write_text('All 45 Python examples\n')
    history = tmp_path / 'docs/releases/v0.1.0'
    history.mkdir(parents=True)
    (history / 'REPORT.md').write_text('Current save schema is **1**.\n')
    errors = check_current_claims(tmp_path)
    assert len(errors) == 3
    assert any('MONSTERS.md: stale current schema 1' in error for error in errors)
    assert any('SCRIPTING.md: stale example count 45' in error for error in errors)
    assert any('scripts/examples/README.md: stale example count 45' in error for error in errors)
    (gameplay / 'MONSTERS.md').write_text(f'Current save schema is **{CURRENT_VERSION}**.\n'
                                        'Schema 1 introduced the original layout.\n')
    (tmp_path / 'SCRIPTING.md').write_text('Resources: 0 examples\n')
    (examples / 'README.md').write_text('All 0 Python examples\n')
    assert check_current_claims(tmp_path) == []


def test_validation_outputs_stay_out_of_docs(tmp_path):
    from tools.check_docs import check_validation_destinations
    tools = tmp_path / 'tools'
    docs = tmp_path / 'docs'
    tools.mkdir()
    (docs / 'compliance').mkdir(parents=True)
    probe = tools / 'probe.py'
    probe.write_text("output = Path('build/validation/probe.json')\n"
                     "source = Path('docs/compliance/probe.json')\n"
                     "controls = Path('docs/controls/CONTROLS.md')\n")
    (docs / 'compliance/probe.json').write_text('{}')
    assert check_validation_destinations(tmp_path) == []
    probe.write_text("output = Path('docs/generated/rc1/probe.json')\n")
    (docs / 'v020-probe.png').write_bytes(b'old output')
    errors = check_validation_destinations(tmp_path)
    assert len(errors) == 2
    assert any('obsolete validation path' in error for error in errors)
    assert any('loose historical output' in error for error in errors)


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
