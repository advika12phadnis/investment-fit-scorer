"""Valuation pillar: cheap or expensive relative to sector peers (lower multiple = better).

Which multiples are used depends on the sector (sectors.yaml -> valuation).
Tech uses PEG instead of P/E, so a high P/E backed by high growth isn't penalized."""
from __future__ import annotations

import pandas as pd

from . import PillarResult, percentile_in_peers

DEFAULT = ["ev_ebitda", "pe_forward"]


def score(ticker: str, peer_df: pd.DataFrame, multiples: list[str] | None = None) -> PillarResult:
    res = PillarResult("Valuation", None)
    scores = []
    for m in multiples or DEFAULT:
        if m not in peer_df.columns:
            continue
        val = peer_df.loc[ticker, m]
        p = percentile_in_peers(val, peer_df[m], higher_is_better=False)
        if p is None:
            continue
        scores.append(p)
        med = pd.to_numeric(peer_df[m], errors="coerce").median()
        rel = "cheaper than" if val < med else "richer than"
        res.lines.append(f"{m:<16} {val:>7.1f}x ({rel} peer median {med:.1f}x)")
    if scores:
        res.score = sum(scores) / len(scores)
    return res
