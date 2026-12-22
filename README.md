# Investment Fit Scorer

Type in a company, pull its data from Bloomberg, and get a score for how well it fits a
specific portfolio mandate. The score combines sector-specific fundamentals, whether the
company's climate commitments match its spending, whether it lives its stated mission and
values, and how resilient it is in a more fragmented, multipolar world.

```
python fit.py "TTE FP Equity" --portfolio long_term_quality
```

## Why I built this

During a summer internship on an investment team, part of my work was judging whether
companies were *built to last*: whether their stated mission and strategy matched what
they actually did, alongside the financials. This repo turns that way of thinking into a
repeatable tool, built from scratch on public methods and Bloomberg data. It contains no
data, models or documents from that firm. The investment thesis behind it is in
[THESIS.md](THESIS.md).

## How it scores a company

1. **Classify.** GICS industry → one of five sector buckets (energy, utilities, materials, autos, tech).
2. **Peer set.** Every company in your universe in the same bucket.
3. **Five pillars**, each 0-100:

| Pillar | Question | How |
|---|---|---|
| Sector KPIs | Is it a high-quality business, judged the way its sector is judged? | 60% sector-specific KPIs (`config/sectors.yaml`) + 40% quality core from *Quality Minus Junk* (Asness, Frazzini & Pedersen, 2019): profitability (incl. Novy-Marx gross profitability), growth, safety, payout -- all ranked within sector (`config/quality.yaml`) |
| Say vs. do | Do climate commitments match spending? | Rules-based 0-3 score on commitment text vs. low-carbon capex share among peers |
| MVV | Does it live its stated mission and values? | Specificity of the stated purpose (auto), share of revenue in purpose-linked segments (data), contradictions (analyst judgment) |
| Multipolar | Is it positioned to work with both sides? | Openness across blocs, bridge exposure to both the US and China (or, at half credit, Europe and China) plus connectors, self-reliance in strategic sectors, penalty for one-sided rival dependence (US-China; Europe-China at half size) |
| Valuation | Is the price fair for what the business earns on its capital? | Actual multiple vs. a justified multiple from return on capital vs. cost of capital, two-stage growth (McKinsey *Valuation*; Damodaran): EV/invested capital (ROIC vs. WACC) for energy and materials, P/B (ROE vs. cost of equity) for utilities, P/E for autos and tech. Piotroski F-score (2000) flags value traps. Assumptions in `config/valuation.yaml` |

4. **Portfolio fit.** Each mandate in `config/portfolios/` sets pillar weights, hard
   screens (market cap, leverage, dividend yield), and limits. The tool checks whether
   adding the name breaches the sector cap and whether it makes the book's bloc exposure
   more or less balanced, then gives a verdict: Strong fit / Fit / Watchlist / Doesn't fit.

Two mandates are included, weighted very differently on purpose:
- **Long-Term Quality**: MVV, say-vs-do and multipolar resilience matter as much as fundamentals.
- **Dividend Income**: fundamentals (cash, leverage, yield) and valuation dominate.

## Run it

**Without a Terminal (demo):** uses fictional companies and synthetic numbers.
```
pip install -r requirements.txt
python scripts/make_sample_data.py
python fit.py --mock --list
python fit.py "NWND DEMO Equity" --mock --portfolio all
```

**With Bloomberg:** on a machine running the Terminal.
```
pip install xbbg   # plus blpapi, see requirements.txt
cp data/universe_example.csv data/universe.csv     # then edit
python fit.py "TTE FP Equity" --portfolio all
```
Data is pulled with `bdp` (current fields) and `bds` (segment tables) through
[xbbg](https://github.com/alpha-xone/xbbg). Field mnemonics live in `config/fields.yaml`;
**verify each in FLDS<GO>** -- availability varies by subscription, and the segment-data
setup in particular needs checking on first run. Pulled data is never committed.

## Inputs you maintain

| File | What | Source |
|---|---|---|
| `data/universe.csv` | Companies to compare against | Your selection rule |
| `data/commitments.csv` | Climate commitment text | Company sustainability reports |
| `data/lowcarbon_capex.csv` | Low-carbon capex % of total | Annual reports, hand-collected |
| `data/mvv_notes.yaml` | Purpose keywords, contradictions score | Your research |
| `data/private/MVV*.xlsx` | Mission/vision/values text (private, git-ignored) | Company websites |

## Method notes and limitations

- **Sector-relative everything.** An oil major is compared with oil majors, not utilities.
  With small peer groups, percentiles are coarse; read them as tiers, not precise ranks.
- **Disclosure is not performance.** Bloomberg's environmental disclosure score partly
  measures "say", so it gets only 20% of the "do" score. Low-carbon capex carries the rest.
- **Low-carbon capex has no standard definition.** Each company defines it differently;
  the source column records what was counted.
- **MVV is partly judgment.** The tool separates what it computes from what the analyst
  judges, and flags when they disagree.
- **Bloc definitions are judgment calls** (`config/blocs.yaml`), and companies report
  geographic segments inconsistently. Unmapped revenue is shown, not hidden.
- **Justified multiples depend on assumptions** -- cost of capital, growth, and how long high growth lasts (`config/valuation.yaml`). The model is deliberately conservative: markets often price longer growth runways for tech than 10 years, so tech can look overvalued.
- **QMJ is adapted, not replicated.** The paper uses 5-year changes in profitability for growth; v1 uses the 1-year change plus 3-year revenue CAGR.
- **Weights are choices, not estimates.** They encode a view; change them and the ranking changes.

## Roadmap

- [ ] Case studies: Shell, BP, TotalEnergies (`case_studies/`)
- [ ] MVV trend: purpose-linked revenue share over time with `bdh`
- [ ] Replace the self-reliance revenue proxy with segment asset data (where it actually produces)
- [ ] A tech-specific "do" metric (e.g. renewable share of data-center power) so say-vs-do can rate tech
- [ ] Back-test: do "talk ahead of action" companies underperform?
