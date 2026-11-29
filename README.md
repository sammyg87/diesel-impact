# Diesel Impact Brief

<!-- DIESEL-BRIEF:START -->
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
