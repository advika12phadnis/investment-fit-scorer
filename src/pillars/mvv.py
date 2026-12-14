"""MVV pillar: does the company live its stated mission, vision and values?

Built on the 'core ideology vs. practice' lens from Jim Collins (Built to Last).
Four sub-scores on a 1-5 scale, averaged and mapped to 0-100:

  specificity        (auto)  Is the stated purpose concrete -- dated, measurable,
                             naming real markets -- or generic filler?
  capital alignment  (data)  Does revenue go where the purpose says? Share of
                             segment revenue matching your purpose keywords.
  contradictions     (you)   Your judgment: retreats, scandals, divestments that
                             cut against the purpose. 5 = none found, 1 = serious.
                             Optional -- set in data/mvv_notes.yaml.
  consistency flags  (auto)  Warnings when the pieces disagree.

Anything missing is left out and the average uses what's there.
"""
from __future__ import annotations

import re

import pandas as pd

from . import PillarResult

QUANT = re.compile(r"\b\d+(\.\d+)?\s?(%|percent|gw|mw|mt|million|billion|bn)\b|\b20[2-6]\d\b", re.I)
GENERIC = re.compile(r"excellence|integrity|value for|stakeholder|passion|innovation|respect|"
                     r"better (world|future)|world-class|committed to|strive", re.I)


def specificity(text: str) -> tuple[int, str]:
    q = len(QUANT.findall(text))
    g = len(GENERIC.findall(text))
    if q >= 3: s = 5
    elif q == 2: s = 4
    elif q == 1: s = 3
    elif g >= 2: s = 1
    else: s = 2
    return s, f"{q} dated/measurable claims, {g} generic phrases"


def capital_alignment(segments: pd.DataFrame, keywords: list[str]) -> tuple[int, str] | None:
    if segments is None or segments.empty or not keywords:
        return None
    total = segments["value"].sum()
    if total <= 0:
        return None
    pat = re.compile("|".join(re.escape(k) for k in keywords), re.I)
    share = segments.loc[segments["segment"].str.contains(pat, na=False), "value"].sum() / total
    cuts = [(0.50, 5), (0.30, 4), (0.15, 3), (0.05, 2)]
    s = next((sc for cut, sc in cuts if share >= cut), 1)
    return s, f"{share:.0%} of segment revenue in purpose-linked businesses ({', '.join(keywords)})"


def score(ticker: str, mvv: pd.DataFrame | None, notes: dict, product_segments: pd.DataFrame,
          quadrant: str | None) -> PillarResult:
    res = PillarResult("MVV", None)
    subs = []
    row = None
    if mvv is not None:
        match = mvv[mvv["ticker"].astype(str).str.strip() == ticker]
        row = match.iloc[0] if len(match) else None

    if row is not None:
        s, why = specificity(str(row["mission"]))
        subs.append(s)
        res.lines.append(f"specificity        {s}/5 (auto)  {why}")
    else:
        res.flags.append("company not in MVV database -- specificity not rated")

    note = notes.get(ticker, {}) or {}
    ca = capital_alignment(product_segments, note.get("purpose_keywords", []))
    if ca:
        subs.append(ca[0])
        res.lines.append(f"capital alignment  {ca[0]}/5 (data)  {ca[1]}")
    else:
        res.lines.append("capital alignment  --  add purpose_keywords in data/mvv_notes.yaml to rate")

    c = note.get("contradictions")
    if c:
        subs.append(int(c["score"]))
        res.lines.append(f"contradictions     {c['score']}/5 (you)   {c.get('why', '')}")

    # consistency checks: where the pieces disagree
    if row is not None and ca and subs[0] >= 4 and ca[0] <= 2:
        res.flags.append("purpose is specific but revenue isn't following it")
    if c and int(c["score"]) >= 4 and quadrant == "Talk ahead of action":
        res.flags.append("you rated few contradictions, but say-vs-do shows talk ahead of action -- recheck")

    if subs:
        res.score = (sum(subs) / len(subs) - 1) / 4 * 100
    return res
