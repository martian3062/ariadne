"""
PRAVAHA API — signal control status + CO₂/fuel-saved metrics.

Endpoints:
  GET  /pravaha/metrics          — current CO₂ + fuel saved vs baseline
  GET  /pravaha/signals          — live phase state for all junctions
  POST /pravaha/signals/override — manual phase override
  GET  /pravaha/emissions/live   — SSE stream of per-step CO₂ (mg/s)
"""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, Optional

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ariadne.pravaha.emissions import compare_scenarios, EmissionDelta

router = APIRouter(prefix="/pravaha", tags=["pravaha"])

EMISSION_DIR = Path("E:/cache/sumo/emissions")

# Cached last-computed delta (updated by background task after each SUMO run)
_last_delta: Optional[EmissionDelta] = None
_live_co2_queue: list = []


@router.get("/metrics")
async def emission_metrics():
    """
    CO₂ and fuel saved by RL-controlled signals vs fixed-time baseline.
    Returns last computed delta — updated after each completed SUMO episode.
    """
    rl_xml = EMISSION_DIR / "rl_run.xml"
    baseline_xml = EMISSION_DIR / "baseline_run.xml"

    if rl_xml.exists() and baseline_xml.exists():
        delta = compare_scenarios(rl_xml, baseline_xml)
        return {
            "co2_saved_kg": round(delta.co2_saved_kg, 3),
            "co2_saved_tonnes": round(delta.co2_saved_tonnes, 5),
            "fuel_saved_litres": round(delta.fuel_saved_litres, 2),
            "co2_saved_pct": round(delta.co2_saved_pct, 1),
            "summary": delta.summary_line(),
        }

    return {
        "co2_saved_kg": 0.0,
        "co2_saved_tonnes": 0.0,
        "fuel_saved_litres": 0.0,
        "co2_saved_pct": 0.0,
        "summary": "No simulation data yet — run PRAVAHA signal control first.",
    }


@router.get("/signals")
async def signal_states():
    """Live phase state from the running SUMO instance (if active)."""
    # In live deployment, this reads from a shared state dict populated
    # by sumo_runner.py running in a background thread.
    state_file = Path("E:/cache/sumo/signal_state.json")
    if state_file.exists():
        return json.loads(state_file.read_text())
    return {"status": "no_simulation_running"}


class PhaseOverride(BaseModel):
    junction_id: str
    phase: int
    duration_s: Optional[int] = None


@router.post("/signals/override")
async def override_phase(body: PhaseOverride):
    """
    Manual phase override — writes to a command file that sumo_runner reads.
    Used by BTP operators for incident management (e.g., clear ambulance path).
    """
    cmd_file = Path("E:/cache/sumo/override_cmd.json")
    cmd_file.parent.mkdir(parents=True, exist_ok=True)
    cmd = body.model_dump()
    cmd_file.write_text(json.dumps(cmd))
    return {"status": "queued", "command": cmd}


@router.get("/emissions/live")
async def emissions_live(request: Request):
    """SSE stream of live CO₂ emission rate (mg/s) from running SUMO."""
    async def gen() -> AsyncGenerator[str, None]:
        co2_file = Path("E:/cache/sumo/live_co2.txt")
        while True:
            if await request.is_disconnected():
                break
            co2 = 0.0
            if co2_file.exists():
                try:
                    co2 = float(co2_file.read_text().strip())
                except ValueError:
                    pass
            yield f"data: {json.dumps({'co2_mg_s': round(co2, 2)})}\n\n"
            await asyncio.sleep(1.0)

    return StreamingResponse(gen(), media_type="text/event-stream")
