"""Allowlisted read-only examples; enumeration never imports player code."""
from dataclasses import dataclass
import json
from pathlib import Path
import re
from scriptfall.paths import resource_path


@dataclass(frozen=True)
class Example:
    id: str
    title: str
    purpose: str
    category: str
    classes: tuple[str, ...]
    kind: str
    minimum_level: int | None
    skills: tuple[str, ...]
    setup: str
    resource: str
    intended_build_level: int | None

    @property
    def requirements(self):
        level = f'Minimum level {self.minimum_level}. ' if self.minimum_level else 'Minimum level not specified. '
        intended = f'Full intended build unlocks at level {self.intended_build_level}. ' if self.intended_build_level else ''
        return level + intended + self.setup


def supported_file(root, name):
    if not re.fullmatch(r'[a-zA-Z0-9_]+\.(py|json)', name):
        raise ValueError('Unsupported example resource')
    root = Path(root).resolve()
    path = (root / name).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError('Missing or external example resource')
    return path


class ExampleCatalog:
    def __init__(self, root=None):
        self.root = Path(root) if root is not None else resource_path('resources', 'examples')
        rows = json.loads(supported_file(self.root, 'catalog.json').read_text(encoding='utf-8'))
        self.entries = tuple(Example(**{**row, 'classes': tuple(row['classes']), 'skills': tuple(row['skills'])}) for row in rows)
        self.by_id = {entry.id: entry for entry in self.entries}
        if len(self.by_id) != len(self.entries):
            raise ValueError('Duplicate example IDs')
        for entry in self.entries:
            if not re.fullmatch('[a-z0-9_]+', entry.id) or entry.resource != entry.id + '.py' or entry.kind not in ('snippet', 'standalone'):
                raise ValueError('Invalid example metadata')
            supported_file(self.root, entry.resource)

    def text(self, identity):
        entry = self.by_id[identity]
        return supported_file(self.root, entry.resource).read_text(encoding='utf-8')

    def search(self, query='', category='', class_id=''):
        query = query.casefold().strip()
        return tuple(e for e in self.entries if (not query or query in (e.id+' '+e.title+' '+e.purpose).casefold())
                     and (not category or e.category == category)
                     and (not class_id or not e.classes or class_id in e.classes))
