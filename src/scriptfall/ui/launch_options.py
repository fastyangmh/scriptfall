"""Command-line definitions and path policy for the two-stage host startup."""
import argparse
import os
from pathlib import Path
from scriptfall.game.classes import CLASSES
from scriptfall.game.dungeon.themes import DEFAULT_THEME, DUNGEON_THEMES
from scriptfall.game.seeds import checked_seed


# These options resolve logging and recovery before the full launch is attempted.
# Keep their definitions shared while retaining each parser's established order.
_BOOTSTRAP_OPTIONS = {
    '--user-data': dict(type=Path, help='Override platform user-data directory'),
    '--database': dict(type=Path, help='Explicit developer SQLite save path'),
    '--script': dict(type=Path, help='Explicit trusted developer script'),
    '--frames': dict(type=int, help='Exit after N frames (smoke testing)'),
}


def bootstrap_parser() -> argparse.ArgumentParser:
    """Recognize only options needed before logging and save recovery exist."""
    parser = argparse.ArgumentParser(add_help=False)
    for flag, options in _BOOTSTRAP_OPTIONS.items():
        parser.add_argument(flag, **options)
    return parser


def _seed_argument(value: str) -> int:
    try:
        return checked_seed(int(value))
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def launch_parser() -> argparse.ArgumentParser:
    """Define the complete CLI, including saved-preference overrides."""
    parser = argparse.ArgumentParser(description='Scriptfall')
    parser.add_argument('--theme', choices=tuple(DUNGEON_THEMES), default=DEFAULT_THEME, help='Manual town entry selection; normal level locks apply')
    parser.add_argument('--class', dest='class_id', choices=tuple(CLASSES), help='New character class; existing saves retain their class')
    parser.add_argument('--seed', type=_seed_argument, help='Signed 64-bit dungeon seed override (new characters default to 0)')
    parser.add_argument('--database', **_BOOTSTRAP_OPTIONS['--database'])
    parser.add_argument('--user-data', **_BOOTSTRAP_OPTIONS['--user-data'])
    parser.add_argument('--legacy-root', type=Path, help='Safely import saves/scriptfall.db and the active legacy script from this folder')
    parser.add_argument('--play', action='store_true', help='Developer shortcut: continue without title')
    parser.add_argument('--diagnostics', action='store_true', help='Print factual local diagnostics and exit')
    parser.add_argument('--new', action='store_true', help='Create and activate a separate character, retaining previous saves')
    parser.add_argument('--script', **_BOOTSTRAP_OPTIONS['--script'])
    parser.add_argument('--auto', action=argparse.BooleanOptionalAction, default=None, help='Override saved automation preference')
    parser.add_argument('--log', action=argparse.BooleanOptionalAction, default=None, help='Override saved log visibility')
    parser.add_argument('--training', action='store_true', help='Play the original combat room')
    parser.add_argument('--inventory', action='store_true', help='Start with inventory panel open')
    parser.add_argument('--frames', **_BOOTSTRAP_OPTIONS['--frames'])
    parser.add_argument('--editor', action='store_true', help='Open the programming editor')
    parser.add_argument('--console', action='store_true', help='Open the Python console')
    parser.add_argument('--no-audio', action='store_true', help='Disable mixer initialization and sound')
    parser.add_argument('--scale', type=int, choices=(1, 2, 3), help='Window size: 1=640x360, 2=1280x720 (default), 3=1920x1080')
    parser.add_argument('--fullscreen', action='store_true', help='Desktop fullscreen with fitted aspect-preserving scaling')
    return parser


def user_data_override(options: argparse.Namespace, *, frozen: bool) -> Path | None:
    """Preserve explicit, environment/platform and source-development precedence."""
    if options.user_data:
        return options.user_data
    if frozen or os.environ.get('SCRIPTFALL_USER_DATA'):
        return None
    explicit = options.database or options.script
    return explicit.resolve().parent if explicit else Path('saves').resolve()


def legacy_source_root(options: argparse.Namespace) -> Path | None:
    """Only infer the working directory when no user-data override is active."""
    if options.legacy_root:
        return options.legacy_root
    if options.user_data or os.environ.get('SCRIPTFALL_USER_DATA'):
        return None
    return Path.cwd()


def starts_directly(options: argparse.Namespace) -> bool:
    """Developer shortcuts that bypass the title on the initial launch."""
    return bool(options.play or options.training or options.new or options.auto is not None
                or options.script is not None or options.editor or options.inventory)
