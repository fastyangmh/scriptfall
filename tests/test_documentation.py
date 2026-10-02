"""Focused documentation contracts and packaging-source checks."""
from pathlib import Path
import json
import pytest

from tools.check_docs import check_links, main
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
