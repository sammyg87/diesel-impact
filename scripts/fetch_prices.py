"""Refresh weekly diesel prices (EIA, via FRED). No API key needed.

  python3 scripts/fetch_prices.py     # 2024-01 to latest -> data/diesel_weekly.csv

Each series is tried up to 4 times; if FRED can't be reached, its saved history
is kept and the run continues. Optional FRED_API_KEY uses FRED's official API.
"""
import io
import json
import os
import time
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "diesel_weekly.csv"
START = "2024-01-01"
CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}&cosd=" + START
API_URL = ("https://api.stlouisfed.org/fred/series/observations?series_id={}&api_key={}"
           "&file_type=json&observation_start=" + START)
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; diesel-impact-agent/1.0)"}
TRIES, TIMEOUT = 4, 90


def _get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=TIMEOUT) as r:
        return r.read().decode()


def fetch(sid):
    key, last = os.environ.get("FRED_API_KEY"), None
    for attempt in range(1, TRIES + 1):
        try:
            if key:
                obs = json.loads(_get(API_URL.format(sid, key)))["observations"]
                df = pd.DataFrame({"date": [o["date"] for o in obs], "value": [o["value"] for o in obs]})
            else:
                df = pd.read_csv(io.StringIO(_get(CSV_URL.format(sid))))
                df.columns = ["date", "value"]
            df["value"] = pd.to_numeric(df.value, errors="coerce")
            return df.dropna()
        except Exception as ex:
            last = ex
            print(f"  {sid} try {attempt}/{TRIES}: {type(ex).__name__}: {ex}")
            time.sleep(10 * attempt)
    raise RuntimeError(f"{sid}: {last}")


if __name__ == "__main__":
    ids = pd.read_csv(ROOT / "config" / "series.csv").series_id
    old = pd.read_csv(OUT) if OUT.exists() else pd.DataFrame(columns=["series_id", "date", "value"])
    frames = []
    for sid in ids:
        try:
            df = fetch(sid)
            frames.append(df.assign(series_id=sid)[["series_id", "date", "value"]])
            print(f"{sid}: {len(df)} weeks, latest {df.date.iloc[-1]} = {df.value.iloc[-1]:.3f}")
        except RuntimeError as ex:
            frames.append(old[old.series_id == sid])
            print(f"WARNING: could not reach FRED ({ex}); kept saved history for {sid}")
    pd.concat(frames, ignore_index=True).to_csv(OUT, index=False)
    print(f"Saved {OUT}")
