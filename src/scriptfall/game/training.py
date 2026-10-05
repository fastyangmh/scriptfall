"""Fixed 10-second factual measurement, using simulation durations only."""
from dataclasses import dataclass, replace

TRAINING_DURATION = 10.0


@dataclass(frozen=True)
class TrainingView:
    damage: float = 0
    hits: int = 0
    criticals: int = 0
    duration: float = 0
    active: bool = False
    resource_used: float = 0
    passive_casts: int = 0
    status_seconds: float = 0
    combo_generated: int = 0
    combo_spent: int = 0
    poison_applications: int = 0
    trap_triggers: int = 0
    flow_gained: int = 0
    flow_consumed: int = 0
    flow_expired: int = 0
    multihit_count: int = 0
    counters_triggered: int = 0
    passive_triggers: int = 0
    damage_taken: float = 0
    resource_spent: float = 0
    resource_generated: float = 0
    burn_applications: int = 0
    burn_seconds: float = 0
    poison_seconds: float = 0
    slow_seconds: float = 0
    retaliations: int = 0
    legendary_activations: int = 0
    marks_applied: int = 0
    marks_matured: int = 0
    marks_consumed: int = 0
    marks_expired: int = 0
    qualifying_bonus_hits: int = 0

    @property
    def dps(self):
        return self.damage / self.duration if self.duration else 0


class TrainingMeasurement:
    def __init__(self):
        self.view = TrainingView()
        self.permanent = False

    def start(self, *, permanent=False):
        self.permanent = permanent
        self.view = TrainingView(active=True)

    def hit(self, event):
        if self.view.active:
            self.view = replace(self.view, damage=self.view.damage + event.amount,
                hits=self.view.hits + 1, criticals=self.view.criticals + int(event.critical))

    def cast(self, resource_used, passives):
        if self.view.active:
            self.view = replace(self.view, resource_used=self.view.resource_used + resource_used,
                                passive_casts=self.view.passive_casts + int(bool(passives)))

    def status(self, dt, active):
        if self.view.active and active:
            self.view = replace(self.view, status_seconds=self.view.status_seconds + (dt if self.permanent else min(dt, TRAINING_DURATION - self.view.duration)))

    def mechanic(self, name, count=1):
        if self.view.active:
            self.view = replace(self.view, **{name: getattr(self.view, name) + count})

    def advance(self, dt):
        if self.view.active:
            if self.permanent:
                self.view = replace(self.view, duration=self.view.duration + dt)
                return
            elapsed = min(TRAINING_DURATION, self.view.duration + dt)
            if elapsed >= TRAINING_DURATION - 1e-9:
                elapsed = TRAINING_DURATION
            self.view = replace(self.view, duration=elapsed, active=elapsed < TRAINING_DURATION)
