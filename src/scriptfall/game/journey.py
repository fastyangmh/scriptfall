"""A finite, read-only journey derived from earned progression and completed runs.

No quest counters, extra rewards, persistence writes or random draws. Historical
saves earn the same recognition as new characters through their existing records.
"""
from dataclasses import dataclass
from functools import lru_cache

from scriptfall.game.difficulty import DUNGEON_TIERS
from scriptfall.game.progression import LEVEL_CAP
from scriptfall.game.challenges import MAX_CHALLENGE


@dataclass(frozen=True)
class Chapter:
    id: str
    name: str
    story: str
    aftermath: str
    tiers: tuple[int, ...] = ()
    trials: tuple[int, ...] = ()
    level: int = 1


CHAPTERS = (
    Chapter('first_light', 'First Light',
            'The town endures above a broken archive. Bring back proof that its roads can be reclaimed.',
            'Your first route is safe. The archive has begun to answer.', (1,)),
    Chapter('lost_roads', 'The Lost Roads',
            'Fragments point deeper underground. Recover the routes through the lower catacombs.',
            'The lower roads are charted. Beyond them, the stone remembers fire.', (2, 3)),
    Chapter('embers', 'A Memory of Embers',
            'The archive was broken from within. Follow its scorched passages and strengthen your build.',
            'The fragments name an abyss beneath the vaults. Its guardians are waking.', (4, 5)),
    Chapter('breach', 'The Breach',
            'Reach the deep vaults. The seventh tier holds the threshold to the Abyss Trials.',
            'The threshold is open. Choose the upper tiers or begin the Abyss Trials.', (6, 7)),
    Chapter('summit', 'The Last Vault',
            'Reclaim every remaining route and reach the final normal tier.',
            'The archive is restored. What lies beyond is a test of the destiny you have written.', (8, 9, 10)),
    Chapter('abyss', 'Into the Abyss',
            'The first five Trials test the build you assembled. Read each rule before entering.',
            'The first circle is quiet. The deeper Trials demand mastery, not merely survival.', trials=tuple(range(1, 6))),
    Chapter('destiny', 'Code Your Destiny',
            'Reach level 40 and complete the remaining Trials. Manual skill and Python strategy share this ending.',
            'You have reclaimed the archive and overcome the Abyss. Your destiny is your own. '
            'Keep exploring, refine a build, earn Paragon levels or begin again with another class.',
            trials=tuple(range(6, MAX_CHALLENGE + 1)), level=LEVEL_CAP),
)


@dataclass(frozen=True)
class ChapterView:
    id: str
    name: str
    story: str
    aftermath: str
    completed: bool
    progress: int
    required: int
    remaining_tiers: tuple[int, ...]
    remaining_trials: tuple[int, ...]
    required_level: int
    level_reached: bool


@dataclass(frozen=True)
class JourneyView:
    chapters: tuple[ChapterView, ...]
    current_chapter: str | None
    completed: bool
    next_action: str
    completed_chapters: int


@lru_cache(maxsize=256)
def journey_view(level: int, normal_completed: frozenset[int],
                 challenges_completed: frozenset[int]) -> JourneyView:
    """Immutable value cache, keyed only by persistent facts; never retains a game."""
    chapters = []
    for definition in CHAPTERS:
        tiers = tuple(tier for tier in definition.tiers if tier not in normal_completed)
        trials = tuple(trial for trial in definition.trials if trial not in challenges_completed)
        reached = level >= definition.level
        required = len(definition.tiers) + len(definition.trials) + int(definition.level > 1)
        missing = len(tiers) + len(trials) + int(not reached)
        chapters.append(ChapterView(definition.id, definition.name, definition.story,
            definition.aftermath, not missing, required - missing, required, tiers,
            trials, definition.level, reached))
    current = next((chapter for chapter in chapters if not chapter.completed), None)
    if current is None:
        action = 'Journey complete. Refine a build, earn Paragon levels or start another class.'
    elif current.remaining_tiers:
        tier = current.remaining_tiers[0]
        unlock = DUNGEON_TIERS[tier].unlock_level
        action = (f'Reach level {unlock} to unlock tier {tier}; repeat an available tier for XP.'
                  if level < unlock else
                  f'Complete normal tier {tier}: finish its objective and interact with the active exit.')
    elif current.remaining_trials:
        trial = current.remaining_trials[0]
        if level < 20 or 7 not in normal_completed:
            action = 'Reach level 20 and complete normal tier 7 to unlock the Abyss Trials.'
        else:
            action = f'Complete Abyss Trial {trial}: select it in town, finish its objective and use the active exit.'
    else:
        action = f'Reach level {current.required_level}; repeat completed tiers or Trials for XP.'
    return JourneyView(tuple(chapters), current.id if current else None, current is None,
                       action, sum(chapter.completed for chapter in chapters))
