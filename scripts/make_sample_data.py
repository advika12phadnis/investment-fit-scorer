"""Generate the SYNTHETIC sample data used by --mock mode.

Every company here is fictional and every number is made up (seeded random
noise around sector-typical levels). This exists only so anyone can run the
tool without a Bloomberg Terminal. Never mix these numbers with real data.

Run:  python scripts/make_sample_data.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.pillars.valuation import justified_multiple, load_assumptions  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "data" / "sample"
rng = np.random.default_rng(42)

# (ticker, name, sector bucket, GICS industry, country, home-ish geo mix, product mix)
COMPANIES = [
    # energy
    ("NWND DEMO Equity", "Northwind Energy",     "energy", "Oil, Gas & Consumable Fuels", "France",
     {"Europe": .35, "Middle East": .15, "Africa": .15, "North America": .15, "Asia Pacific": .20},
     {"Exploration & Production": .45, "Integrated Power": .20, "Refining & Chemicals": .35}),
    ("GULF DEMO Equity", "Gulfstream Petroleum",  "energy", "Oil, Gas & Consumable Fuels", "United States",
     {"United States": .70, "Europe": .10, "Asia Pacific": .20},
     {"Upstream": .60, "Downstream": .38, "Low Carbon Solutions": .02}),
    ("BRNT DEMO Equity", "Brent Crown plc",       "energy", "Oil, Gas & Consumable Fuels", "United Kingdom",
     {"Europe": .40, "United States": .30, "Asia Pacific": .20, "Africa": .10},
     {"Upstream": .55, "Customers & Products": .40, "Gas & Low Carbon": .05}),
    ("PRAI DEMO Equity", "Prairie Resources",     "energy", "Oil, Gas & Consumable Fuels", "Canada",
     {"North America": .95, "Asia Pacific": .05},
     {"Oil Sands": .80, "Conventional": .20}),
    ("FJRD DEMO Equity", "Fjord Energi ASA",      "energy", "Oil, Gas & Consumable Fuels", "Norway",
     {"Europe": .85, "United States": .10, "Brazil": .05},
     {"Exploration & Production": .75, "Renewables": .10, "Marketing": .15}),
    ("DRAG DEMO Equity", "Dragon Petrochem",      "energy", "Oil, Gas & Consumable Fuels", "China",
     {"China": .90, "Asia Pacific": .10},
     {"Refining": .60, "Chemicals": .30, "Upstream": .10}),
    # utilities
    ("CRST DEMO Equity", "Crestline Power",       "utilities", "Electric Utilities", "United States",
     {"United States": 1.0}, {"Regulated Utility": .70, "Renewables": .30}),
    ("ALPN DEMO Equity", "Alpine Grid SE",        "utilities", "Multi-Utilities", "Germany",
     {"Germany": .60, "Europe": .35, "United States": .05}, {"Networks": .55, "Renewables": .30, "Thermal Generation": .15}),
    ("SUNR DEMO Equity", "Sunrise Electric",      "utilities", "Electric Utilities", "Japan",
     {"Japan": .95, "Asia Pacific": .05}, {"Generation": .60, "Transmission": .40}),
    ("MERI DEMO Equity", "Meridian Utilities",    "utilities", "Multi-Utilities", "United Kingdom",
     {"United Kingdom": .70, "United States": .30}, {"Networks": .80, "Gas Distribution": .20}),
    ("PAMP DEMO Equity", "Pampas Energia",        "utilities", "Independent Power and Renewable Electricity Producers", "Brazil",
     {"Brazil": .85, "Latin America": .15}, {"Hydro": .60, "Wind & Solar": .40}),
    ("HRBR DEMO Equity", "Harbor Light & Power",  "utilities", "Electric Utilities", "United States",
     {"United States": 1.0}, {"Regulated Utility": .90, "Gas": .10}),
    # materials
    ("IRON DEMO Equity", "Ironridge Mining",      "materials", "Metals & Mining", "Australia",
     {"China": .55, "Asia Pacific": .25, "Europe": .10, "North America": .10}, {"Iron Ore": .60, "Copper": .30, "Coal": .10}),
    ("CPRX DEMO Equity", "Copperline Inc",        "materials", "Metals & Mining", "United States",
     {"United States": .40, "China": .25, "Southeast Asia": .15, "Europe": .20}, {"Copper": .80, "Gold": .20}),
    ("STLW DEMO Equity", "Steelworth AG",         "materials", "Metals & Mining", "Germany",
     {"Europe": .75, "North America": .15, "China": .10}, {"Flat Steel": .60, "Green Steel": .15, "Long Products": .25}),
    ("KEMI DEMO Equity", "Kemika Chemicals",      "materials", "Chemicals", "Netherlands",
     {"Europe": .50, "China": .25, "North America": .25}, {"Specialty Chemicals": .70, "Commodity Chemicals": .30}),
    ("CMNT DEMO Equity", "Cimento Global",        "materials", "Construction Materials", "Mexico",
     {"Mexico": .45, "United States": .35, "Europe": .20}, {"Cement": .70, "Aggregates": .30}),
    ("BHRT DEMO Equity", "Bharat Metals",         "materials", "Metals & Mining", "India",
     {"India": .80, "Asia Pacific": .10, "Europe": .10}, {"Aluminium": .60, "Zinc": .40}),
    # autos
    ("KAZE DEMO Equity", "Kaze Motor Corp",       "autos", "Automobiles", "Japan",
     {"Japan": .30, "North America": .35, "Europe": .15, "China": .10, "Asia Pacific": .10}, {"Automotive": .90, "Financial Services": .10}),
    ("RHEN DEMO Equity", "Rhein Automobil AG",    "autos", "Automobiles", "Germany",
     {"Europe": .40, "China": .35, "North America": .20, "Asia Pacific": .05}, {"Cars": .80, "Vans": .10, "Mobility": .10}),
    ("VOLT DEMO Equity", "Voltara EV",            "autos", "Automobiles", "China",
     {"China": .80, "Europe": .10, "Asia Pacific": .10}, {"Battery Electric Vehicles": .85, "Batteries": .15}),
    ("MTWN DEMO Equity", "Motown Motors",         "autos", "Automobiles", "United States",
     {"United States": .80, "Canada": .10, "China": .10}, {"ICE Vehicles": .75, "Electric Vehicles": .10, "Credit": .15}),
    ("SEOL DEMO Equity", "Seoul Mobility",        "autos", "Automobiles", "South Korea",
     {"Korea": .30, "North America": .30, "Europe": .25, "India": .15}, {"Vehicles": .85, "Finance": .15}),
    ("PART DEMO Equity", "Partsmith Components",  "autos", "Automobile Components", "United States",
     {"North America": .55, "Europe": .30, "China": .15}, {"Powertrain": .50, "EV Systems": .30, "Aftermarket": .20}),
    # tech
    ("NRVA DEMO Equity", "Nerva Semiconductor",   "tech", "Semiconductors & Semiconductor Equipment", "United States",
     {"United States": .45, "China": .20, "Taiwan": .15, "Southeast Asia": .10, "Europe": .10}, {"Data Center AI": .75, "Gaming": .15, "Auto": .10}),
    ("FORM DEMO Equity", "Formosa Foundry",       "tech", "Semiconductors & Semiconductor Equipment", "Taiwan",
     {"North America": .65, "China": .12, "Asia Pacific": .15, "Europe": .08}, {"Advanced Nodes": .70, "Mature Nodes": .30}),
    ("LOOM DEMO Equity", "Loom Software",         "tech", "Software", "United States",
     {"United States": .80, "Europe": .15, "Asia Pacific": .05}, {"Cloud Subscriptions": .85, "Services": .15}),
    ("HANS DEMO Equity", "Hanseatic Systems",     "tech", "Software", "Germany",
     {"Europe": .50, "North America": .30, "Middle East": .10, "India": .10}, {"Enterprise Cloud": .70, "Licenses": .30}),
    ("XING DEMO Equity", "Xingchen Chips",        "tech", "Semiconductors & Semiconductor Equipment", "China",
     {"China": .90, "Southeast Asia": .10}, {"AI Accelerators": .60, "Mobile SoC": .40}),
    ("BANG DEMO Equity", "Bangalore Digital",     "tech", "IT Services", "India",
     {"North America": .50, "Europe": .30, "India": .10, "Middle East": .10}, {"Digital Services": .70, "Consulting": .30}),
]

# sector-typical (mean, sd) for each KPI -- plausible levels, not real data
LEVELS = {
    "energy":    dict(fcf_yield=(8, 3), net_debt_ebitda=(1.0, .6), dividend_yield=(4.5, 1.5), roic=(11, 4),
                      roe=(14, 4), ebit_margin=(14, 4), ebitda_margin=(25, 6), fcf_margin=(10, 4),
                      capex_to_sales=(9, 3), rd_to_sales=(0.3, .1), revenue_cagr_3y=(4, 6),
                      ev_ebitda=(4.5, 1.0), pe_forward=(10, 2), env_disclosure=(55, 15), market_cap_usd=(120000, 60000)),
    "utilities": dict(fcf_yield=(1, 3), net_debt_ebitda=(5.0, 1.0), dividend_yield=(3.8, 1.0), roic=(5, 1.5),
                      roe=(9, 2), ebit_margin=(20, 5), ebitda_margin=(38, 6), fcf_margin=(-2, 5),
                      capex_to_sales=(35, 8), rd_to_sales=(0.2, .1), revenue_cagr_3y=(5, 3),
                      ev_ebitda=(11, 2), pe_forward=(17, 3), env_disclosure=(60, 12), market_cap_usd=(45000, 25000)),
    "materials": dict(fcf_yield=(6, 3), net_debt_ebitda=(1.5, .8), dividend_yield=(3.5, 1.8), roic=(12, 6),
                      roe=(15, 6), ebit_margin=(16, 8), ebitda_margin=(28, 10), fcf_margin=(9, 5),
                      capex_to_sales=(10, 4), rd_to_sales=(1, .8), revenue_cagr_3y=(3, 5),
                      ev_ebitda=(6.5, 1.5), pe_forward=(12, 3), env_disclosure=(50, 15), market_cap_usd=(40000, 30000)),
    "autos":     dict(fcf_yield=(7, 4), net_debt_ebitda=(1.0, 1.0), dividend_yield=(3.5, 2.0), roic=(8, 4),
                      roe=(11, 5), ebit_margin=(7, 3), ebitda_margin=(12, 4), fcf_margin=(4, 3),
                      capex_to_sales=(6, 2), rd_to_sales=(4.5, 1.5), revenue_cagr_3y=(6, 6),
                      ev_ebitda=(5.5, 2.0), pe_forward=(8, 3), env_disclosure=(50, 15), market_cap_usd=(50000, 40000)),
    "tech":      dict(fcf_yield=(3, 1.5), net_debt_ebitda=(-0.5, .8), dividend_yield=(0.6, .5), roic=(25, 12),
                      roe=(28, 12), ebit_margin=(28, 10), ebitda_margin=(35, 10), fcf_margin=(25, 10),
                      capex_to_sales=(8, 6), rd_to_sales=(18, 6), revenue_cagr_3y=(20, 12),
                      ev_ebitda=(25, 10), pe_forward=(32, 12), env_disclosure=(55, 15), market_cap_usd=(400000, 300000)),
}

# Extra fields for the quality core, Piotroski F-score and justified multiples.
# Drawn from a SEPARATE random stream so the original demo numbers don't change.
# sector: (beta, payout %, WACC %, cost-of-equity premium, gross margin %,
#          asset turnover, total assets / market cap, LT debt / assets, current ratio)
EXTRA = {
    "energy":    (1.0, 45, 8.5, 1.5, 30, 0.70, 1.2, 0.18, 1.2),
    "utilities": (0.6, 70, 6.5, 2.0, 45, 0.30, 2.0, 0.45, 0.8),
    "materials": (1.2, 40, 9.0, 1.5, 30, 0.60, 1.0, 0.20, 1.6),
    "autos":     (1.3, 30, 9.0, 1.5, 17, 0.90, 2.0, 0.35, 1.1),
    "tech":      (1.2, 15, 9.5, 1.5, 60, 0.60, 0.4, 0.12, 2.0),
}
# Demo stories: a value trap (cheap, deteriorating) and an improving company.
STORY = {"PRAI DEMO Equity": "trap", "NWND DEMO Equity": "improving"}


def add_extra_fields(rows: list[dict], sectors: dict[str, str]) -> None:
    r2 = np.random.default_rng(7)
    a = load_assumptions()
    for row in rows:
        beta, pay, wacc, prem, gm, at, ta_mc, lev, cr = EXTRA[sectors[row["ticker"]]]
        story = STORY.get(row["ticker"])
        row["beta"] = round(max(0.2, r2.normal(beta, 0.2)), 2)
        row["payout_ratio"] = round(min(120, max(0, r2.normal(pay, 12))), 1)
        row["wacc"] = round(r2.normal(wacc, 0.6), 2)
        row["cost_equity"] = round(row["wacc"] + prem + r2.normal(0, 0.3), 2)
        ta = row["market_cap_usd"] * ta_mc
        roa = row["roic"] * 0.6 + r2.normal(0, 1)
        sign = {"trap": -1, "improving": 1}.get(story, r2.choice([-1, 1]))
        cur = dict(
            roa=roa, total_assets=ta, net_income=roa / 100 * ta,
            cfo=(roa / 100 + r2.normal(0.03, 0.015)) * ta,
            lt_debt=max(0.01, r2.normal(lev, 0.05)) * ta,
            current_ratio=max(0.3, r2.normal(cr, 0.2)), shares_out=1000.0,
            gross_margin=max(5, r2.normal(gm, 5)), asset_turnover=max(0.1, r2.normal(at, 0.1)),
        )
        prior = {k: v * (1 - sign * abs(r2.normal(0.05, 0.03))) for k, v in cur.items()}
        prior["roa"] = cur["roa"] - sign * abs(r2.normal(1.0, 0.5))
        prior["lt_debt"] = cur["lt_debt"] * (1 + sign * abs(r2.normal(0.06, 0.03)))      # debt was higher if improving
        prior["shares_out"] = 1000.0 * (1 + sign * abs(r2.normal(0.01, 0.01)))          # buybacks if improving
        prior["total_assets"] = ta
        if story == "trap":
            cur["cfo"] = cur["net_income"] * 0.6                                        # earnings not backed by cash
        for k, v in cur.items():
            row[k] = round(float(v), 3)
            row[f"{k}_py"] = round(float(prior[k]), 3)
        # Actual EV / invested capital = justified x noise (the trap looks cheap)
        just = justified_multiple("ev_ic", pd.Series(row), a)
        mult = 0.6 if story == "trap" else float(np.exp(r2.normal(0, 0.3)))
        row["ev_ic"] = round(just * mult, 2) if just else np.nan


# Synthetic climate-commitment statements, written to exercise the say-score rules.
COMMITMENTS = {
    "NWND DEMO Equity": "Net zero across scopes 1, 2 and 3 by 2050; 35 GW of renewable capacity by 2030; cut methane by 80% by 2030 vs 2020.",
    "GULF DEMO Equity": "We support the goals of the Paris Agreement and aim to reduce emissions intensity over time.",
    "BRNT DEMO Equity": "Net zero by 2050 or sooner; reduce oil and gas production 25% by 2030.",
    "PRAI DEMO Equity": "We are committed to responsible energy development and sustainability.",
    "FJRD DEMO Equity": "Net zero by 2050; 12 GW renewables by 2030; reduce scope 1 and 2 emissions 50% by 2030 vs 2015.",
    "DRAG DEMO Equity": "Carbon peak by 2030 and carbon neutrality by 2060.",
    "CRST DEMO Equity": "Net zero carbon by 2045; retire all coal by 2030; 80% clean energy by 2032.",
    "ALPN DEMO Equity": "Climate neutral by 2040; 70% reduction in scope 1 and 2 emissions by 2030 vs 2019.",
    "SUNR DEMO Equity": "We aim to contribute to a decarbonized society.",
    "MERI DEMO Equity": "Net zero by 2050.",
    "PAMP DEMO Equity": "Already 95% renewable generation; net zero by 2035.",
    "HRBR DEMO Equity": "",
    "IRON DEMO Equity": "Net zero operational emissions by 2050; 30% reduction by 2030 vs 2020.",
    "CPRX DEMO Equity": "We are committed to sustainable mining practices.",
    "STLW DEMO Equity": "Carbon-neutral steel production by 2045; 5 Mt of green steel capacity by 2030.",
    "KEMI DEMO Equity": "Net zero by 2050; 50% reduction in scope 1 and 2 by 2030.",
    "CMNT DEMO Equity": "Reduce CO2 per tonne of cement 40% by 2030; net zero concrete by 2050.",
    "BHRT DEMO Equity": "We will strive to lower our environmental footprint.",
    "KAZE DEMO Equity": "Carbon neutral by 2050; electrified vehicles 50% of sales by 2030.",
    "RHEN DEMO Equity": "Fully electric where markets allow by 2030; net carbon neutral fleet by 2039.",
    "VOLT DEMO Equity": "Carbon neutral operations by 2045.",
    "MTWN DEMO Equity": "Carbon neutral by 2050.",
    "SEOL DEMO Equity": "Carbon neutral by 2045; 2 million EV sales annually by 2030.",
    "PART DEMO Equity": "We support our customers' sustainability goals.",
    "NRVA DEMO Equity": "100% renewable electricity for operations by 2026; net zero by 2040.",
    "FORM DEMO Equity": "Net zero by 2050; 60% renewable energy use by 2030.",
    "LOOM DEMO Equity": "We are committed to sustainability.",
    "HANS DEMO Equity": "Carbon neutral operations by 2030.",
    "XING DEMO Equity": "",
    "BANG DEMO Equity": "Net zero by 2040.",
}

# Synthetic low-carbon capex shares (the "do" side), in percent of total capex.
LOWCARBON = {
    "NWND DEMO Equity": 32, "GULF DEMO Equity": 4,  "BRNT DEMO Equity": 4,  "PRAI DEMO Equity": 2,
    "FJRD DEMO Equity": 24, "DRAG DEMO Equity": 8,  "CRST DEMO Equity": 55, "ALPN DEMO Equity": 62,
    "SUNR DEMO Equity": 20, "MERI DEMO Equity": 45, "PAMP DEMO Equity": 85, "HRBR DEMO Equity": 25,
    "IRON DEMO Equity": 7,  "CPRX DEMO Equity": 3,  "STLW DEMO Equity": 28, "KEMI DEMO Equity": 12,
    "CMNT DEMO Equity": 15, "BHRT DEMO Equity": 2,  "KAZE DEMO Equity": 40, "RHEN DEMO Equity": 55,
    "VOLT DEMO Equity": 90, "MTWN DEMO Equity": 18, "SEOL DEMO Equity": 45, "PART DEMO Equity": 35,
}
# (no low-carbon capex for tech: the metric doesn't fit, so say-vs-do is left unrated
#  for tech unless you add a tech-specific "do" measure)

# Synthetic mission statements, same columns as a real MVV database.
MISSIONS = {
    "NWND DEMO Equity": "Our purpose is to provide more energy with fewer emissions, building a broad energy company that reaches net zero by 2050 and grows integrated power to 35 GW by 2030.",
    "GULF DEMO Equity": "We strive for excellence, integrity and creating long-term value for our shareholders and communities.",
    "BRNT DEMO Equity": "Our purpose is reimagining energy for people and our planet.",
    "PRAI DEMO Equity": "Guided by our values of safety, integrity and excellence, we deliver value to stakeholders.",
    "FJRD DEMO Equity": "Turning natural resources into energy for people and progress for society, while becoming a net zero energy company by 2050.",
    "DRAG DEMO Equity": "Serving national energy security and building a world-class energy and chemical company.",
    "CRST DEMO Equity": "Delivering clean, reliable and affordable power, with 80% clean energy by 2032 and net zero by 2045.",
    "ALPN DEMO Equity": "We build the grid for a climate-neutral Europe by 2040.",
    "SUNR DEMO Equity": "Supporting society with a stable supply of electricity.",
    "MERI DEMO Equity": "Connecting communities to the energy they need, safely and efficiently.",
    "PAMP DEMO Equity": "Generating 100% renewable energy for Latin America.",
    "HRBR DEMO Equity": "We are committed to excellence and serving our customers.",
    "IRON DEMO Equity": "Bringing people and resources together to build a better world.",
    "CPRX DEMO Equity": "Our values: safety, respect, integrity, excellence.",
    "STLW DEMO Equity": "Making steel green: carbon-neutral steel by 2045 and 5 Mt of green steel by 2030.",
    "KEMI DEMO Equity": "Creating chemistry for a sustainable future.",
    "CMNT DEMO Equity": "Building a better future through sustainable construction materials.",
    "BHRT DEMO Equity": "Driven by passion, innovation and integrity.",
    "KAZE DEMO Equity": "Mobility for all, with electrified vehicles at 50% of sales by 2030.",
    "RHEN DEMO Equity": "To build the most desirable cars, fully electric where markets allow by 2030.",
    "VOLT DEMO Equity": "Accelerating the world's transition to electric mobility.",
    "MTWN DEMO Equity": "Building a better world where everyone is free to move.",
    "SEOL DEMO Equity": "Progress for humanity through smart mobility solutions.",
    "PART DEMO Equity": "Delivering excellence and value to our customers.",
    "NRVA DEMO Equity": "Accelerating computing for AI, from data centers to the edge.",
    "FORM DEMO Equity": "To be the most trusted foundry partner for the world's chip designers.",
    "LOOM DEMO Equity": "Empowering every team to do their best work.",
    "HANS DEMO Equity": "Running the world's enterprises on trusted European cloud.",
    "XING DEMO Equity": "Building self-reliant computing power for China.",
    "BANG DEMO Equity": "Helping enterprises across 50 countries transform with digital technology.",
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ref_rows, geo_rows, prod_rows = [], [], []
    for tkr, name, sector, industry, country, geo, prod in COMPANIES:
        row = {"ticker": tkr, "name": name, "gics_industry": industry, "country": country}
        for field, (mu, sd) in LEVELS[sector].items():
            val = rng.normal(mu, sd)
            if field in ("market_cap_usd", "dividend_yield", "rd_to_sales", "ev_ebitda", "pe_forward", "capex_to_sales"):
                val = max(val, 0.5 if field != "market_cap_usd" else 3000)
            row[field] = round(float(val), 2)
        # PEG = forward P/E / growth (growth floored at 1 so it can't blow up)
        row["peg"] = round(row["pe_forward"] / max(row["revenue_cagr_3y"], 1.0), 2)
        ref_rows.append(row)
        total_rev = row["market_cap_usd"] * rng.uniform(0.5, 1.5)
        for seg, share in geo.items():
            geo_rows.append({"ticker": tkr, "segment": seg, "value": round(total_rev * share, 1)})
        for seg, share in prod.items():
            prod_rows.append({"ticker": tkr, "segment": seg, "value": round(total_rev * share, 1)})

    add_extra_fields(ref_rows, {c[0]: c[2] for c in COMPANIES})
    pd.DataFrame(ref_rows).to_csv(OUT / "reference.csv", index=False)
    pd.DataFrame(geo_rows).to_csv(OUT / "geo_segments.csv", index=False)
    pd.DataFrame(prod_rows).to_csv(OUT / "product_segments.csv", index=False)
    pd.DataFrame([{"ticker": t, "commitment_text": c, "source": "synthetic"} for t, c in COMMITMENTS.items()]
                 ).to_csv(OUT / "commitments.csv", index=False)
    pd.DataFrame([{"ticker": t, "lowcarbon_capex_pct": v, "year": 2025, "source": "synthetic"} for t, v in LOWCARBON.items()]
                 ).to_csv(OUT / "lowcarbon_capex.csv", index=False)
    names = {c[0]: c[1] for c in COMPANIES}
    pd.DataFrame([{"Ticker": t, "Company": names[t], "Company Mission": m, "Source Link": "synthetic"}
                  for t, m in MISSIONS.items()]).to_csv(OUT / "mvv_sample.csv", index=False)
    print(f"Wrote synthetic sample data for {len(COMPANIES)} fictional companies to {OUT}")


if __name__ == "__main__":
    main()
