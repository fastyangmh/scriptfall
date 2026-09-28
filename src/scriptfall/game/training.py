"""Fixed 10-second factual measurement, using simulation durations only."""
from dataclasses import dataclass

TRAINING_DURATION = 10.0


@dataclass(frozen=True)
class TrainingView:
    damage: float = 0
    hits: int = 0
    criticals: int = 0
    duration: float = 0
    active: bool = False

    @property
    def dps(self):
        return self.damage / self.duration if self.duration else 0


class TrainingMeasurement:
    def __init__(self):
        self.view = TrainingView()

    def start(self):
        self.view = TrainingView(active=True)

    def hit(self, event):
        if self.view.active:
            self.view = TrainingView(self.view.damage + event.amount, self.view.hits + 1,
                self.view.criticals + int(event.critical), self.view.duration, True)

    def advance(self, dt):
        if self.view.active:
            elapsed = min(TRAINING_DURATION, self.view.duration + dt)
            if elapsed >= TRAINING_DURATION - 1e-9:
                elapsed = TRAINING_DURATION
            self.view = TrainingView(self.view.damage, self.view.hits, self.view.criticals,
                elapsed, elapsed < TRAINING_DURATION)
