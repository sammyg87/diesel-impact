"""Refresh EIA monthly retail diesel prices for California and the U.S.

  python3 scripts/fetch_monthly.py      # full history to latest -> data/eia_monthly.csv

With EIA_API_KEY set (free at https://www.eia.gov/opendata/register.php) it uses the
official EIA API. Without a key it downloads EIA's public history spreadsheets.
If neither works, the saved history is kept and the run continues.
"""
import io
import json
import os
import time
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "eia_monthly.csv"
START = "1994-01"   # full EIA history (California begins Jul 1995)
SERIES = ["EMD_EPD2D_PTE_SCA_DPG", "EMD_EPD2D_PTE_NUS_DPG"]   # California, U.S.
API = ("https://api.eia.gov/v2/petroleum/pri/gnd/data/?api_key={key}&frequency=monthly&data[0]=value"
       "&facets[series][]={sid}&start=" + START + "&sort[0][column]=period&sort[0][direction]=asc&length=5000")
XLS = "https://www.eia.gov/dnav/pet/hist_xls/{sid}m.xls"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; diesel-impact-agent/1.0)"}


def _get(url, binary=False):
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=90) as r:
        data = r.read()
    return data if binary else data.decode()


def from_api(sid, key):
    rows = json.loads(_get(API.format(key=key, sid=sid)))["response"]["data"]
    return pd.Series({r["period"]: float(r["value"]) for r in rows if r.get("value") not in (None, "")})


def from_xls(sid):
    df = pd.read_excel(io.BytesIO(_get(XLS.format(sid=sid), binary=True)), sheet_name="Data 1", skiprows=2)
    df.columns = ["date", "value"] + list(df.columns[2:])
    df = df.dropna(subset=["value"])
    return pd.Series(df.value.astype(float).values, index=pd.to_datetime(df.date).dt.strftime("%Y-%m"))


def fetch(sid):
    key, last = os.environ.get("EIA_API_KEY"), None
    for attempt in range(1, 4):
        for name, fn in ([("api", lambda: from_api(sid, key))] if key else []) + [("xls", lambda: from_xls(sid))]:
            try:
                s = fn()
                return s[s.index >= START]
            except Exception as ex:
                last = ex
                print(f"  {sid} via {name}, try {attempt}: {type(ex).__name__}: {ex}")
        time.sleep(10 * attempt)
    raise RuntimeError(f"{sid}: {last}")


if __name__ == "__main__":
    old = pd.read_csv(OUT) if OUT.exists() else pd.DataFrame(columns=["series_id", "month", "value"])
    frames = []
    for sid in SERIES:
        try:
            s = fetch(sid)
            frames.append(pd.DataFrame({"series_id": sid, "month": s.index, "value": s.values}))
            print(f"{sid}: {len(s)} months, latest {s.index[-1]} = {s.iloc[-1]:.3f}")
        except RuntimeError as ex:
            frames.append(old[old.series_id == sid])
            print(f"WARNING: could not reach EIA ({ex}); kept saved history for {sid}")
    pd.concat(frames, ignore_index=True).to_csv(OUT, index=False)
    print(f"Saved {OUT}")
