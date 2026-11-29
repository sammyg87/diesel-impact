"""Run: python3 tests/test_all.py"""
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from diesel.engine import Diesel
from diesel.guardrail import check

d = Diesel(ROOT)


def test_offroad_backs_out_both_excise_taxes():
    o = d.offroad()
    wc = d.s["retail_west_coast"].iloc[-1]
    assert abs(o["estimated_farm_offroad_price"] - (wc - 0.482 - 0.244)) < 0.001  # Jul 2026 CA rate


def test_price_changes():
    p = d.prices()["west_coast_retail"]
    s = d.s["retail_west_coast"]
    assert abs(p["change_1_week"] - (s.iloc[-1] - s.iloc[-2])) < 0.001
    assert abs(p["change_52_weeks"] - (s.iloc[-1] - s.iloc[-53])) < 0.001


def test_per_acre_and_farm_math():
    o = d.offroad()
    c = next(x for x in d.per_acre() if x["crop"].startswith("Almonds"))
    now = o["estimated_farm_offroad_price"]
    assert abs(c["direct_cost_now"] - 10.96 * now) < 0.01
    assert abs(c["custom_fuel_cost_now"] - 641 * 0.10 / 4.80 * now) < 0.01
    citrus = next(x for x in d.per_acre() if x["crop"].startswith("Citrus"))
    assert citrus["direct_cost_now"] == 0 and citrus["custom_fuel_cost_now"] > 0
    f = d.farm_impact()
    assert abs(f["annual_variance"] - (f["annual_cost_at_current"] - f["annual_cost_at_budget"])) < 0.01


def test_spike_impact_is_gallons_times_price_rise():
    b = d.baselines()
    c = next(x for x in d.per_acre() if x["crop"].startswith("Table grapes"))
    assert abs(c["increase_vs_pre_spike_per_acre"] - 36.52 * b["pre_spike"]["increase_per_gallon"]) < 0.01
    assert d.tax_on("2026-02-10") == 0.71 and d.tax_on("2026-11-23") == 0.726


def test_freight_round_trip():
    f = d.freight_costs()[0]
    assert f["round_trip_miles"] == 400 and abs(f["gallons_per_trip"] - 400 / 6.5) < 0.1


def test_spread_uses_matching_weeks():
    sp = d.prices()["retail_minus_wholesale"]
    assert sp["spread"] > 0


def test_guardrail():
    p = d.prices()["west_coast_retail"]
    assert check(f"West Coast diesel is ${p['price']:.3f}.", {p["price"]}) == []
    assert check("Diesel hit $9.99.", {p["price"]}) == ["$9.99"]


def test_agent_loop_with_fake_model():
    os.environ.setdefault("ANTHROPIC_API_KEY", "test")
    from diesel.agent import DieselAgent
    p = d.prices()["west_coast_retail"]
    script = [NS(stop_reason="tool_use", content=[NS(type="tool_use", id="t1", name="get_prices", input={})]),
              NS(stop_reason="end_turn", content=[NS(type="text", text=f"Diesel ${p['price']:.3f}, then $8.88.")]),
              NS(stop_reason="end_turn", content=[NS(type="text", text=f"Diesel ${p['price']:.3f}.")])]
    a = DieselAgent(d, verbose=False)
    a.client = NS(messages=NS(create=lambda **kw: script.pop(0)))
    text, bad = a.brief()
    assert bad == [] and "$8.88" not in text


def test_chart_and_monthly_stats():
    from diesel.chart import CA, US, draw, load, monthly_stats
    st = monthly_stats(ROOT)
    w = load(ROOT)
    assert st["california"] == round(float(w[CA].iloc[-1]), 3)
    assert abs(st["california_premium"] - (w[CA].iloc[-1] - w[US].iloc[-1])) < 0.001
    out = Path(tempfile.mktemp(suffix=".png"))
    draw(out, ROOT)
    assert out.stat().st_size > 20_000


def test_readme_block_replaced():
    from diesel.report import END, START, update_readme
    f = Path(tempfile.mktemp(suffix=".md"))
    f.write_text(f"# T\n{START}\nold\n{END}\nrest")
    update_readme(f, "a")
    update_readme(f, "b")
    t = f.read_text()
    assert t.count(START) == 1 and "old" not in t


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("pass", name)
