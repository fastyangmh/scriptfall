"""Check repository-local Markdown links, generated API docs and example syntax.

Run from any directory with the project's Python environment. No network needed.
"""
from pathlib import Path
import ast
import inspect
import re
import sys
import unicodedata
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))


def documentation_files():
    from tools.source_identity import source_files
    return [path for path in source_files(ROOT) if path.suffix == '.md']


def check_links(files, *, root=None):
    root = ROOT if root is None else Path(root)
    errors = []
    for path in files:
        # Examples/code blocks describe runtime paths, not Markdown links.
        text = re.sub(r'```.*?```', '', path.read_text(encoding='utf-8'), flags=re.S)
        destinations = re.findall(r'!?\[[^\]\n]*\]\(<?([^\s)>]+)>?(?:\s+"[^"]*")?\)', text)
        destinations += re.findall(r'^\s*\[[^\]]+\]:\s*<?([^\s>]+)>?', text, re.M)
        for url in destinations:
            if re.match(r'^[a-zA-Z][\w+.-]*:', url) or url.startswith('#'):
                continue
            target = unquote(url.split('#', 1)[0])
            if target and not (path.parent / target).exists():
                errors.append(f'{path.relative_to(root)}: missing {target}')
    return errors


def check_anchors(files, *, root=None):
    """Resolve local Markdown fragments using GFM-style heading slugs."""
    root = ROOT if root is None else Path(root)
    files = list(files)
    headings = {}
    errors = []
    for path in files:
        text = re.sub(r'```.*?```', '', path.read_text(encoding='utf-8'), flags=re.S)
        seen, slugs = {}, set()
        for heading in re.findall(r'^#{1,6}\s+(.+?)\s*#*$', text, re.M):
            heading = re.sub(r'!?\[([^]]+)\]\([^)]*\)', r'\1', heading)
            heading = re.sub(r'<[^>]+>', '', heading).lower()
            slug = ''.join(c for c in heading if c in ' -_' or
                           unicodedata.category(c)[0] in 'LN').replace(' ', '-')
            number = seen.get(slug, 0)
            seen[slug] = number + 1
            slugs.add(slug + (f'-{number}' if number else ''))
        headings[path.resolve()] = slugs
    for path in files:
        text = re.sub(r'```.*?```', '', path.read_text(encoding='utf-8'), flags=re.S)
        urls = re.findall(r'!?\[[^\]\n]*\]\(<?([^\s)>]+)>?(?:\s+"[^"]*")?\)', text)
        urls += re.findall(r'^\s*\[[^\]]+\]:\s*<?([^\s>]+)>?', text, re.M)
        for url in urls:
            if '#' not in url or re.match(r'^[a-zA-Z][\w+.-]*:', url):
                continue
            target, fragment = url.split('#', 1)
            destination = (path.parent / unquote(target)).resolve() if target else path.resolve()
            if destination.suffix == '.md' and destination in headings and unquote(fragment) not in headings[destination]:
                errors.append(f'{path.relative_to(root)}: missing section {url}')
    return errors


