"""Each pillar returns a PillarResult: a 0-100 score (or None if it can't be
rated), the lines that explain it, and any warning flags."""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd


@dataclass
class PillarResult:
    name: str
    score: float | None
    lines: list[str] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    extra: dict = field(default_factory=dict)


def percentile_in_peers(value, peer_values: pd.Series, higher_is_better: bool = True) -> float | None:
    """Where `value` sits among peers, 0-100. Ties count half (mid-rank), so
    a company in the exact middle scores 50. Returns None if no data."""
    s = pd.to_numeric(peer_values, errors="coerce").dropna()
    if pd.isna(value) or len(s) < 2:
        return None
    below = (s < value).sum()
    equal = (s == value).sum()
    pct = (below + 0.5 * equal) / len(s) * 100
    return pct if higher_is_better else 100 - pct


def describe_pct(p: float) -> str:
    if p >= 75: return "top quartile"
    if p >= 50: return "above median"
    if p >= 25: return "below median"
    return "bottom quartile"
