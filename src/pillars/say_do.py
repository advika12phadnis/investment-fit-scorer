"""Say vs. do pillar: do a company's climate commitments match what it spends?

SAY (0-3) from the commitment text, scored by rules:
  3 = net zero / carbon neutral with a target year AND at least one quantified
      interim target (a % cut, GW, Mt...) with a year
  2 = either a dated net-zero target or a dated quantified target
  1 = climate language with nothing dated or measurable
  0 = nothing

DO (0-100) = where the company's low-carbon capex share sits among sector
peers (80%), plus Bloomberg environmental disclosure (20%). Disclosure gets a
small weight on purpose: it partly measures "say", not "do".

Quadrants (sector-relative):
  Credible leader      high say, high do
  Talk ahead of action high say, low do   <- the gap this tool exists to find
  Quiet doer           low say,  high do
  Laggard              low on both
"""
from __future__ import annotations

import re

import pandas as pd

from . import PillarResult, percentile_in_peers

YEAR = r"20[2-6]\d"
NET_ZERO = re.compile(rf"(net[\s-]?zero|carbon[\s-]?neutral|climate[\s-]?neutral|carbon neutrality).{{0,40}}?{YEAR}", re.I)
QUANT_TARGET = re.compile(rf"(\d+(\.\d+)?\s?(%|percent|gw|mt|million)).{{0,80}}?{YEAR}|{YEAR}.{{0,40}}?\d+(\.\d+)?\s?(%|gw|mt)", re.I)
VAGUE = re.compile(r"paris|climate|emission|sustainab|decarboni|footprint|carbon|green", re.I)


def say_score(text: str) -> tuple[int, str]:
    if not isinstance(text, str) or not text.strip():
        return 0, "no commitment found"
    nz = bool(NET_ZERO.search(text))
    qt = bool(QUANT_TARGET.search(text.replace(NET_ZERO.search(text).group(0), "") if nz else text))
    if nz and qt:
        return 3, "dated net-zero target + quantified interim target"
    if nz or qt:
        return 2, "dated net-zero target" if nz else "dated quantified target"
    if VAGUE.search(text):
        return 1, "climate language, nothing dated or measurable"
    return 0, "no climate commitment"


def score(ticker: str, peer_df: pd.DataFrame, commitments: pd.DataFrame | None,
          capex: pd.DataFrame | None) -> PillarResult:
    res = PillarResult("Say vs. do", None)
    if commitments is None and capex is None:
        res.flags.append("no commitments.csv or lowcarbon_capex.csv -- pillar not rated")
        return res

    # --- SAY, for the company and every peer (needed for the sector median)
    say = {}
    if commitments is not None:
        c = commitments.set_index("ticker")["commitment_text"]
        for t in peer_df.index:
            say[t] = say_score(c.get(t, ""))
    s_val, s_why = say.get(ticker, (0, "no commitment found"))
    sector_say_median = pd.Series([v for v, _ in say.values()]).median() if say else 0

    # --- DO
    do_parts = []
    if capex is not None:
        cap = capex.set_index("ticker")["lowcarbon_capex_pct"].reindex(peer_df.index)
        p = percentile_in_peers(cap.get(ticker), cap)
        if p is not None:
            do_parts.append((p, 0.8))
            res.lines.append(f"low-carbon capex {cap[ticker]:>5.0f}% of capex (peer median {cap.median():.0f}%)")
    if not do_parts:
        # Disclosure alone would score "say" twice, so without capex the pillar isn't rated.
        res.lines.append(f"say {s_val}/3: {s_why}")
        res.flags.append("no low-carbon capex for this company (or the metric doesn't fit its sector) -- not rated")
        return res
    if "env_disclosure" in peer_df.columns:
        p = percentile_in_peers(peer_df.loc[ticker, "env_disclosure"], peer_df["env_disclosure"])
        if p is not None:
            do_parts.append((p, 0.2))
    if not do_parts:
        res.lines.append(f"say {s_val}/3: {s_why}")
        res.flags.append("no 'do' data -- pillar not rated")
        return res
    do_pct = sum(p * w for p, w in do_parts) / sum(w for _, w in do_parts)

    # --- Quadrant (sector-relative) and score
    high_say = s_val >= 2 and s_val >= sector_say_median
    high_do = do_pct >= 50
    quadrant = {(True, True): "Credible leader", (True, False): "Talk ahead of action",
                (False, True): "Quiet doer", (False, False): "Laggard"}[(high_say, high_do)]
    res.score = 0.7 * do_pct + 0.3 * (s_val / 3 * 100)
    if quadrant == "Talk ahead of action":
        res.score -= 15
        res.flags.append("commitments run ahead of spending -- check for greenwashing")
    res.score = max(0.0, min(100.0, res.score))
    res.lines.insert(0, f"say {s_val}/3: {s_why} (sector median {sector_say_median:.0f})")
    res.lines.append(f"quadrant: {quadrant}")
    res.extra["quadrant"] = quadrant
    return res
