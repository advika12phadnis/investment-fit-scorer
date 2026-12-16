"""Data layer: where every number comes from.

Two interchangeable sources with the same methods:

  BloombergSource -- live pulls through xbbg (Bloomberg's BDP/BDH/BDS in Python).
                     Needs a running Terminal on the same machine.
  MockSource      -- reads the SYNTHETIC files in data/sample/ so the tool runs
                     anywhere. Fictional companies, made-up numbers.

The rest of the code never knows which one it's talking to. That's the point:
scoring logic stays the same whether data is real or fake.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_fields() -> dict:
    """Flatten fields.yaml into {internal_name: spec} for bdp-style fields."""
    cfg = yaml.safe_load((ROOT / "config" / "fields.yaml").read_text())
    flat = {}
    for group in ("reference", "kpis", "valuation", "esg", "financials"):
        flat.update(cfg[group])
    return flat, cfg["segments"]


def load_prior_spec() -> tuple[dict, dict]:
    """Financial fields to pull again for the prior fiscal year, and the override."""
    cfg = yaml.safe_load((ROOT / "config" / "fields.yaml").read_text())
    return cfg["financials"], cfg["financials_prior_override"]


class MockSource:
    """Synthetic data. Same interface as BloombergSource."""

    is_mock = True

    def __init__(self):
        d = ROOT / "data" / "sample"
        if not (d / "reference.csv").exists():
            raise FileNotFoundError("No sample data. Run: python scripts/make_sample_data.py")
        self.ref = pd.read_csv(d / "reference.csv").set_index("ticker")
        self.geo = pd.read_csv(d / "geo_segments.csv")
        self.prod = pd.read_csv(d / "product_segments.csv")

    def universe(self) -> list[str]:
        return list(self.ref.index)

    def bdp(self, tickers: list[str]) -> pd.DataFrame:
        missing = [t for t in tickers if t not in self.ref.index]
        if missing:
            raise KeyError(f"Not in sample data: {missing}. Mock mode only knows the fictional "
                           f"DEMO companies -- try one of: {', '.join(self.ref.index[:6])} ...")
        return self.ref.loc[tickers].copy()

    def bds_segments(self, ticker: str, kind: str) -> pd.DataFrame:
        df = self.geo if kind == "geo" else self.prod
        return df[df.ticker == ticker][["segment", "value"]].reset_index(drop=True)


class BloombergSource:
    """Live Bloomberg data via xbbg. Run on your Terminal machine."""

    is_mock = False

    def __init__(self):
        try:
            from xbbg import blp  # imported here so mock mode doesn't need xbbg
        except ImportError as e:
            raise ImportError("Live mode needs xbbg + blpapi: pip install xbbg "
                              "(and blpapi from Bloomberg's index). Or run with --mock.") from e
        self.blp = blp
        self.fields, self.seg_fields = load_fields()

    def universe(self) -> list[str]:
        path = ROOT / "data" / "universe.csv"
        if not path.exists():
            raise FileNotFoundError("Create data/universe.csv (one 'ticker' column, Bloomberg "
                                    "tickers like 'TTE FP Equity'). See data/universe_example.csv.")
        return pd.read_csv(path, comment="#")["ticker"].dropna().tolist()

    def bdp(self, tickers: list[str]) -> pd.DataFrame:
        """Pull every bdp field for the tickers, renamed to internal names.

        Fields that share the same override are pulled together, which is
        how BDP works: one call per override set.
        """
        groups: dict[tuple, dict[str, str]] = {}
        for name, spec in self.fields.items():
            key = tuple(sorted((spec.get("override") or {}).items()))
            groups.setdefault(key, {})[spec["bbg"]] = name

        frames = []
        for override_items, mnem_to_name in groups.items():
            raw = self.blp.bdp(tickers=tickers, flds=list(mnem_to_name), **dict(override_items))
            raw.columns = [c.upper() for c in raw.columns]          # xbbg lowercases columns
            frames.append(raw.rename(columns=mnem_to_name))
        # Prior fiscal year for the financials (Piotroski + QMJ growth), suffix _py
        fin, prior_override = load_prior_spec()
        mnem_to_py = {spec["bbg"]: f"{name}_py" for name, spec in fin.items()}
        raw = self.blp.bdp(tickers=tickers, flds=list(mnem_to_py), **prior_override)
        raw.columns = [c.upper() for c in raw.columns]
        frames.append(raw.rename(columns=mnem_to_py))

        out = pd.concat(frames, axis=1).reindex(tickers)
        for col in out.columns:                                      # numbers as numbers
            if col not in ("name", "gics_sector", "gics_industry", "country"):
                out[col] = pd.to_numeric(out[col], errors="coerce")
        return out

    def bds_segments(self, ticker: str, kind: str) -> pd.DataFrame:
        """Segment revenue table via BDS. Column names vary -- this picks the
        first text column as the segment name and the last numeric as value.
        CHECK this against what your Terminal returns the first time you run it."""
        spec = self.seg_fields["geo_revenue" if kind == "geo" else "product_revenue"]
        raw = self.blp.bds(ticker, spec["bbg"], **(spec.get("override") or {}))
        if raw is None or raw.empty:
            return pd.DataFrame(columns=["segment", "value"])
        text_cols = [c for c in raw.columns if raw[c].dtype == object]
        num_cols = [c for c in raw.columns if pd.api.types.is_numeric_dtype(raw[c])]
        if not text_cols or not num_cols:
            return pd.DataFrame(columns=["segment", "value"])
        return pd.DataFrame({"segment": raw[text_cols[0]], "value": raw[num_cols[-1]]}).reset_index(drop=True)


def get_source(mock: bool):
    return MockSource() if mock else BloombergSource()
