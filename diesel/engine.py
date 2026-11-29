"""Diesel impact engine. All math lives here.

Prices (EIA weekly, via FRED):
  West Coast retail  - what trucks pay at the pump (includes on-road taxes)
  U.S. retail        - national comparison
  LA wholesale spot  - refinery/rack-level price; retail usually follows it with a lag

Farm (off-road) price estimate = West Coast retail - California diesel excise - federal diesel excise.
Dyed off-road diesel used in farm equipment is exempt from both excise taxes. (Sales tax and local
differences are not modeled.)
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


class Diesel:
    def __init__(self, root: Path | str = ROOT):
        r = Path(root)
        self.root = r
        d = pd.read_csv(r / "data" / "diesel_weekly.csv", parse_dates=["date"])
        self.series = pd.read_csv(r / "config" / "series.csv").set_index("role")
        self.s = {role: d[d.series_id == row.series_id].set_index("date").value.sort_index()
                  for role, row in self.series.iterrows()}
        self.taxes = pd.read_csv(r / "config" / "taxes.csv", parse_dates=["effective"])
        self.crops = pd.read_csv(r / "config" / "crops.csv")
        self.freight = pd.read_csv(r / "config" / "freight.csv")
        st = pd.read_csv(r / "config" / "settings.csv").set_index("setting").value
        self.budget_price = float(st["budget_offroad_price"])
        self.week = self.s["retail_west_coast"].index[-1]
        self.tax_total = self.tax_on(self.week)
        self.baseline = (pd.Timestamp(st["baseline_window_start"]), pd.Timestamp(st["baseline_window_end"]),
                         str(st["baseline_window_label"]))

    def tax_on(self, date) -> float:
        """Excise per gallon in effect on a date: the latest rate of each tax effective by then
        (the earliest known rate is used for dates before it)."""
        total = 0.0
        for _, g in self.taxes.groupby("tax"):
            g = g.sort_values("effective")
            eff = g[g.effective <= pd.Timestamp(date)]
            total += float((eff if len(eff) else g.head(1)).usd_per_gallon.iloc[-1])
        return round(total, 3)

    def farm_price_series(self) -> pd.Series:
        wc = self.s["retail_west_coast"]
        return pd.Series([v - self.tax_on(d) for d, v in wc.items()], index=wc.index)

    def baselines(self) -> dict:
        """Farm off-road price now vs: a year ago, last calendar year's average, and the pre-spike window."""
        fp = self.farm_price_series()
        now = float(fp.iloc[-1])
        prior_year = fp[fp.index.year == fp.index[-1].year - 1]
        a, b, label = self.baseline
        win = fp[(fp.index >= a) & (fp.index <= b)]
        out = {"now": round(now, 3)}
        if len(fp) > 52:
            out["year_ago"] = {"label": "a year ago", "price": round(float(fp.iloc[-53]), 3)}
        if len(prior_year):
            out["prior_year_avg"] = {"label": f"{fp.index[-1].year - 1} average", "price": round(float(prior_year.mean()), 3)}
        if len(win):
            out["pre_spike"] = {"label": label, "price": round(float(win.mean()), 3)}
        for k, v in out.items():
            if isinstance(v, dict):
                v["increase_per_gallon"] = round(now - v["price"], 3)
        return out

    @property
    def week_label(self) -> str:
        return self.week.strftime("%Y-%m-%d")

    # ---------- prices ----------
    def _moves(self, s: pd.Series) -> dict:
        def chg(n):
            if len(s) <= n:
                return None, None
            a, b = float(s.iloc[-1 - n]), float(s.iloc[-1])
            return round(b - a, 3), round((b / a - 1) * 100, 1)
        out = {"date": s.index[-1].strftime("%Y-%m-%d"), "price": round(float(s.iloc[-1]), 3)}
        for label, n in (("1_week", 1), ("4_weeks", 4), ("52_weeks", 52)):
            d, p = chg(n)
            out[f"change_{label}"], out[f"change_{label}_pct"] = d, p
        prior = s[s.index.year == s.index[-1].year - 1]
        ytd = s[s.index.year == s.index[-1].year]
        out["prior_year_avg"] = round(float(prior.mean()), 3) if len(prior) else None
        out["this_year_avg"] = round(float(ytd.mean()), 3)
        out["peak_since_2024"] = round(float(s.max()), 3)
        out["peak_date"] = s.idxmax().strftime("%Y-%m-%d")
        return out

    def prices(self) -> dict:
        wc, us, la = self.s["retail_west_coast"], self.s["retail_us"], self.s["wholesale_la"]
        out = {"week_of": self.week_label, "west_coast_retail": self._moves(wc), "us_retail": self._moves(us),
               "la_wholesale": self._moves(la)}
        common = wc.index.intersection(us.index)
        if len(common):
            d = common[-1]
            out["west_coast_premium_over_us"] = {"date": d.strftime("%Y-%m-%d"),
                                                 "premium": round(float(wc[d] - us[d]), 3)}
        # retail (Monday) vs wholesale (prior Friday): retail - wholesale spread
        spread = []
        for d, v in wc.items():
            w = la[(la.index <= d) & (la.index > d - pd.Timedelta(days=7))]
            if len(w):
                spread.append((d, float(v - w.iloc[-1])))
        if spread:
            sp = pd.Series(dict(spread))
            base = sp[sp.index.year < sp.index[-1].year]
            out["retail_minus_wholesale"] = {
                "date": sp.index[-1].strftime("%Y-%m-%d"), "spread": round(float(sp.iloc[-1]), 3),
                "average_before_this_year": round(float(base.mean()), 3) if len(base) else None,
                "note": "Retail minus LA wholesale on the latest week both exist. A spread far above its usual "
                        "level often narrows as retail catches up to lower wholesale prices."}
        out["la_wholesale_is_older"] = la.index[-1] < wc.index[-1] - pd.Timedelta(days=10)
        out["la_wholesale_is_stale"] = la.index[-1] < wc.index[-1] - pd.Timedelta(days=42)
        return out

    def offroad(self) -> dict:
        wc = self.s["retail_west_coast"]
        now = float(wc.iloc[-1]) - self.tax_total
        yago = float(wc.iloc[-53]) - self.tax_on(wc.index[-53]) if len(wc) > 52 else None
        return {"week_of": self.week_label, "estimated_farm_offroad_price": round(now, 3),
                "year_ago_estimate": round(yago, 3) if yago else None,
                "excise_taxes_backed_out": self.tax_total,
                "taxes": self.taxes.assign(effective=self.taxes.effective.dt.strftime("%Y-%m-%d")).to_dict("records"),
                "budget_price": self.budget_price,
                "vs_budget": round(now - self.budget_price, 3),
                "vs_budget_pct": round((now / self.budget_price - 1) * 100, 1)}

    # ---------- ag impact ----------
    def per_acre(self) -> list[dict]:
        """Diesel exposure per acre = the grower's own diesel (direct) + the fuel part of custom and
        contract work (spraying, shredding, harvest, hauling), which operators pass through in their rates.
        Custom fuel cost is scaled from the study's diesel price to today's farm price."""
        o = self.offroad()
        now, yago, bud = o["estimated_farm_offroad_price"], o["year_ago_estimate"], self.budget_price
        base = self.baselines()
        out = []
        for c in self.crops.itertuples():
            g = float(c.direct_diesel_gal_per_acre)
            fuel_in_custom = float(c.custom_fuel_sensitive_usd_per_acre) * float(c.fuel_share_of_custom)
            per_dollar = fuel_in_custom / float(c.study_diesel_price)   # custom fuel $ per $1/gal of diesel
            direct_now, custom_now = g * now, per_dollar * now
            gal_eq = g + per_dollar
            impacts = {f"increase_vs_{k}_per_acre": round(gal_eq * v["increase_per_gallon"], 2)
                       for k, v in base.items() if isinstance(v, dict)}
            out.append({
                "crop": c.crop, "direct_gal_per_acre": g, "gallons_equivalent_per_acre": round(gal_eq, 2),
                **impacts,
                "direct_cost_now": round(direct_now, 2),
                "custom_fuel_cost_now": round(custom_now, 2),
                "total_diesel_exposure_now": round(direct_now + custom_now, 2),
                "change_vs_year_ago_per_acre": round((g + per_dollar) * (now - yago), 2) if yago else None,
                "change_vs_budget_per_acre": round((g + per_dollar) * (now - bud), 2),
                "fuel_share_of_custom_assumed": float(c.fuel_share_of_custom),
                "source": c.source})
        return out

    def freight_costs(self) -> list[dict]:
        wc = self.s["retail_west_coast"]
        now, yago = float(wc.iloc[-1]), float(wc.iloc[-53]) if len(wc) > 52 else None
        out = []
        for f in self.freight.itertuples():
            miles = f.one_way_miles * (2 if str(f.empty_return).lower() == "yes" else 1)
            gal = miles / f.mpg
            per = lambda p: gal * p / f.payload
            out.append({"lane": f.lane, "round_trip_miles": miles, "gallons_per_trip": round(gal, 1),
                        "fuel_cost_per_trip": round(gal * now, 2),
                        f"fuel_cost_per_{f.unit}": round(per(now), 4),
                        f"change_per_{f.unit}_vs_year_ago": round(per(now) - per(yago), 4) if yago else None,
                        "uses": "West Coast retail (on-road, taxed)"})
        return out

    def farm_impact(self) -> dict:
        """Sample farm: annual diesel exposure (direct + custom pass-through) at today's price vs budget."""
        o = self.offroad()
        now, bud = o["estimated_farm_offroad_price"], self.budget_price
        gal_equiv = 0.0  # gallons-equivalent: direct gallons + custom fuel dollars per $1/gal
        for c in self.crops.itertuples():
            per_dollar = float(c.custom_fuel_sensitive_usd_per_acre) * float(c.fuel_share_of_custom) / float(c.study_diesel_price)
            gal_equiv += float(c.sample_farm_acres) * (float(c.direct_diesel_gal_per_acre) + per_dollar)
        return {"annual_gallons_equivalent": round(gal_equiv), "budget_price": bud, "current_price": now,
                "annual_cost_at_budget": round(gal_equiv * bud, 2), "annual_cost_at_current": round(gal_equiv * now, 2),
                "annual_variance": round(gal_equiv * (now - bud), 2),
                "per_10_cents": round(gal_equiv * 0.10, 2),
                "annual_increase_vs": {v["label"]: round(gal_equiv * v["increase_per_gallon"], 2)
                                       for v in self.baselines().values() if isinstance(v, dict)}}