def check_validation_destinations(root=ROOT):
    """Reject obsolete receipt destinations and loose generated docs output.

    Inspect Python literals rather than comments. Canonical documentation
    generators remain permitted; reports and probes belong in build/validation.
    """
    errors = []
    for path in (root / 'tools').rglob('*.py'):
        tree = ast.parse(path.read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                value = node.value.replace('\\', '/')
                if re.search(r'docs/(?:(?:generated|compliance|lgpl-provenance|releases|reviews)(?:/|$)|v0(?:10|20)-|[^/]*(?:native|packaged)[^/]*\.(?:png|json|txt))', value):
                    errors.append(f'{path.relative_to(root)}:{node.lineno}: obsolete validation path')
    docs = root / 'docs'
    for name in ('generated', 'compliance', 'lgpl-provenance', 'releases', 'reviews'):
        if (docs / name).exists():
            errors.append(f'docs/{name}: reports and validation output belong under build/validation')
    for path in docs.iterdir():
        if path.is_file() and (path.name.startswith(('v010-', 'v020-')) or
                re.search(r'(?:native|packaged|pytest|collection|results).*\.(?:png|json|txt)$', path.name) or
                path.name in ('macos-lgpl-runtime-probe.json', 'rc2-python-native-notices.json')):
            errors.append(f'{path.relative_to(root)}: loose historical output/provenance')
    return errors


def check_current_claims(root=ROOT):
    """Check current schema and example counts in every maintained guide."""
    from scriptfall.persistence.migrations import CURRENT_VERSION
    from scriptfall.scripting.examples import ExampleCatalog

    root = Path(root)
    errors = []
    guides = sorted(root.glob('*.md')) + sorted((root / 'docs').rglob('*.md'))
    guides += [path for path in (root / 'tools/README.md', root / 'scripts/examples/README.md') if path.is_file()]
    pattern = r'\b(?:current\s+(?:(?:save|database)\s+)?schema|(?:save|database)\s+schema)\s+(?:(?:is|remains)\s+)?\*{0,2}(\d+)\b'
    for path in guides:
        text = re.sub(r'```.*?```', '', path.read_text(encoding='utf-8'), flags=re.S)
        for match in re.finditer(pattern, text, re.I):
            if int(match[1]) != CURRENT_VERSION:
                errors.append(f'{path.relative_to(root)}: stale current schema {match[1]}; expected {CURRENT_VERSION}')
    count = len(ExampleCatalog(root / 'scripts/examples').entries)
    for name in ('SCRIPTING.md', 'scripts/examples/README.md'):
        path = root / name
        if not path.is_file():
            continue
        for match in re.finditer(r'\b(\d+)\s+(?:(?:Python|retained)\s+)?(?:examples|scripts)\b', path.read_text(encoding='utf-8')):
            if int(match[1]) != count:
                errors.append(f'{name}: stale example count {match[1]}; expected {count}')
    return errors


def check_api_usage(tree, label):
    """Check direct canonical facade members/calls without executing user code.

    This is a static contract check, not type inference: aliases and argument
    values are not resolved. Dynamic *args/**kwargs defer signature binding.
    """
    from scriptfall.scripting.api import PlayerAPI, WorldAPI, EventsAPI

    api = {'player': PlayerAPI, 'world': WorldAPI, 'events': EventsAPI}
    errors = []
    for node in ast.walk(tree):
        call = isinstance(node, ast.Call)
        member = node.func if call else node
        if not (isinstance(member, ast.Attribute) and isinstance(member.value, ast.Name)):
            continue
        facade = api.get(member.value.id)
        if facade is None:
            continue
        name = f'{member.value.id}.{member.attr}'
        if not hasattr(facade, member.attr):
            # Attribute nodes also occur under calls; report a missing member once.
            if not call:
                errors.append(f'{label}:{node.lineno}: unknown {name}')
            continue
        if not call:
            continue
        method = getattr(facade, member.attr)
        if not callable(method):
            errors.append(f'{label}:{node.lineno}: {name} is not callable')
            continue
        if any(isinstance(arg, ast.Starred) for arg in node.args) or any(
                keyword.arg is None for keyword in node.keywords):
            continue
        descriptor = inspect.getattr_static(facade, member.attr)
        positional = [None] * len(node.args)
        if inspect.isfunction(descriptor):
            positional.insert(0, None)  # Supply the implicit instance parameter.
        try:
            inspect.signature(method).bind(*positional,
                **{keyword.arg: None for keyword in node.keywords})
        except TypeError as error:
            errors.append(f'{label}:{node.lineno}: invalid {name} call: {error}')
    return errors


def main():
    from scriptfall.scripting.reference import markdown

    files = documentation_files()
    errors = check_links(files) + check_anchors(files) + check_validation_destinations() + check_current_claims()
    from tools.skill_catalog_docs import check as check_skill_catalog
    errors.extend(check_skill_catalog(ROOT))
    for name in ('API_REFERENCE.md', 'src/scriptfall/resources/API_REFERENCE.md'):
        if (ROOT / name).read_text() != markdown():
            errors.append(f'{name}: differs from the canonical API catalog')
    # Both shipped controls guides are generated from the actual key registry.
    # Checking them here prevents a standalone docs pass from missing a stale copy.
    from tools.controls_docs import markdown as controls_markdown
    for name in ('docs/controls/CONTROLS.md', 'src/scriptfall/resources/CONTROLS.md'):
        if (ROOT / name).read_text() != controls_markdown():
            errors.append(f'{name}: differs from the canonical controls registry')
    snippet_count = 0
    for path in files:
        name = path.relative_to(ROOT).as_posix()
        for index, source in enumerate(re.findall(r'```python\n(.*?)```', path.read_text(), re.S), 1):
            try:
                label = f'{name}:snippet-{index}'
                tree = ast.parse(source, filename=label)
                compile(tree, label, 'exec')
                errors.extend(check_api_usage(tree, label))
                snippet_count += 1
            except SyntaxError as error:
                errors.append(f'{name}: snippet {index}: {error}')
    examples = sorted((ROOT / 'scripts/examples').glob('*.py'))
    for path in examples:
        try:
            tree = ast.parse(path.read_text(), filename=str(path))
            compile(tree, str(path), 'exec')
        except SyntaxError as error:
            errors.append(f'{path.relative_to(ROOT)}: {error}')
            continue
        errors.extend(check_api_usage(tree, path.relative_to(ROOT).as_posix()))
    for name in ('PYTHON-LICENSE.txt', 'PYGAME-COPYRIGHT.txt', 'PYGAME-LGPL.txt', 'README.md'):
        if not (ROOT / 'src/scriptfall/resources/licenses' / name).is_file():
            errors.append(f'Missing packaged license resource: {name}')
    if errors:
        raise SystemExit('\n'.join(errors))
    print(f'Passed: local links in {len(documentation_files())} Markdown files, both generated API references, '
          f'{len(examples)} example syntax/API checks, {snippet_count} Python snippet syntax/API checks, current schema/example claims, required license resources.')


if __name__ == '__main__':
    main()
