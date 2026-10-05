"""Bounded, transient universal action state; simulation seconds only."""
from dataclasses import dataclass

MAX_CHARGES = 2
RECHARGE_SECONDS = 4.0
DISTANCE = 40.0
WINDOW_SECONDS = 0.20
EPSILON = 1e-9


@dataclass(frozen=True)
class EvadeView:
    charges: int = MAX_CHARGES
    max_charges: int = MAX_CHARGES
    next_charge_seconds: float = 0.0
    active: bool = False
    distance: float = DISTANCE
    window_seconds: float = WINDOW_SECONDS
    recharge_seconds: float = RECHARGE_SECONDS
    status: str = "ready"


class EvadeState:
    def __init__(self):
        self.charges = MAX_CHARGES
        self.recharge = 0.0
        self.window = 0.0
        self.status = "ready"

    @property
    def active(self):
        return self.window > EPSILON

    def advance(self, dt):
        self.window = max(0.0, self.window - dt)
        if self.charges < MAX_CHARGES:
            self.recharge -= dt
            while self.recharge <= EPSILON and self.charges < MAX_CHARGES:
                self.charges += 1
                self.recharge = self.recharge + RECHARGE_SECONDS if self.charges < MAX_CHARGES else 0.0
            if self.status == "no charges" and self.charges:
                self.status = "ready"

    def consume(self):
        if self.charges == MAX_CHARGES:
            self.recharge = RECHARGE_SECONDS
        self.charges -= 1
        self.window = WINDOW_SECONDS
        self.status = "evading"

    def clear_window(self):
        self.window = 0.0
        self.status = "ready" if self.charges else "no charges"

    def view(self):
        return EvadeView(charges=self.charges, next_charge_seconds=max(0.0, self.recharge),
                         active=self.active, status=self.status if self.status != "evading" or self.active
                         else "ready" if self.charges else "no charges")
