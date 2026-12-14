"""Score how well a company fits a portfolio mandate.

Usage:
  python fit.py "TTE FP Equity" --portfolio long_term_quality      # live Bloomberg
  python fit.py "NWND DEMO Equity" --mock                           # synthetic demo
  python fit.py "NWND DEMO Equity" --mock --portfolio all           # every mandate
  python fit.py --mock --list                                       # demo tickers
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src import bbg, classify, inputs
from src.fit import combine, load_portfolio
from src.pillars import kpi, multipolar, mvv, say_do, valuation

WIDTH = 92


def run(ticker: str, portfolios: list[str], mock: bool) -> None:
    src = bbg.get_source(mock)
    sectors = classify.load_sectors()

    universe = src.universe()
    tickers = list(dict.fromkeys([ticker] + universe))       # company first, no duplicates
    ref = classify.add_sector_column(src.bdp(tickers), sectors)
    if {"revenue_cagr_3y", "ebitda_margin"} <= set(ref.columns):        # derived KPI
        ref["rule_of_40"] = ref["revenue_cagr_3y"] + ref["ebitda_margin"]
    row = ref.loc[ticker]
    sector = row["sector"]
    if sector is None:
        sys.exit(f"{ticker}: GICS industry '{row['gics_industry']}' isn't in any bucket in sectors.yaml.")

    peer_df = classify.peers(ref, ticker)
    geo = src.bds_segments(ticker, "geo")
    prod = src.bds_segments(ticker, "product")

    sd = say_do.score(ticker, peer_df, inputs.load_commitments(mock), inputs.load_lowcarbon_capex(mock))
    pillars = [
        kpi.score(ticker, peer_df, sectors[sector]),
        sd,
        mvv.score(ticker, inputs.load_mvv(mock), inputs.load_mvv_notes(), prod, sd.extra.get("quadrant")),
        multipolar.score(ticker, row, geo, sectors[sector].get("strategic", False)),
        valuation.score(ticker, peer_df, sectors[sector].get("valuation")),
    ]
    bloc_mix = pillars[3].extra.get("bloc_mix", {})

    if mock:
        print("\n  ** MOCK MODE: fictional company, synthetic numbers. For demonstration only. **")
    print("\n" + "=" * WIDTH)
    print(f"{row.get('name', ticker)} ({ticker})  |  {sector} > {row['gics_industry']}  |  "
          f"{len(peer_df) - 1} peers")
    print("=" * WIDTH)
    for p in pillars:
        s = f"{p.score:5.0f}" if p.score is not None else "  n/r"
        print(f"\n{p.name:<14}{s}")
        for line in p.lines:
            print(f"    {line}")
        for f in p.flags:
            print(f"    ! {f}")

    for name in portfolios:
        pf = load_portfolio(name)
        fit = combine(pillars, row, sector, bloc_mix, pf)
        print("\n" + "-" * WIDTH)
        print(f"PORTFOLIO: {pf['name']}")
        if fit.weights_used:
            print("    weights  " + ", ".join(f"{k} {v:.0%}" for k, v in fit.weights_used.items()))
        for n in fit.screen_notes:
            print(f"    screens  {n}")
        for n in fit.portfolio_notes:
            print(f"    book     {n}")
        score_txt = f"{fit.score:.0f}" if fit.score is not None else "--"
        print(f"\n    FIT SCORE {score_txt}  ->  {fit.verdict}")
    print("=" * WIDTH + "\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ticker", nargs="?", help='Bloomberg ticker, e.g. "TTE FP Equity"')
    ap.add_argument("--portfolio", default="long_term_quality",
                    help="portfolio file name in config/portfolios, or 'all'")
    ap.add_argument("--mock", action="store_true", help="use synthetic sample data (no Terminal needed)")
    ap.add_argument("--list", action="store_true", help="list tickers in the universe")
    a = ap.parse_args()

    if a.list:
        print("\n".join(bbg.get_source(a.mock).universe()))
        return
    if not a.ticker:
        ap.error("give a ticker, or --list")
    pf_dir = Path(__file__).parent / "config" / "portfolios"
    names = sorted(p.stem for p in pf_dir.glob("*.yaml")) if a.portfolio == "all" else [a.portfolio]
    run(a.ticker.strip(), names, a.mock)


if __name__ == "__main__":
    main()
