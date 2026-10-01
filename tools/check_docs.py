"""Check repository-local Markdown links, generated API docs and example syntax.

Run from any directory with the project's Python environment. No network needed.
"""
from pathlib import Path
import ast
import re
import subprocess
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]


def documentation_files():
    tracked = (subprocess.check_output(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], cwd=ROOT).decode().split('\0')
               if (ROOT / '.git').exists() else [])
    files = {ROOT / name for name in tracked if name.endswith('.md') and (ROOT / name).is_file()}
    files.update(ROOT.glob('*.md'))
    files.update((ROOT / 'docs').rglob('*.md'))
    files.update((ROOT / 'src').rglob('*.md'))
    files.update((ROOT / 'scripts').rglob('*.md'))
    return sorted(files)


def check_links(files):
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
                errors.append(f'{path.relative_to(ROOT)}: missing {target}')
    return errors


def main():
    from scriptfall.scripting.reference import markdown
    from scriptfall.scripting.api import PlayerAPI, WorldAPI, EventsAPI

    errors = check_links(documentation_files())
    for name in ('API_REFERENCE.md', 'src/scriptfall/resources/API_REFERENCE.md'):
        if (ROOT / name).read_text() != markdown():
            errors.append(f'{name}: differs from the canonical API catalog')
    snippet_count = 0
    for name in ('README.md', 'SCRIPTING.md', 'API_REFERENCE.md'):
        for index, source in enumerate(re.findall(r'```python\n(.*?)```', (ROOT / name).read_text(), re.S), 1):
            try:
                compile(source, f'{name}:snippet-{index}', 'exec')
                snippet_count += 1
            except SyntaxError as error:
                errors.append(f'{name}: snippet {index}: {error}')
    api = {'player': PlayerAPI, 'world': WorldAPI, 'events': EventsAPI}
    examples = sorted((ROOT / 'scripts/examples').glob('*.py'))
    for path in examples:
        try:
            tree = ast.parse(path.read_text(), filename=str(path))
            compile(tree, str(path), 'exec')
        except SyntaxError as error:
            errors.append(f'{path.relative_to(ROOT)}: {error}')
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                facade = api.get(node.value.id)
                if facade and not hasattr(facade, node.attr):
                    errors.append(f'{path.relative_to(ROOT)}:{node.lineno}: unknown {node.value.id}.{node.attr}')
    for name in ('PYTHON-LICENSE.txt', 'PYGAME-COPYRIGHT.txt', 'PYGAME-LGPL.txt', 'README.md'):
        if not (ROOT / 'src/scriptfall/resources/licenses' / name).is_file():
            errors.append(f'Missing packaged license resource: {name}')
    if errors:
        raise SystemExit('\n'.join(errors))
    print(f'Passed: local links in {len(documentation_files())} Markdown files, both generated API references, '
          f'{len(examples)} example syntax/API checks, {snippet_count} Python snippets, required license resources.')


if __name__ == '__main__':
    main()
