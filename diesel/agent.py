"""Weekly Diesel Impact Brief agent: Claude reads the computed numbers and writes the
commentary; code does all math; a guardrail checks every figure it writes.
"""
from __future__ import annotations

import json
import os

import anthropic

from .chart import monthly_stats
from .engine import Diesel
from .guardrail import check, collect_numbers

MODEL = os.environ.get("DIESEL_MODEL", "claude-sonnet-5-5")
MAX_TURNS = 15

TOOLS = [
    {"name": "get_prices", "description": "Latest weekly diesel prices: West Coast retail, U.S. retail, LA wholesale "
     "spot, with 1-week, 4-week and 52-week changes, this year's and last year's averages, the peak since 2024, the "
     "West Coast premium over the U.S., and the retail-minus-wholesale spread.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "get_farm_price", "description": "Estimated farm (dyed, off-road) diesel price: West Coast retail minus "
     "California and federal excise taxes, vs a year ago and vs a budget price.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "get_california_monthly", "description": "EIA monthly average retail diesel for California and the U.S.: "
     "latest month, California's premium over the U.S., change vs a year ago, whether it is the highest in EIA "
     "records (data_starts says how far back), "
     "and the high before this year. This is what the chart shows.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "get_ag_impact", "description": "Diesel exposure per acre by crop: the grower's own diesel (UC Davis cost "
     "studies) plus the fuel part of custom and contract work; the per-acre cost increase from the diesel price alone "
     "vs the pre-spike baseline, last year's average and a year ago (with the baseline prices); plus fuel cost per "
     "carton and per ton of feed for typical truck lanes.",
     "input_schema": {"type": "object", "properties": {}}},
]

SYSTEM = """You write a short weekly diesel brief for people in California agriculture: growers,
packers, dairies, feed and trucking. Plain, practical, neutral.

Rules:
- Every dollar figure and percent must come straight from a tool result. Never compute numbers.
- Lead with what moved this week and over 4 weeks, then what it means per acre and per load. For per acre,
  lead with the increase since the pre-spike baseline: what the 2026 diesel spike alone has cost per acre.
- Mention the farm (off-road) price is an estimate that backs out excise taxes.
- If the wholesale data is older than the retail data, say so instead of drawing conclusions from it. If it is
  stale (la_wholesale_is_stale), leave wholesale out of the brief entirely.
- You may note what to watch (for example the wholesale price or the retail-wholesale spread), but
  make no price predictions and give no buying or hedging advice.
- Per-acre figures: own-equipment diesel comes from UC Davis cost studies; in those studies most field work is
  custom, so much of a grower's diesel cost arrives through custom rates. Say the custom fuel share is an
  estimate. If a crop's source says ILLUSTRATIVE, say so.
- 120-170 words: one short paragraph plus 2-3 bullets. No headings."""

TASK = "Write this week's Diesel Impact Brief. Use all four tools; mention the California monthly picture in one sentence."


class DieselAgent:
    def __init__(self, d: Diesel | None = None, model: str = MODEL, verbose: bool = True):
        self.d = d or Diesel()
        self.client = anthropic.Anthropic()
        self.model, self.verbose = model, verbose
        self.allowed: set[float] = set()

    def _run_tool(self, name: str):
        d = self.d
        if name == "get_prices":
            return d.prices()
        if name == "get_farm_price":
            return d.offroad()
        if name == "get_california_monthly":
            return monthly_stats(self.d.root)
        if name == "get_ag_impact":
            return {"baselines": d.baselines(), "per_acre": d.per_acre(), "freight": d.freight_costs()}
        raise ValueError(f"unknown tool {name}")

    def _loop(self, messages: list) -> str:
        for _ in range(MAX_TURNS):
            resp = self.client.messages.create(model=self.model, max_tokens=2000, system=SYSTEM,
                                               tools=TOOLS, messages=messages)
            messages.append({"role": "assistant", "content": resp.content})
            if resp.stop_reason != "tool_use":
                return "".join(b.text for b in resp.content if b.type == "text").strip()
            results = []
            for b in resp.content:
                if b.type != "tool_use":
                    continue
                if self.verbose:
                    print(f"  -> {b.name}()")
                try:
                    out = self._run_tool(b.name)
                    self.allowed |= collect_numbers(out)
                    content, err = json.dumps(out, default=str), False
                except Exception as ex:
                    content, err = f"Error: {ex}", True
                results.append({"type": "tool_result", "tool_use_id": b.id, "content": content, "is_error": err})
            messages.append({"role": "user", "content": results})
        raise RuntimeError("Agent did not finish within the turn limit.")

    def brief(self) -> tuple[str, list[str]]:
        messages = [{"role": "user", "content": TASK}]
        text = self._loop(messages)
        bad = check(text, self.allowed)
        if bad:
            if self.verbose:
                print(f"  guardrail: {len(bad)} unverified figure(s) {bad}; asking for a fix")
            messages.append({"role": "user", "content": f"These figures don't match any tool result: {bad}. "
                             "Rewrite the brief using only numbers returned by tools. Output only the brief."})
            text = self._loop(messages)
            bad = check(text, self.allowed)
        return text, bad
