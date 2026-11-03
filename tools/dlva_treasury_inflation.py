"""GR-derived treasury inflation calculation core; no engine access or hooks.

Capture the treasury once at local turn start. Quotes reuse that snapshot;
construction must be restored before AI turns by a separately qualified host.
"""
from dataclasses import dataclass

BANDS = ((60000, 30), (50000, 25), (40000, 20), (30000, 15),
         (20000, 10), (10000, 5))


def band_percent(treasury):
    if type(treasury) is not int:
        raise ValueError('Explicit integer treasury observation required')
    return next((pct for threshold, pct in BANDS if treasury >= threshold), 0)


def scale_cost(base_cost, percent):
    if base_cost is None:
        return None
    if type(base_cost) is not int or not -(2**31) <= base_cost < 2**31:
        raise ValueError('Known native-range integer cost required')
    if type(percent) is not int or percent not in {0, 5, 10, 15, 20, 25, 30}:
        raise ValueError('Unknown GR inflation band')
    if base_cost <= 0 or percent == 0:
        return base_cost
    # Same positive round-half-up rule as the donor, without float error.
    value = (base_cost * (100 + percent) + 50) // 100
    if value >= 2**31:
        raise ValueError('Inflated cost exceeds qualified native integer range')
    return value


@dataclass(frozen=True)
class TurnQuote:
    treasury_at_start: int
    percent: int

    @classmethod
    def capture(cls, treasury):
        return cls(treasury, band_percent(treasury))

    def __post_init__(self):
        if self.percent != band_percent(self.treasury_at_start) or type(self.percent) is not int:
            raise ValueError('Snapshot band differs from captured treasury')

    def prices(self, baselines):
        if type(baselines) is not dict or any(type(k) is not str or not k for k in baselines):
            raise ValueError('Explicit stable cost identities required')
        return {key: scale_cost(cost, self.percent) for key, cost in baselines.items()}

    def restore_values(self, baselines):
        # Validate through the zero band; unknown/null entries stay unknown.
        if type(baselines) is not dict or any(type(k) is not str or not k for k in baselines):
            raise ValueError('Explicit stable cost identities required')
        return {key: scale_cost(cost, 0) for key, cost in baselines.items()}
