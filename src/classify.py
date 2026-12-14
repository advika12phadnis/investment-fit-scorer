"""Map a company to one of the sector buckets in sectors.yaml and find its peers."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_sectors() -> dict:
    return yaml.safe_load((ROOT / "config" / "sectors.yaml").read_text())


def sector_of(gics_industry: str, sectors: dict) -> str | None:
    """Return the bucket whose GICS industry list contains this industry."""
    if not isinstance(gics_industry, str):
        return None
    for bucket, spec in sectors.items():
        if gics_industry.strip().lower() in (g.lower() for g in spec["gics_industries"]):
            return bucket
    return None


def add_sector_column(ref: pd.DataFrame, sectors: dict) -> pd.DataFrame:
    ref = ref.copy()
    ref["sector"] = ref["gics_industry"].map(lambda g: sector_of(g, sectors))
    return ref


def peers(ref: pd.DataFrame, ticker: str) -> pd.DataFrame:
    """All companies in the same bucket, including the company itself
    (percentiles are computed with the company inside its peer group)."""
    return ref[ref["sector"] == ref.loc[ticker, "sector"]]
