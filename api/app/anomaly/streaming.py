from __future__ import annotations

import pickle
from typing import Any
from uuid import UUID

from river import stats as rstats

from app.config import settings


def _redis() -> Any:
    import redis

    return redis.from_url(settings.redis_url)  # type: ignore[no-untyped-call]


class OrgStreamModel:
    """Per-org online mean/variance tracker for real-time z-score computation."""

    def __init__(self) -> None:
        self.mean: rstats.Mean = rstats.Mean()
        self.var: rstats.Var = rstats.Var()

    def score_and_update(self, amount: float) -> float:
        """Return z-score of `amount` against current model, then update."""
        var_val = self.var.get()  # type: ignore[no-untyped-call]
        std = var_val**0.5 if var_val and var_val > 0 else 0.0
        current_mean = self.mean.get() or 0.0  # type: ignore[no-untyped-call]
        z = abs(amount - current_mean) / std if std > 0 else 0.0
        self.mean.update(amount)  # type: ignore[no-untyped-call]
        self.var.update(amount)
        return z

    @classmethod
    def load(cls, org_id: UUID) -> OrgStreamModel:
        r = _redis()
        data = r.get(f"anomaly:river:{org_id}")
        if data:
            obj = pickle.loads(data)  # noqa: S301 — internal data, org-scoped
            if isinstance(obj, cls):
                return obj
        return cls()

    def save(self, org_id: UUID) -> None:
        _redis().set(f"anomaly:river:{org_id}", pickle.dumps(self), ex=86400 * 7)
