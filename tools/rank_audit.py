"""Inspect every current skill definition at ranks 1–10."""
from dataclasses import asdict
from scriptfall.game.classes import CLASSES
from scriptfall.game.skills import SKILLS


def rank_audit():
    records = []
    for class_id, definition in CLASSES.items():
        for skill_id in (*definition.active_skills, *definition.passives):
            ranks = [asdict(SKILLS[skill_id].at_rank(rank)) for rank in range(1, 11)]
            steps = []
            for index in range(1, 10):
                steps.append(dict(rank=index + 1, changed_fields=[
                    field for field in ranks[index] if ranks[index][field] != ranks[index-1][field]]))
            records.append(dict(class_id=class_id, skill_id=skill_id,
                category=str(SKILLS[skill_id].category), ranks=ranks, progression=steps))
    return records
