"""Weekly brief and full report; all tables built by code."""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from .chart import table_md
from .engine import Diesel

START, END = "<!-- DIESEL-BRIEF:START -->", "<!-- DIESEL-BRIEF:END -->"


def usd(x, d=2):
    if x is None:
        return "—"
    return f"-${abs(x):,.{d}f}" if x < 0 else f"${x:,.{d}f}"


def chg(x, d=2):
    if x is None:
        return "—"
    return f"+${x:,.{d}f}" if x >= 0 else f"-${abs(x):,.{d}f}"


def pct(x):
    return "—" if x is None else f"{x:+.1f}%"


def price_table(d: Diesel) -> str:
    p = d.prices()
    rows = ["| Price ($/gal) | Week of | Price | 1 week | 4 weeks | vs a year ago |", "|---|---|---:|---:|---:|---:|"]
    for key, label in (("west_coast_retail", "West Coast retail"), ("us_retail", "U.S. retail"),
                       ("la_wholesale", "LA wholesale (spot)")):
        if key == "la_wholesale" and p.get("la_wholesale_is_stale"):
            continue  # hidden while the source is more than 6 weeks behind; returns automatically
        x = p[key]
        rows.append(f"| {label} | {x['date']} | {usd(x['price'], 3)} | {chg(x['change_1_week'], 3)} | "
                    f"{chg(x['change_4_weeks'], 3)} ({pct(x['change_4_weeks_pct'])}) | "
                    f"{chg(x['change_52_weeks'], 3)} ({pct(x['change_52_weeks_pct'])}) |")
    o = d.offroad()
    rows.append(f"| **Farm off-road (est.)** | {o['week_of']} | **{usd(o['estimated_farm_offroad_price'], 3)}** | | | "
                f"{chg(o['estimated_farm_offroad_price'] - o['year_ago_estimate'], 3) if o['year_ago_estimate'] else '—'} |")
    return "\n".join(rows)


def impact_table(d: Diesel) -> str:
    base = d.baselines()
    cols = [(k, v["label"]) for k, v in base.items() if isinstance(v, dict)]
    order = {"pre_spike": 0, "prior_year_avg": 1, "year_ago": 2}
    cols.sort(key=lambda kv: order.get(kv[0], 9))
    rows = ["| Crop | Own diesel (gal/acre) | Diesel exposure now $/acre | "
            + " | ".join(f"Increase vs {lab}" for _, lab in cols) + " |",
            "|---|---:|---:|" + "---:|" * len(cols)]
    for x in d.per_acre():
        rows.append(f"| {x['crop']} | {x['direct_gal_per_acre']:g} | {usd(x['total_diesel_exposure_now'])} | "
                    + " | ".join(chg(x[f'increase_vs_{k}_per_acre']) for k, _ in cols) + " |")
    rows.append("")
    rows.append("_Increase = diesel used per acre (own equipment + fuel inside custom work) × the rise in the farm "
                "diesel price since that baseline: " + "; ".join(
                    f"{lab} ${base[k]['price']:.3f}/gal (+${base[k]['increase_per_gallon']:.3f})" for k, lab in cols)
                + f"; now ${base['now']:.3f}._")
    rows += ["", "| Truck lane | Fuel per trip | Fuel cost per unit | vs a year ago |", "|---|---:|---:|---:|"]
    for f in d.freight_costs():
        unit = next(k.split("fuel_cost_per_")[1] for k in f if k.startswith("fuel_cost_per_") and k != "fuel_cost_per_trip")
        rows.append(f"| {f['lane']} | {usd(f['fuel_cost_per_trip'])} | {usd(f[f'fuel_cost_per_{unit}'], 3)}/{unit} | "
                    f"{chg(f[f'change_per_{unit}_vs_year_ago'], 3)}/{unit} |")
    return "\n".join(rows)


def build_brief(d: Diesel, commentary: str, unverified: list[str], chart: str | None = None) -> str:
    warn = f"\n> ⚠️ Guardrail: could not verify {', '.join(unverified)}.\n" if unverified else ""
    img = f"![California vs U.S. monthly diesel prices]({chart})\n\n" if chart else ""
    return (f"### ⛽ Diesel Impact Brief: week of {d.week_label}\n{warn}\n{commentary}\n\n{img}{price_table(d)}\n\n"
            f"{impact_table(d)}\n\n"
            f"<sub>Prices: U.S. Energy Information Administration via FRED. Farm off-road price = West Coast retail minus "
            f"California and federal diesel excise (${d.tax_total:.3f}/gal); sales tax and local differences not "
            "modeled. Crop fuel use from UC Davis cost studies (oranges 2021, almonds 2024, Flame Seedless table grapes "
            "2018). Most field work in those studies is custom, so fuel reaches growers through custom "
            "rates; the fuel share of custom work (10%) is an assumption. Not trading advice.</sub>\n")


def build_report(d: Diesel, brief_md: str) -> str:
    f = d.farm_impact()
    return (f"# Diesel Impact Report: week of {d.week_label}\n_Generated {date.today():%b %d, %Y}_\n\n{brief_md}\n---\n"
            "## Sample farm budget impact (computed by code)\n\n"
            f"| | |\n|---|---:|\n| Annual diesel exposure (own + custom, sample farm) | {f['annual_gallons_equivalent']:,} gal-equivalent |\n"
            f"| Budget price (off-road) | {usd(f['budget_price'], 3)}/gal |\n"
            f"| Current estimated price | {usd(f['current_price'], 3)}/gal |\n"
            f"| Annual cost at budget | {usd(f['annual_cost_at_budget'], 0)} |\n"
            f"| Annual cost at today's price | {usd(f['annual_cost_at_current'], 0)} |\n"
            f"| **Annualized variance** | **{usd(f['annual_variance'], 0)}** |\n"
            f"| Each 10¢/gal move | {usd(f['per_10_cents'], 0)} per year |\n"
            + "".join(f"| Annual increase vs {lab} | {usd(v, 0)} |\n" for lab, v in f["annual_increase_vs"].items())
            + "\n"
            "_Sample farm: acres and fuel use in config/crops.csv; budget price in config/settings.csv._\n\n"
            f"## California vs U.S. monthly diesel (EIA)\n\n{table_md(d.root)}\n")


def update_readme(readme: Path, block_md: str) -> bool:
    text = readme.read_text()
    block = f"{START}\n{block_md}\n{END}"
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, text, flags=re.S) \
        if START in text else block + "\n\n" + text
    if new != text:
        readme.write_text(new)
        return True
    return False
