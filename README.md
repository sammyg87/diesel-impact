# Diesel Impact Brief

<!-- DIESEL-BRIEF:START -->
### ⛽ Diesel Impact Brief: week of 2026-11-30

West Coast retail diesel fell to $6.501 a gallon this week, down $0.208 (3.1%) from last week and down $0.771 (10.6%) over four weeks. It is still well below the Sept. 21 peak of $7.456. The estimated farm (off-road) price is $5.775, about 40.9% over the $4.10 budget. It is an estimate that backs out $0.726 of state and federal excise taxes. EIA's November monthly average for California is $7.665, up 54.1% from a year ago, but it is not the highest in the data, which starts in 1995.

- **Per acre:** The 2026 spike alone, measured against the February pre-spike baseline, has added about $101.64 per acre for navel oranges, $76.14 for table grapes and $50.70 for almonds. Citrus and almond figures depend on custom work, where the fuel share is an estimate (10%). Table grape figures exclude fuel in harvest hauling.
- **Per load:** Fuel on a 400-mile packhouse-to-LA citrus run is about $0.3704 per carton, up $0.1174 from a year ago. A 100-mile feed haul is about $4.0006 per ton, up $1.2677.
- **Watch:** Whether retail keeps falling from the September peak.

![California vs U.S. monthly diesel prices](reports/ca_diesel_monthly.png)

| Price ($/gal) | Week of | Price | 1 week | 4 weeks | vs a year ago |
|---|---|---:|---:|---:|---:|
| West Coast retail | 2026-11-30 | $6.501 | -$0.208 | -$0.771 (-10.6%) | +$2.060 (+46.4%) |
| U.S. retail | 2026-11-30 | $5.474 | -$0.221 | -$0.818 (-13.0%) | +$1.716 (+45.7%) |
| **Farm off-road (est.)** | 2026-11-30 | **$5.775** | | | +$2.044 |

| Crop | Own diesel (gal/acre) | Diesel exposure now $/acre | Increase vs Feb 2026 (pre-spike) | Increase vs 2025 average | Increase vs a year ago |
|---|---:|---:|---:|---:|---:|
| Citrus (navel oranges) | 0 | $281.53 | +$101.64 | +$103.20 | +$99.64 |
| Almonds | 10.96 | $140.41 | +$50.70 | +$51.47 | +$49.70 |
| Table grapes (Flame Seedless) | 36.52 | $210.90 | +$76.14 | +$77.31 | +$74.65 |

_Increase = diesel used per acre (own equipment + fuel inside custom work) × the rise in the farm diesel price since that baseline: Feb 2026 (pre-spike) $3.690/gal (+$2.085); 2025 average $3.658/gal (+$2.117); a year ago $3.731/gal (+$2.044); now $5.775._

| Truck lane | Fuel per trip | Fuel cost per unit | vs a year ago |
|---|---:|---:|---:|
| Packhouse to LA terminal market (citrus cartons) | $400.06 | $0.370/carton | +$0.117/carton |
| Feed mill to dairy (bulk feed) | $100.02 | $4.001/ton | +$1.268/ton |

<sub>Prices: U.S. Energy Information Administration via FRED. Farm off-road price = West Coast retail minus California and federal diesel excise ($0.726/gal); sales tax and local differences not modeled. Crop fuel use from UC Davis cost studies (oranges 2021, almonds 2024, Flame Seedless table grapes 2018). Most field work in those studies is custom, so fuel reaches growers through custom rates; the fuel share of custom work (10%) is an assumption. Not trading advice.</sub>

[Full report with sample farm budget impact →](reports/diesel_2026-11-30.md)

<!-- DIESEL-BRIEF:END -->

A weekly AI agent that tracks diesel prices and translates them into what they mean for California agriculture: **cost per acre, freight per carton and per ton, and a farm's budget variance.** It runs every Tuesday after the EIA's Monday diesel update and posts the brief at the top of this README.

**Code does every calculation. The AI writes the commentary. A guardrail blocks any number it can't trace to the data.**

## What it tracks

| Price | Why it matters |
|---|---|
| West Coast retail diesel (EIA) | What trucks pay at the pump: freight for cartons, feed and hay |
| U.S. retail diesel (EIA) | National comparison, and the West Coast premium |
| Los Angeles wholesale spot (EIA) | Refinery-level price. Retail usually follows it with a lag, so it's a signal to watch |
| **Farm off-road price (estimate)** | West Coast retail **minus California and federal diesel excise**. Dyed off-road diesel in farm equipment is exempt from both. |

It also draws a **California vs U.S. monthly diesel chart** (EIA monthly retail prices back to 1995) and refreshes it every run. The title is written from the data, so it always describes the latest month. A zoomed, 4:5 version for social posts (`reports/ca_diesel_linkedin.png`, 2020 onward) is saved alongside it.

Then it calculates:
- **Diesel exposure per acre** by crop: the grower's own diesel **plus the fuel inside custom and contract work** (spraying, shredding, harvest, hauling), now and vs a year ago. Own-equipment gallons come from UC Davis cost studies (oranges 2021, almonds 2024, Flame Seedless table grapes 2018). In those studies most field work is custom; the 2021 oranges study shows **0 gallons** of grower diesel in a mature orchard, so most diesel cost reaches growers through custom rates.
- **What the spike alone has cost per acre**: diesel used per acre × the rise in the farm diesel price since three baselines: before the 2026 spike (Feb 2026), last year's average, and a year ago. Baselines use the excise tax in effect at the time; the window is set in `config/settings.csv`.
- **Fuel cost per carton** (packhouse to LA) and **per ton of feed** (mill to dairy)
- **Sample farm budget impact**: annual diesel cost at today's price vs budget, and what each 10¢/gal move costs

## Make it yours

- `config/crops.csv`: per crop, own diesel gallons per acre, fuel-sensitive custom/contract dollars per acre, the fuel share of that custom work (**an assumption**, default 10%), and the diesel price the study used. Sources are listed per row. Table grapes use the UC Davis 2018 Flame Seedless study.
- `config/freight.csv`: your truck lanes: miles, mpg, payload, and whether trucks return empty.
- `config/settings.csv`: your budgeted diesel price.
- `config/taxes.csv`: tax rates. California adjusts its diesel excise every July 1 ([CDTFA](https://cdtfa.ca.gov)).

## Run it

```bash
python3 -m pip install -r requirements.txt
export ANTHROPIC_API_KEY=your-key
python3 scripts/fetch_prices.py
python3 scripts/fetch_monthly.py
python3 run.py              # brief + report, README updated
python3 run.py --offline    # no key: tables only
python3 tests/test_all.py
```

**Automatic weekly run:** **Settings → Secrets and variables → Actions** → add `ANTHROPIC_API_KEY`. For phone alerts through ntfy, also add `NTFY_TOPIC`. Optionally add `EIA_API_KEY` (free at eia.gov/opendata) so the California monthly prices come from EIA's official API. Without it, the script downloads EIA's public history spreadsheets instead. Then **Actions → Weekly diesel impact brief → Run workflow**.

Prices: U.S. Energy Information Administration via FRED. Fuel-use figures are illustrative, not agronomic advice. Not trading advice.
