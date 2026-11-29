"""Diesel Impact Brief

  python3 run.py               # this week's brief + report, README updated
  python3 run.py --scheduled   # what GitHub Actions runs: skips a week already reported
  python3 run.py --offline     # no API key: tables with a one-line summary
"""
import argparse
import csv
from datetime import datetime, timezone
from pathlib import Path

from diesel.chart import draw
from diesel.engine import Diesel
from diesel.report import build_brief, build_report, update_readme

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / "reports"
SOCIAL_START = "2020-01"   # first month in the zoomed, social-media version of the chart


def log_run(week, status, flags=0):
    path = REPORTS / "run_log.csv"
    new = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["run_at_utc", "week", "status", "guardrail_flags"])
        w.writerow([datetime.now(timezone.utc).isoformat(timespec="seconds"), week, status, flags])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--scheduled", action="store_true")
    a = ap.parse_args()
    REPORTS.mkdir(exist_ok=True)
    d = Diesel(ROOT)
    out = REPORTS / f"diesel_{d.week_label}.md"
    if a.scheduled and out.exists():
        # The weekly brief is done, but monthly EIA data can still change: always redraw the chart
        # (code only, no AI cost). Git only commits it if the picture actually changed.
        draw(REPORTS / "ca_diesel_monthly.png", ROOT)
        draw(REPORTS / "ca_diesel_linkedin.png", ROOT, start=SOCIAL_START, size=(8, 10))
        print(f"Week of {d.week_label} already reported; chart refreshed.")
        log_run(d.week_label, "brief skipped (already done); chart refreshed")
        raise SystemExit
    if a.offline:
        w = d.prices()["west_coast_retail"]
        text, bad = (f"West Coast retail diesel: ${w['price']:.3f}/gal for the week of {w['date']} "
                     f"({w['change_4_weeks_pct']:+.1f}% over 4 weeks)."), []
    else:
        from diesel.agent import DieselAgent
        print(f"Writing the brief for the week of {d.week_label}...")
        text, bad = DieselAgent(d).brief()
    draw(REPORTS / "ca_diesel_monthly.png", ROOT)
    draw(REPORTS / "ca_diesel_linkedin.png", ROOT, start=SOCIAL_START, size=(8, 10))   # 4:5 for social posts
    report_brief = build_brief(d, text, bad, chart="ca_diesel_monthly.png")          # path relative to reports/
    out.write_text(build_report(d, report_brief))
    readme_brief = build_brief(d, text, bad, chart="reports/ca_diesel_monthly.png")  # path relative to repo root
    update_readme(ROOT / "README.md", readme_brief + f"\n[Full report with sample farm budget impact →](reports/{out.name})\n")
    brief = readme_brief
    log_run(d.week_label, "ok", len(bad))
    print(brief)
    print(f"Saved reports/{out.name} and updated README")
