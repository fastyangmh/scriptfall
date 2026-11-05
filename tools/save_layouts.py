"""Check representative equipment, editor and skill-build save layouts, without changing user saves."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from scriptfall.application import Application
from scriptfall.paths import UserPaths
from scriptfall.persistence.database import Database
from scriptfall.persistence.mappers import logical_snapshot, restore
from scriptfall.persistence.repositories import SaveRepository
from tools.balance_report import benchmark_state
from tools.build_fixtures import prepare


def main():
    Path('build/validation').mkdir(parents=True, exist_ok=True)
    results = []
    classes = ('warrior', 'ranger', 'mage', 'rogue', 'martial_artist')
    builds = dict(zip(classes, ('warrior_burst', 'ranger_mobility', 'mage_fire', 'rogue_trap', 'martial_spirit')))
    for layout in ('original_classes', 'five_classes', 'editor_preferences', 'skill_builds', 'build_editor'):
        for cls in classes[:3] if layout == 'original_classes' else classes:
            state = benchmark_state(cls)
            skills = restore(state).skills
            state = replace(state, skill_points=skills.skill_points, skill_ranks=tuple(sorted(skills.ranks.items())), skill_slots=tuple(skills.slots), gem_board=skills.board)
            if layout in ('skill_builds', 'build_editor'):
                _, _, state = prepare(builds[cls])
            if layout in ('editor_preferences', 'skill_builds', 'build_editor'):
                state = replace(state, preferences=replace(state.preferences, programming_panel='Editor',
                                programming_width=800, programming_height=500))
            with TemporaryDirectory(prefix='scriptfall-validation-layout-') as directory:
                paths = UserPaths(Path(directory))
                db = Database(paths.database, log=lambda _:None)
                repository = SaveRepository(db)
                repository.save(state)
                before = logical_snapshot(repository.load(state.character_id))
                db.close()
                script = paths.prepare_script(state.character_id)
                source = f'# layout {layout} {cls} 自訂\r\ndef update(): pass\r\n'.encode()
                script.write_bytes(source)
                app = Application.open(paths.database, character_id=state.character_id, log=lambda _:None)
                assert logical_snapshot(app.capture()) == before, [(i,a,b) for i,(a,b) in enumerate(zip(before,logical_snapshot(app.capture()))) if a!=b]
                app.close()
                app = Application.open(paths.database, character_id=state.character_id, log=lambda _:None)
                assert logical_snapshot(app.capture()) == before, [(i,a,b) for i,(a,b) in enumerate(zip(before,logical_snapshot(app.capture()))) if a!=b]
                app.close()
                assert script.read_bytes() == source
                results.append(dict(layout=layout, class_id=cls, all_owned_state_preserved=True,
                                    script_sha256=hashlib.sha256(source).hexdigest(), fresh_reload=True))
    target = Path('build/validation/save-layouts.json')
    target.write_text(json.dumps(results, indent=2)+'\n')
    print(f'{len(results)} representative current-schema save layouts passed')


if __name__ == '__main__':
    main()
