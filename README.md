# Diesel Impact Brief

<!-- DIESEL-BRIEF:START -->
### ⛽ Diesel Impact Brief: week of 2026-11-23

West Coast retail diesel averaged $6.709 a gallon for the week of Nov. 23. That's down $0.239 (3.4%) on the week and $0.62 (8.5%) over four weeks. It is still 48.6% above a year ago and below the Sept. 21 peak of $7.456. The U.S. average is $5.695, so the West Coast premium is $1.014. EIA's October monthly average for California was $8.143, the highest since 2019. The estimated farm (off-road) price is $5.983. It backs out $0.726 in state and federal excise taxes, so treat it as an estimate. That is $1.883 (45.9%) above the $4.10 budget price.

- **Per acre:** Almonds run $145.47, which is $65.57 of own diesel plus $79.90 of custom fuel. That is up $53.37 from a year ago. Table grapes run $218.50 of own diesel, and harvest-haul fuel is not included. Navel oranges run $291.67, all through custom and contract work. The custom fuel share is an estimate (10% assumed).
- **Per load:** Packhouse-to-LA citrus fuel is $412.86 a round trip, or $0.3823 per carton, up $0.1251 from a year ago. Feed mill to dairy is $4.1286 per ton, up $1.3508.
- **Watch:** whether weekly retail keeps easing from the September peak.

![California vs U.S. monthly diesel prices](reports/ca_diesel_monthly.png)

| Price ($/gal) | Week of | Price | 1 week | 4 weeks | vs a year ago |
|---|---|---:|---:|---:|---:|
| West Coast retail | 2026-11-23 | $6.709 | -$0.239 | -$0.620 (-8.5%) | +$2.195 (+48.6%) |
| U.S. retail | 2026-11-23 | $5.695 | -$0.242 | -$0.657 (-10.3%) | +$1.864 (+48.7%) |
| **Farm off-road (est.)** | 2026-11-23 | **$5.983** | | | +$2.195 |

| Crop | Own diesel (gal/acre) | Own diesel $/acre | Fuel in custom work $/acre | Total exposure $/acre | vs a year ago |
|---|---:|---:|---:|---:|---:|
| Citrus (navel oranges) | 0 | $0.00 | $291.67 | $291.67 | +$107.01 |
| Almonds | 10.96 | $65.57 | $79.90 | $145.47 | +$53.37 |
| Table grapes (Flame Seedless) | 36.52 | $218.50 | $0.00 | $218.50 | +$80.16 |

| Truck lane | Fuel per trip | Fuel cost per unit | vs a year ago |
|---|---:|---:|---:|
| Packhouse to LA terminal market (citrus cartons) | $412.86 | $0.382/carton | +$0.125/carton |
| Feed mill to dairy (bulk feed) | $103.22 | $4.129/ton | +$1.351/ton |

<sub>Prices: U.S. Energy Information Administration via FRED. Farm off-road price = West Coast retail minus California and federal diesel excise ($0.726/gal); sales tax and local differences not modeled. Crop fuel use from UC Davis cost studies (oranges 2021, almonds 2024, Flame Seedless table grapes 2018). Most field work in those studies is custom, so fuel reaches growers through custom rates; the fuel share of custom work (10%) is an assumption. Not trading advice.</sub>

[Full report with sample farm budget impact →](reports/diesel_2026-11-23.md)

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

It also draws a **California vs U.S. monthly diesel chart** (EIA monthly retail prices since 2019) and refreshes it every run. The title is written from the data, so it always describes the latest month.

Then it calculates:
- **Diesel exposure per acre** by crop: the grower's own diesel **plus the fuel inside custom and contract work** (spraying, shredding, harvest, hauling), now and vs a year ago. Own-equipment gallons come from UC Davis cost studies (oranges 2021, almonds 2024, Flame Seedless table grapes 2018). In those studies most field work is custom; the 2021 oranges study shows **0 gallons** of grower diesel in a mature orchard, so most diesel cost reaches growers through custom rates.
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
