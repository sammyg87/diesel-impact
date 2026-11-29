"""California vs U.S. diesel, monthly (EIA). Code draws the chart; the title is written
from the data, so it is always true for the latest month.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CA, US = "EMD_EPD2D_PTE_SCA_DPG", "EMD_EPD2D_PTE_NUS_DPG"

# Reference palette (validated: CVD ΔE 26.6, normal ΔE 35.2). Orange is < 3:1 on white,
# so both lines carry direct end labels (the relief rule).
SURFACE, TEXT, TEXT2, GRID = "#ffffff", "#191919", "#666666", "#e7e7e7"
SERIES = {CA: ("#257de0", "California"), US: ("#f47230", "U.S. average")}


def load(root: Path = ROOT) -> pd.DataFrame:
    df = pd.read_csv(root / "data" / "eia_monthly.csv")
    w = df.pivot(index="month", columns="series_id", values="value").dropna()
    w.index = pd.PeriodIndex(w.index, freq="M")
    return w


def monthly_stats(root: Path = ROOT) -> dict:
    w = load(root)
    ca, us = w[CA], w[US]
    last = w.index[-1]
    prior_peak = ca[ca.index.year < last.year]   # the high before this year's run-up
    peak_p = prior_peak.idxmax()
    return {
        "latest_month": str(last), "california": round(float(ca.iloc[-1]), 3), "us": round(float(us.iloc[-1]), 3),
        "california_premium": round(float(ca.iloc[-1] - us.iloc[-1]), 3),
        "california_change_vs_year_ago": round(float(ca.iloc[-1] - ca.iloc[-13]), 3) if len(ca) > 12 else None,
        "california_change_vs_year_ago_pct": round(float((ca.iloc[-1] / ca.iloc[-13] - 1) * 100), 1) if len(ca) > 12 else None,
        "data_starts": str(w.index[0]),
        "is_highest_in_data": bool(ca.iloc[-1] >= ca.max()),
        "high_before_this_year": round(float(prior_peak.max()), 3), "high_before_this_year_month": str(peak_p),
        "source": "EIA monthly retail No. 2 diesel ($/gal), California and U.S.",
    }


def draw(out: Path, root: Path = ROOT, start: str | None = None, size=(10, 5.6)) -> Path:
    """start: first month to show (e.g. '2021-01') for a zoomed-in version; size: inches (LinkedIn 4:5 = (8, 10))."""
    s = monthly_stats(root)          # stats always use the full history
    w = load(root)
    if start:
        w = w[w.index >= pd.Period(start, "M")]
    x = w.index.to_timestamp()
    last = w.index[-1].to_timestamp()
    mon = w.index[-1].strftime("%B %Y")

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.parse_math": False})
    fig, ax = plt.subplots(figsize=size, dpi=160, facecolor=SURFACE)
    tall = size[1] > size[0]
    ax.set_facecolor(SURFACE)

    for sid in (US, CA):  # California drawn last, on top
        color, name = SERIES[sid]
        ax.plot(x, w[sid].to_numpy(), color=color, lw=2, solid_joinstyle="round", solid_capstyle="round", label=name, zorder=3)
        ax.scatter([last], [w[sid].iloc[-1]], s=64, color=color, edgecolor=SURFACE, linewidth=2, zorder=4,
                   clip_on=False)
        ax.annotate(f"{name}  ${w[sid].iloc[-1]:.2f}", (last, w[sid].iloc[-1]), xytext=(10, 0),
                    textcoords="offset points", va="center", color=TEXT, fontsize=10.5, fontweight="bold",
                    annotation_clip=False)

    # previous high, labeled in text ink
    pkp = pd.Period(s["high_before_this_year_month"], "M")
    pk = pkp.to_timestamp()
    if pk >= x[0]:
      ax.scatter([pk], [s["high_before_this_year"]], s=36, color=SERIES[CA][0], edgecolor=SURFACE, linewidth=2, zorder=4)
      ax.annotate(f"{pkp.year} high ${s['high_before_this_year']:.2f}", (pk, s["high_before_this_year"]),
                  xytext=(0, 10), textcoords="offset points", ha="center", va="bottom", color=TEXT2, fontsize=9)

    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:.0f}"))
    if start:   # zoomed view: a line chart doesn't need a zero baseline; start just below the data
        lo = max(0, int(min(w.min())))
        ax.set_ylim(lo, max(w.max()) * 1.12)
    else:
        ax.set_ylim(0, max(w.max()) * 1.15)
    ax.grid(axis="y", color=GRID, lw=1)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=TEXT2, length=0)
    # Breathing room after the latest month, and year ticks counted back from the current year so the
    # current year is always labeled.
    ax.set_xlim(x[0], last + pd.Timedelta(days=120))
    yr = last.year
    span = yr - x[0].year
    step = 4 if span > 12 else (2 if span > 6 or tall else 1)
    ticks = [pd.Timestamp(f"{y}-01-01") for y in range(yr, x[0].year - 1, -step) if pd.Timestamp(f"{y}-01-01") >= x[0]]
    ax.set_xticks(sorted(ticks))
    ax.set_xticklabels([t.strftime("%Y") for t in sorted(ticks)])

    since = pd.Period(s["data_starts"], "M").strftime("%Y")
    if s["is_highest_in_data"]:
        title = f"California diesel hits a record ${s['california']:.2f}/gal"
        sub = f"{mon} monthly average, the highest in EIA records back to {since}. "
    else:
        title = f"California diesel: ${s['california']:.2f}/gal in {mon}"
        sub = f"Monthly average, EIA records back to {since}. "
    sub += f"California runs ${s['california_premium']:.2f} above the U.S. average."
    import textwrap
    if tall:
        fig.text(0.07, 0.955, textwrap.fill(title, 30), fontsize=20, fontweight="bold", color=TEXT, ha="left", va="top")
        fig.text(0.07, 0.865, textwrap.fill(sub, 62), fontsize=11, color=TEXT2, ha="left", va="top")
    else:
        fig.text(0.06, 0.95, title, fontsize=15, fontweight="bold", color=TEXT, ha="left")
        fig.text(0.06, 0.90, sub, fontsize=10.5, color=TEXT2, ha="left")
    fig.text(0.06, 0.02, "Source: U.S. Energy Information Administration (EIA). Retail prices include taxes; not adjusted for inflation.",
             fontsize=8.5, color=TEXT2, ha="left")
    leg = ax.legend(loc="upper left", frameon=False, fontsize=10, labelcolor=TEXT)
    for h in leg.legend_handles:
        h.set_linewidth(2)
    if tall:
        fig.subplots_adjust(left=0.10, right=0.72, top=0.79, bottom=0.08)
    else:
        fig.subplots_adjust(left=0.06, right=0.78, top=0.85, bottom=0.10)
    out.parent.mkdir(exist_ok=True)
    fig.savefig(out, facecolor=SURFACE)
    plt.close(fig)
    return out


def table_md(root: Path = ROOT, months: int = 13) -> str:
    w = load(root).tail(months)
    rows = ["| Month | California | U.S. | California premium |", "|---|---:|---:|---:|"]
    for p, r in w.iterrows():
        rows.append(f"| {p.strftime('%b %Y')} | ${r[CA]:.3f} | ${r[US]:.3f} | ${r[CA] - r[US]:.3f} |")
    return "\n".join(rows)
