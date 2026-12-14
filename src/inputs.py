"""Inputs that don't come from Bloomberg: climate commitments, hand-collected
low-carbon capex, and mission/vision/values text.

Live mode reads from data/ (files you build from public sources) and, for MVV,
from your private database in data/private/ if it's there. Mock mode reads the
synthetic files in data/sample/.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def _read(path: Path) -> pd.DataFrame | None:
    return pd.read_csv(path, comment="#") if path.exists() else None


def load_commitments(mock: bool) -> pd.DataFrame | None:
    return _read((DATA / "sample" if mock else DATA) / "commitments.csv")


def load_lowcarbon_capex(mock: bool) -> pd.DataFrame | None:
    return _read((DATA / "sample" if mock else DATA) / "lowcarbon_capex.csv")


def load_mvv(mock: bool) -> pd.DataFrame | None:
    """Return a table with columns: ticker, company, mission, source.

    Live mode looks for your private MVV database first (any .xlsx in
    data/private/ whose name starts with 'MVV'), then data/mvv_public.csv.
    The private folder is git-ignored, so it never reaches GitHub.
    """
    if mock:
        df = _read(DATA / "sample" / "mvv_sample.csv")
    else:
        private = sorted((DATA / "private").glob("MVV*.xlsx"))
        df = pd.read_excel(private[-1]) if private else _read(DATA / "mvv_public.csv")
    if df is None:
        return None
    df = df.dropna(how="all")
    cols = {c: str(c).lower() for c in df.columns}
    pick = lambda key: next((c for c, low in cols.items() if key in low), None)  # noqa: E731
    out = pd.DataFrame({
        "ticker":  df[pick("ticker")],
        "company": df[pick("company")] if pick("company") else None,
        "mission": df[pick("mission")],
        "source":  df[pick("source")] if pick("source") else None,
    })
    return out.dropna(subset=["ticker", "mission"])


def load_mvv_notes() -> dict:
    """Optional per-company notes: purpose keywords (for the capital-alignment
    check) and your contradictions score. See data/mvv_notes.yaml."""
    path = DATA / "mvv_notes.yaml"
    return (yaml.safe_load(path.read_text()) or {}) if path.exists() else {}
