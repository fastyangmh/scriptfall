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
