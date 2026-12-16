"""Valuation pillar: is the price fair for what the business earns on its capital?

1. JUSTIFIED MULTIPLE (McKinsey "Valuation"; Damodaran)
   What the company should trade at, from how much it earns on its capital
   (return) versus what that capital costs (discount rate), over two stages:
   a high-growth phase, then long-run growth. Per sector (sectors.yaml):
     ev_ic : EV / invested capital   return = ROIC, discount = WACC
     pb    : price / book            return = ROE,  discount = cost of equity
     pe    : forward P/E             return = ROE,  discount = cost of equity
   upside = justified / actual - 1   ->   score = 50 + 100 x upside (clipped +/-50%)

2. VALUE-TRAP CHECK: Piotroski F-score (see piotroski.py). If the stock looks
   undervalued but the F-score is weak, the score is capped at 50.

If the justified multiple can't be computed (missing data, or returns below
growth), it falls back to a peer comparison: quality rank - price rank.
Negative or zero multiples (loss-makers) are treated as not meaningful.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from . import PillarResult, percentile_in_peers
from .piotroski import fscore

ROOT = Path(__file__).resolve().parents[2]
METHOD = {   # justified type -> (actual multiple column, return field, discount field, label)
    "ev_ic": ("ev_ic", "roic", "wacc", "EV/invested capital"),
    "pb":    ("pb", "roe", "cost_equity", "P/B"),
    "pe":    ("pe_forward", "roe", "cost_equity", "forward P/E"),
}


def load_assumptions() -> dict:
    return yaml.safe_load((ROOT / "config" / "valuation.yaml").read_text())


def justified_pe(ret: float, disc: float, g_high: float, years: int, g_long: float) -> float | None:
    """Value of $1 of next year's earnings (i.e. a justified P/E).

    Each year the company reinvests what it needs to grow at g, which at a
    return of `ret` costs g/ret of earnings, and pays out the rest:
        payout = 1 - g / ret
    High growth for `years`, then long-run growth forever (Gordon growth).
    With years = 0 this is the value-driver formula (1 - g/ret) / (disc - g).
    """
    if ret <= 0 or disc <= g_long:
        return None
    pv, earnings = 0.0, 1.0
    for t in range(1, years + 1):
        pv += earnings * max(0.0, 1 - g_high / ret) / (1 + disc) ** t
        earnings *= 1 + g_high
    terminal = earnings * max(0.0, 1 - g_long / ret) / (disc - g_long)
    return pv + terminal / (1 + disc) ** years


def justified_multiple(kind: str, row: pd.Series, a: dict) -> float | None:
    _, ret_f, disc_f, _ = METHOD[kind]
    ret, disc, growth = row.get(ret_f), row.get(disc_f), row.get("revenue_cagr_3y")
    if any(pd.isna(x) for x in (ret, disc)):
        return None
    ret, disc = ret / 100, disc / 100
    g_high = min(max((growth if pd.notna(growth) else 0) / 100, 0.0), a["max_high_growth"])
    pe = justified_pe(ret, disc, g_high, a["high_growth_years"], a["long_run_growth"])
    if pe is None:
        return None
    # P/E is per $ of earnings; P/B and EV/IC are per $ of capital, which earns `ret`
    return pe if kind == "pe" else pe * ret


def _rank_gap(ticker, peer_df, val_spec, kpi_spec, res) -> float | None:
    """Fallback: quality rank - price rank vs. peers."""
    valid = lambda s: pd.to_numeric(s, errors="coerce").where(lambda x: x > 0)   # noqa: E731
    price = [percentile_in_peers(valid(peer_df[m]).get(ticker), valid(peer_df[m]))
             for m in val_spec.get("multiples", []) if m in peer_df.columns]
    price = [p for p in price if p is not None]
    qual = [percentile_in_peers(peer_df.loc[ticker, q], peer_df[q], kpi_spec.get(q, {}).get("higher_is_better", True))
            for q in val_spec.get("quality", []) if q in peer_df.columns]
    qual = [q for q in qual if q is not None]
    if not price:
        return None
    if not qual:
        return 100 - sum(price) / len(price)
    gap = sum(qual) / len(qual) - sum(price) / len(price)
    res.lines.append(f"fallback         quality rank {sum(qual)/len(qual):.0f} - price rank "
                     f"{sum(price)/len(price):.0f} = {gap:+.0f}")
    return 50 + gap / 2


def score(ticker: str, peer_df: pd.DataFrame, val_spec: dict, kpi_spec: dict) -> PillarResult:
    res = PillarResult("Valuation", None)
    a = {**load_assumptions(), **(val_spec.get("assumptions") or {})}   # sector overrides
    row = peer_df.loc[ticker]
    kind = val_spec.get("justified")
    upside = None

    if kind in METHOD:
        col, ret_f, disc_f, label = METHOD[kind]
        actual = row.get(col)
        just = justified_multiple(kind, row, a)
        if pd.notna(actual) and actual > 0 and just is not None and just > 0:
            upside = just / actual - 1
            u = max(-a["upside_clip"], min(a["upside_clip"], upside))
            res.score = 50 + 100 * u
            res.lines.append(f"{label:<20} actual {actual:.1f}x  vs. justified {just:.1f}x  "
                             f"-> {upside:+.0%} {'under' if upside > 0 else 'over'}valued")
            res.lines.append(f"inputs               {ret_f.upper()} {row.get(ret_f):.1f}% vs. "
                             f"{'WACC' if disc_f == 'wacc' else 'cost of equity'} {row.get(disc_f):.1f}%, "
                             f"growth {min(max(row.get('revenue_cagr_3y', 0), 0), a['max_high_growth']*100):.0f}% "
                             f"for {a['high_growth_years']} yrs then {a['long_run_growth']:.0%}")
        elif pd.notna(actual) and actual <= 0:
            res.lines.append(f"{label:<20} n/m (negative -- not meaningful)")

    if res.score is None:
        fb = _rank_gap(ticker, peer_df, val_spec, kpi_spec, res)
        if fb is None:
            res.flags.append("no meaningful valuation data -- pillar not rated")
            return res
        res.score = max(0.0, min(100.0, fb))
        res.flags.append("justified multiple unavailable -- scored vs. peers instead")

    # Value-trap check
    f, n, lines = fscore(row)
    if f is not None:
        res.lines.append(f"Piotroski F-score    {f}/{n}" + ("  (strong)" if f >= 7 else "  (weak)" if f <= 3 else ""))
        for l in lines:
            res.lines.append(f"    {l}")
        looks_cheap = (upside is not None and upside > 0.10) or (upside is None and res.score > 55)
        if looks_cheap and f <= a["fscore_trap_max"]:
            res.score = min(res.score, 50.0)
            res.flags.append(f"looks undervalued but F-score {f}/{n} -- likely value trap, capped at 50")
    return res
