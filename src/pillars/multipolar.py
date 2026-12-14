"""Multipolar pillar.

Thesis (THESIS.md): the world is already multipolar -- real competition, but deep
dependence through trade. Winners balance self-reliance where security matters
with openness where trade creates growth, and the strongest act as bridges that
can sell to all sides.

Score, 0-100:
  openness       40%  1 - HHI of revenue across blocs (scaled so perfectly even = 100)
  bridge         30%  60%: exposure to BOTH sides of the US-China split
                           = min(US share, China share) / full-credit level
                      40%: revenue from connector blocs (Gulf, India, SE Asia)
  self-reliance  30%  strategic sectors only: home-bloc revenue share / full-credit
                      level. A PROXY -- real local production needs segment asset
                      data (roadmap). Non-strategic sectors: weight goes to the others.
  penalty             strategic sector with heavy one-sided revenue from the rival side
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from . import PillarResult

ROOT = Path(__file__).resolve().parents[2]


def load_blocs() -> dict:
    return yaml.safe_load((ROOT / "config" / "blocs.yaml").read_text())


def to_blocs(segments: pd.DataFrame, cfg: dict) -> tuple[dict[str, float], float]:
    """Map geographic segment revenue to bloc shares. Returns (mix, unallocated share)."""
    if segments is None or segments.empty:
        return {}, 1.0
    total = segments["value"].sum()
    mix: dict[str, float] = {}
    unalloc = 0.0
    for _, r in segments.iterrows():
        name = str(r["segment"]).lower()
        bloc = next((b for b, keys in cfg["blocs"].items() if any(k in name for k in keys)), None)
        if bloc:
            mix[bloc] = mix.get(bloc, 0) + r["value"] / total
        else:
            unalloc += r["value"] / total
    return mix, unalloc


def diversification(mix: dict[str, float], n_blocs: int) -> float:
    if not mix:
        return 0.0
    s = sum(mix.values())
    hhi = sum((v / s) ** 2 for v in mix.values())
    return (1 - hhi) / (1 - 1 / n_blocs) * 100      # 100 = perfectly even across all blocs


def bridge_score(us_share: float, china_share: float, connector_share: float,
                 full_credit: float = 0.20) -> float:
    """How well a company bridges the US-China split, 0-100.

    Part 1 (60%): the SMALLER of its US and China revenue shares, divided by
                  full_credit and capped at 1. Real business on both sides = high.
    Part 2 (40%): revenue from connector blocs (Gulf, India, SE Asia), same scaling.

    Examples (full_credit = 20%):
      US 45%, China 20%, connectors 10%  ->  0.6*1.0 + 0.4*0.5  = 80
      US 100%, China 0%, connectors 0%   ->  0.6*0   + 0.4*0    = 0
      US 30%, China 7%,  connectors 12%  ->  0.6*0.35 + 0.4*0.6 = 45
    """
    both_sides = min(1.0, min(us_share, china_share) / full_credit)
    connectors = min(1.0, connector_share / full_credit)
    return (0.6 * both_sides + 0.4 * connectors) * 100


def home_bloc(country: str, cfg: dict) -> str | None:
    for bloc, names in cfg["home_bloc"].items():
        if str(country).strip() in names:
            return bloc
    return None


def score(ticker: str, ref_row: pd.Series, geo_segments: pd.DataFrame, strategic: bool) -> PillarResult:
    cfg = load_blocs()
    res = PillarResult("Multipolar", None)
    mix, unalloc = to_blocs(geo_segments, cfg)
    if not mix:
        res.flags.append("no geographic segment data -- pillar not rated")
        return res

    cap = lambda x: min(1.0, x)                                  # noqa: E731
    us_side, cn_side = cfg["sides"]
    full = cfg["bridge_full_credit"]

    openness = diversification(mix, len(cfg["blocs"]))
    connector_share = sum(mix.get(b, 0) for b in cfg["connectors"])
    bridge = bridge_score(mix.get(us_side, 0), mix.get(cn_side, 0), connector_share, full)

    parts = [(openness, 0.4), (bridge, 0.3)]
    home = home_bloc(ref_row.get("country"), cfg)
    if strategic:
        home_share = mix.get(home, 0) if home else 0
        self_rel = cap(home_share / cfg["self_reliance_full_credit"]) * 100
        parts.append((self_rel, 0.3))
    sc = sum(v * w for v, w in parts) / sum(w for _, w in parts)

    mix_txt = ", ".join(f"{b} {v:.0%}" for b, v in sorted(mix.items(), key=lambda x: -x[1]))
    res.lines.append(f"revenue by bloc  {mix_txt}" + (f"  ({unalloc:.0%} unallocated)" if unalloc > 0.05 else ""))
    res.lines.append(f"openness        {openness:5.0f}  spread of revenue across blocs")
    res.lines.append(f"bridge          {bridge:5.0f}  US {mix.get(us_side, 0):.0%} / China {mix.get(cn_side, 0):.0%},"
                     f" connectors {connector_share:.0%}")
    if strategic:
        res.lines.append(f"self-reliance   {self_rel:5.0f}  home bloc ({home or 'unknown'}) {home_share:.0%} of revenue"
                         " [strategic sector; revenue proxy]")
    else:
        res.lines.append("self-reliance      --  not a strategic sector, weight moved to openness/bridge")

    # One-sided dependence on the rival, where security matters
    if strategic and home in (us_side, cn_side):
        rival = cn_side if home == us_side else us_side
        r_share = mix.get(rival, 0)
        if r_share > cfg["rival_dependence_threshold"]:
            penalty = 10 + 40 * (r_share - cfg["rival_dependence_threshold"])
            sc -= penalty
            res.flags.append(f"{r_share:.0%} of revenue from the rival side in a strategic sector -- "
                             f"export-control risk (-{penalty:.0f})")

    if unalloc > 0.25:
        res.flags.append("over 25% of revenue couldn't be mapped to a bloc -- extend blocs.yaml")
    res.score = max(0.0, min(100.0, sc))
    res.extra["bloc_mix"] = mix
    return res
