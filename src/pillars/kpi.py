"""Sector KPI pillar: score the company on its own sector's metrics vs. peers."""
from __future__ import annotations

import pandas as pd

from . import PillarResult, describe_pct, percentile_in_peers


def score(ticker: str, peer_df: pd.DataFrame, sector_spec: dict) -> PillarResult:
    res = PillarResult("Sector KPIs", None)
    total, weight_used = 0.0, 0.0
    for kpi, rule in sector_spec["kpis"].items():
        if kpi not in peer_df.columns:
            res.flags.append(f"{kpi}: field missing from data")
            continue
        val = peer_df.loc[ticker, kpi]
        p = percentile_in_peers(val, peer_df[kpi], rule["higher_is_better"])
        if p is None:
            res.lines.append(f"{kpi:<16} n/a")
            continue
        total += p * rule["weight"]
        weight_used += rule["weight"]
        peer_med = pd.to_numeric(peer_df[kpi], errors="coerce").median()
        res.lines.append(f"{kpi:<16} {val:>7.1f}  (peer median {peer_med:.1f}, {describe_pct(p)})")
    if weight_used > 0:
        res.score = total / weight_used          # re-weight over the KPIs we actually have
    return res
