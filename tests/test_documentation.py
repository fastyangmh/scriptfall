"""Focused documentation contracts and packaging-source checks."""
from pathlib import Path

from tools.check_docs import check_links, main
from tools.build_release import configuration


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


def test_release_configuration_uses_existing_document_sources():
    _, command = configuration('macos')
    sources = [command[i + 1].rsplit(':', 1)[0]
               for i, argument in enumerate(command) if argument == '--add-data']
    # License collection is build-time generated; all Markdown source paths exist.
    markdown_sources = [Path(source) for source in sources if source.endswith('.md')]
    assert markdown_sources
    assert all(path.is_file() for path in markdown_sources)
    assert Path('docs/releases/v0.2.0/RELEASE_NOTES.md').resolve() in markdown_sources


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
