"""Piotroski F-score (Piotroski, 2000, "Value Investing: The Use of Historical
Financial Statement Information to Separate Winners from Losers").

Nine pass/fail signals comparing this fiscal year with last year. Among cheap
stocks, high scores (7-9) did much better than low scores (0-3), so it's used
here to tell real value from value traps.
"""
from __future__ import annotations

import pandas as pd


def _ok(*vals) -> bool:
    return all(pd.notna(v) for v in vals)


def fscore(row: pd.Series) -> tuple[int | None, int, list[str]]:
    """Return (score, signals available, explanation lines)."""
    r = row
    tests = [
        ("profitable (ROA > 0)",            (r.get("roa"),),                               lambda a: a > 0),
        ("positive operating cash flow",    (r.get("cfo"),),                               lambda a: a > 0),
        ("ROA improving",                   (r.get("roa"), r.get("roa_py")),               lambda a, b: a > b),
        ("cash flow > net income",          (r.get("cfo"), r.get("net_income")),           lambda a, b: a > b),
        ("leverage falling",                (r.get("lt_debt"), r.get("total_assets"),
                                             r.get("lt_debt_py"), r.get("total_assets_py")),
                                                                                           lambda a, b, c, d: a / b < c / d),
        ("liquidity improving",             (r.get("current_ratio"), r.get("current_ratio_py")), lambda a, b: a > b),
        ("no new shares issued",            (r.get("shares_out"), r.get("shares_out_py")), lambda a, b: a <= b),
        ("gross margin improving",          (r.get("gross_margin"), r.get("gross_margin_py")), lambda a, b: a > b),
        ("asset turnover improving",        (r.get("asset_turnover"), r.get("asset_turnover_py")), lambda a, b: a > b),
    ]
    score, n, passed, failed = 0, 0, [], []
    for label, vals, test in tests:
        if not _ok(*vals):
            continue
        n += 1
        if test(*vals):
            score += 1
            passed.append(label)
        else:
            failed.append(label)
    if n == 0:
        return None, 0, ["no prior-year financials -- F-score not available"]
    lines = [f"passed: {', '.join(passed) or 'none'}", f"failed: {', '.join(failed) or 'none'}"]
    return score, n, lines
