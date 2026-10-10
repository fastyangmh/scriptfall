"""Content identity for maintained source inputs and an actual macOS candidate.

The same allowlist drives documentation staging and source archives. Local review
attachments, credentials, saves, virtual environments and generated receipts are
not release inputs. Git is provenance only; dirty and new source bytes count.
"""
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from importlib.metadata import distributions

ROOT_FILES = frozenset(('LICENSE', '.gitignore', 'pyproject.toml', 'uv.lock',
    'API_REFERENCE.md', 'ARCHITECTURE.md', 'ART_DIRECTION.md', 'CONTRIBUTING.md',
    'CREDITS.md', 'LGPL_DISTRIBUTION.md', 'README.md', 'RELINKING.md', 'ROADMAP.md',
    'SCRIPTING.md', 'THIRD_PARTY_LICENSES.md'))
SOURCE_ROOTS = ('src', 'scripts', 'tools', 'tests', 'docs', '.github')
EXCLUDED_PARTS = frozenset(('__pycache__', '.pytest_cache', '.venv', '.git', 'build',
    'dist', 'saves', 'node_modules', '.aws', '.codex', '.agents', 'generated', 'reviews',
    'develop-eggs', 'eggs', '.eggs', 'wheels', '__pypackages__', '.tox', '.nox',
    '.cache', '.hypothesis', '.mypy_cache', '.ruff_cache', '.pyre', '.pytype',
    '.pdm-build', '.pixi', 'htmlcov', 'cover', '.ipynb_checkpoints'))
GENERATED_FILES = frozenset(('.installed.cfg', 'pip-log.txt', 'pip-delete-this-directory.txt',
    'local_settings.py', 'ipython_config.py', 'tempCodeRunnerFile.py'))
SOURCE_SUFFIXES = frozenset(('.py', '.md', '.txt', '.json', '.png', '.wav', '.toml',
    '.yml', '.yaml', '.rst', '.cfg', '.ini', '.sh', '.ps1'))


def maintained_path(relative):
    path = Path(relative)
    if path.is_absolute() or '..' in path.parts or set(path.parts) & EXCLUDED_PARTS:
        return False
    if (any(part.endswith(('.egg-info', '.dist-info', '.egg')) for part in path.parts)
            or path.name in GENERATED_FILES or path.parts[:2] == ('docs', '_build')):
        return False
    if any(part.startswith('.env') or Path(part).stem.lower() in ('secrets', 'credentials',
            'id_rsa', 'id_ed25519') for part in path.parts):
        return False
    return (path.as_posix() in ROOT_FILES or (len(path.parts) > 1
        and path.parts[0] in SOURCE_ROOTS and path.suffix.lower() in SOURCE_SUFFIXES))


def source_files(root):
    root = Path(root).resolve()
    # Git ignore rules (including user/global rules) must not change delivery
    # identity. The maintained-path policy is the same in checkouts and exports.
    names = set(ROOT_FILES)
    names.update(path.relative_to(root).as_posix() for name in SOURCE_ROOTS
        for path in (root / name).rglob('*') if path.is_file())
    files = []
    for name in sorted(names):
        path = root / name
        if not maintained_path(name) or not path.is_file():
            continue
        if not path.resolve().is_relative_to(root):
            raise ValueError(f'External source input: {name}')
        files.append(path)
    return files


def digest_entries(entries):
    return hashlib.sha256(json.dumps(entries, sort_keys=True,
        separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest()


def source_identity(root):
    root = Path(root).resolve()
    files = [dict(path=path.relative_to(root).as_posix(),
        sha256=hashlib.sha256(path.read_bytes()).hexdigest()) for path in source_files(root)]
    return dict(schema_version=1, sha256=digest_entries(files), files=files)


def candidate_identity(bundle):
    """Hash every candidate file and symlink, including executable and resources."""
    bundle = Path(bundle).resolve()
    if not bundle.is_dir():
        raise ValueError(f'Missing candidate bundle: {bundle}')
    files = []
    for path in sorted(bundle.rglob('*')):
        name = path.relative_to(bundle).as_posix()
        if path.is_symlink():
            if not path.resolve().is_relative_to(bundle):
                raise ValueError(f'External candidate symlink: {name}')
            files.append(dict(path=name, symlink=str(path.readlink())))
        elif path.is_file():
            files.append(dict(path=name, sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    if not files:
        raise ValueError('Empty candidate bundle')
    return dict(schema_version=1, sha256=digest_entries(files))


def validate_candidate(bundle, *, root=None, receipt=None):
    bundle = Path(bundle).resolve()
    # Content identity deliberately excludes modes. A passed content-bound
    # receipt also requires the current candidate's actual launch prerequisites.
    executable = bundle / 'Contents/MacOS/Scriptfall'
    if not executable.resolve().is_relative_to(bundle):
        raise ValueError('External candidate entry executable: Contents/MacOS/Scriptfall')
    if not executable.is_file():
        raise ValueError('Missing candidate entry executable: Contents/MacOS/Scriptfall')
    if os.name == 'posix' and (not executable.stat().st_mode & 0o111
            or not os.access(executable, os.X_OK)):
        raise ValueError('Candidate entry executable is not executable: Contents/MacOS/Scriptfall')
    metadata = json.loads((bundle.parent / 'build-metadata.json').read_text())
    actual = candidate_identity(bundle)
    if metadata.get('candidate_identity') != actual:
        raise ValueError('Candidate bytes differ from build metadata')
    inventory = bundle / 'Contents/Resources/scriptfall/resources/licenses/inventory.json'
    if 'dependency_inventory' in metadata:
        if not inventory.is_file() or json.loads(inventory.read_text()) != metadata['dependency_inventory']:
            raise ValueError('Candidate dependency inventory differs from build metadata')
    if root is not None and metadata.get('source_identity') != source_identity(root):
        raise ValueError('Candidate source differs from current maintained source')
    if receipt is not None:
        if (receipt.get('candidate_identity') != actual
                or receipt.get('source_identity') != metadata.get('source_identity')
                or receipt.get('status') != 'passed'):
            raise ValueError('Acceptance receipt does not match this candidate/source')
    return metadata


def environment_identity(root):
    root = Path(root)
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=root,
        text=True, capture_output=True)
    return dict(python=sys.version, executable=sys.executable,
        platform=platform.platform(), architecture=platform.machine(),
        git_head=head.stdout.strip() if head.returncode == 0 else None,
        dependencies=sorted((d.metadata['Name'], d.version) for d in distributions()))
