"""Sector KPI pillar: how good is the business, judged the way its sector is judged?

Two parts, both ranked against sector peers:
  1. Sector-specific KPIs (sectors.yaml) -- what matters in THIS sector.
  2. Quality core (quality.yaml) -- profitability, growth, safety and payout,
     from Asness, Frazzini & Pedersen's "Quality Minus Junk" (2019).
Pillar = (1 - w) x sector KPIs + w x quality core, w from quality.yaml.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from . import PillarResult, describe_pct, percentile_in_peers

ROOT = Path(__file__).resolve().parents[2]


def load_quality() -> dict:
    return yaml.safe_load((ROOT / "config" / "quality.yaml").read_text())


def _sector_part(ticker, peer_df, sector_spec, res) -> float | None:
    total, weight_used = 0.0, 0.0
    for kpi, rule in sector_spec["kpis"].items():
        if kpi not in peer_df.columns:
            res.flags.append(f"{kpi}: field missing from data")
            continue
        val = peer_df.loc[ticker, kpi]
        p = percentile_in_peers(val, peer_df[kpi], rule["higher_is_better"])
        if p is None:
            res.lines.append(f"  {kpi:<16} n/a")
            continue
        total += p * rule["weight"]
        weight_used += rule["weight"]
        med = pd.to_numeric(peer_df[kpi], errors="coerce").median()
        res.lines.append(f"  {kpi:<16} {val:>7.1f}  (peer median {med:.1f}, {describe_pct(p)})")
    return total / weight_used if weight_used else None


def _quality_core(ticker, peer_df, qcfg, res) -> float | None:
    comps = []
    for comp, metrics in qcfg["components"].items():
        ps = []
        for m, hib in metrics.items():
            if m in peer_df.columns:
                p = percentile_in_peers(peer_df.loc[ticker, m], peer_df[m], hib)
                if p is not None:
                    ps.append(p)
        if ps:
            c = sum(ps) / len(ps)
            comps.append(c)
            res.lines.append(f"  {comp:<16} {c:>7.0f}  ({', '.join(metrics)})")
        else:
            res.lines.append(f"  {comp:<16}     n/a")
    return sum(comps) / len(comps) if comps else None


def score(ticker: str, peer_df: pd.DataFrame, sector_spec: dict) -> PillarResult:
    res = PillarResult("Sector KPIs", None)
    qcfg = load_quality()
    w = qcfg["weight_in_pillar"]

    res.lines.append("sector-specific:")
    sector = _sector_part(ticker, peer_df, sector_spec, res)
    res.lines.append("quality core (Quality Minus Junk):")
    core = _quality_core(ticker, peer_df, qcfg, res)

    if sector is not None and core is not None:
        res.score = (1 - w) * sector + w * core
        res.lines.append(f"blend            {1-w:.0%} x {sector:.0f} + {w:.0%} x {core:.0f}")
    else:
        res.score = sector if sector is not None else core
    return res
