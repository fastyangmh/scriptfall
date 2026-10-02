"""Small bounded failure receipt; excludes complete player script contents."""
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
import subprocess


def failure_context(game, runtime):
    root = Path(__file__).resolve().parents[1]
    digest = sha256()
    for folder in ('src/scriptfall', 'tools'):
        for path in sorted((root / folder).rglob('*.py')):
            digest.update(str(path.relative_to(root)).encode())
            digest.update(path.read_bytes())
    try:
        head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        head = None
    layout = game.world.layout
    return dict(head=head, source_sha256=digest.hexdigest(), class_id=game.class_definition.id,
        seed=game.seed, run=game.world.run, completed=game.world.completed_runs,
        failed_run=game.world.failed_run_number, map_kind=game.world.kind,
        dungeon_seed=layout.seed if layout else None, tier=layout.tier if layout else None,
        theme=layout.theme if layout else None, challenge=layout.challenge if layout else None,
        tick=game.ticks, hp=game.player.hp, position=[game.player.x, game.player.y],
        living_enemies=sum(e.hp > 0 for e in game.enemies),
        pending_commands=[dict(type=type(c).__name__, **asdict(c)) for c in game.commands.pending()[-8:]],
        recent_actions=[dict(type=e.type, tick=e.tick, source=e.source_id, target=e.target_id)
                        for e in game.events.views() if e.type in ('skill_cast', 'dungeon_entered', 'run_failed')][-8:],
        callback=getattr(runtime, 'last_callback', None),
        execution_limit=getattr(runtime, 'limit_diagnostic', None), error=runtime.last_error)
