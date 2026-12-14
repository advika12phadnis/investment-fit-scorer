"""Portfolio fit: combine the pillars using a portfolio's mandate.

Steps:
  1. Hard screens (market cap, leverage, yield) -- fail any and it's out.
  2. Weighted pillar score, re-weighted over the pillars that could be rated.
  3. Concentration: would adding the name breach the sector cap, and does it
     make the portfolio's bloc exposure more or less balanced?
  4. Verdict from the mandate's cutoffs.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import yaml

from .pillars import PillarResult
from .pillars.multipolar import diversification, load_blocs

ROOT = Path(__file__).resolve().parents[1]
PILLAR_KEYS = {"Sector KPIs": "sector_kpis", "Say vs. do": "say_do", "MVV": "mvv",
               "Multipolar": "multipolar", "Valuation": "valuation"}


def load_portfolio(name: str) -> dict:
    path = ROOT / "config" / "portfolios" / f"{name}.yaml"
    if not path.exists():
        options = [p.stem for p in (ROOT / "config" / "portfolios").glob("*.yaml")]
        raise FileNotFoundError(f"No portfolio '{name}'. Options: {', '.join(options)}")
    return yaml.safe_load(path.read_text())


@dataclass
class FitResult:
    score: float | None
    verdict: str
    screen_notes: list[str] = field(default_factory=list)
    portfolio_notes: list[str] = field(default_factory=list)
    weights_used: dict = field(default_factory=dict)


def hard_screens(row: pd.Series, screens: dict) -> list[str]:
    fails = []
    checks = [
        ("market_cap_usd_min",  "market_cap_usd",  lambda v, t: v >= t, "market cap ${v:,.0f}m below ${t:,.0f}m minimum"),
        ("net_debt_ebitda_max", "net_debt_ebitda", lambda v, t: v <= t, "net debt/EBITDA {v:.1f}x above {t:.1f}x cap"),
        ("dividend_yield_min",  "dividend_yield",  lambda v, t: v >= t, "dividend yield {v:.1f}% below {t:.1f}% minimum"),
    ]
    for key, fld, ok, msg in checks:
        if key in screens and fld in row and pd.notna(row[fld]) and not ok(row[fld], screens[key]):
            fails.append(msg.format(v=row[fld], t=screens[key]))
    return fails


def portfolio_effects(sector: str, bloc_mix: dict, pf: dict) -> tuple[float, list[str]]:
    """Return (score adjustment, notes) from adding the name at new_position_weight."""
    lim, notes, adj = pf["limits"], [], 0.0
    w_new = lim["new_position_weight"]
    holdings = pf.get("holdings", [])
    total = sum(h["weight"] for h in holdings) or 1.0

    # sector concentration, after scaling the book to make room for the new name
    cur = sum(h["weight"] for h in holdings if h["sector"] == sector) / total
    after = (cur + w_new) / (1 + w_new)
    if after > lim["sector_max"]:
        adj -= 10
        notes.append(f"{sector} weight {cur:.0%} -> {after:.0%}, above {lim['sector_max']:.0%} cap (-10)")
    else:
        notes.append(f"{sector} weight {cur:.0%} -> {after:.0%}, within {lim['sector_max']:.0%} cap")

    # bloc exposure: portfolio revenue-weighted bloc mix, before and after
    if bloc_mix:
        n = len(load_blocs()["blocs"])
        before: dict[str, float] = {}
        for h in holdings:
            for b, v in h["bloc_mix"].items():
                before[b] = before.get(b, 0) + v * h["weight"] / total
        after_mix = {b: (before.get(b, 0) + w_new * bloc_mix.get(b, 0)) / (1 + w_new)
                     for b in set(before) | set(bloc_mix)}
        d0, d1 = diversification(before, n), diversification(after_mix, n)
        bonus = max(-5.0, min(5.0, (d1 - d0) * 3))       # one 2% position moves diversity only slightly, so scaled up
        adj += bonus
        top_b, top_v = max(after_mix.items(), key=lambda x: x[1])
        direction = "more" if d1 > d0 else "less"
        notes.append(f"bloc balance gets {direction} diverse ({d0:.1f} -> {d1:.1f}) ({bonus:+.1f})")
        if top_v > lim["bloc_max"]:
            adj -= 5
            notes.append(f"{top_b} exposure {top_v:.0%} above {lim['bloc_max']:.0%} limit (-5)")
    return adj, notes


def combine(pillars: list[PillarResult], row: pd.Series, sector: str, bloc_mix: dict, pf: dict) -> FitResult:
    fails = hard_screens(row, pf.get("hard_screens", {}))
    if fails:
        return FitResult(None, "Doesn't fit (fails hard screen)", screen_notes=fails)

    weights = pf["pillar_weights"]
    rated = [(p, weights[PILLAR_KEYS[p.name]]) for p in pillars if p.score is not None]
    if not rated:
        return FitResult(None, "Can't score: no pillar had data")
    wsum = sum(w for _, w in rated)
    base = sum(p.score * w for p, w in rated) / wsum
    used = {p.name: w / wsum for p, w in rated}

    adj, notes = portfolio_effects(sector, bloc_mix, pf)
    final = max(0.0, min(100.0, base + adj))
    cut = pf["verdict_cutoffs"]
    verdict = ("Strong fit" if final >= cut["strong_fit"] else "Fit" if final >= cut["fit"]
               else "Watchlist" if final >= cut["watchlist"] else "Doesn't fit")
    return FitResult(final, verdict, screen_notes=["all hard screens passed"],
                     portfolio_notes=notes, weights_used=used)
