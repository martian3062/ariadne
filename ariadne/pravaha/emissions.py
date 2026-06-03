"""
PRAVAHA — CO₂ / fuel-saved metric via SUMO HBEFA emission outputs.

SUMO ships HBEFA (Handbook Emission Factors for Road Transport) built-in.
No new dependency — just parse sumo's --emission-output XML.

Two viability metrics for free:
  - CO₂ tonnes saved vs baseline (fixed-time signals)
  - Litres of fuel saved

Both appear next to the wait-time number in the dashboard.
A BTP / Flipkart panel loves a sustainability KPI.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional, Tuple


# HBEFA fuel density (g/litre): petrol 740, diesel 840
_FUEL_DENSITY = {"petrol": 740.0, "diesel": 840.0}
_CO2_PER_LITRE = {"petrol": 2310.0, "diesel": 2640.0}  # grams CO₂ per litre


@dataclass
class EmissionSummary:
    """Aggregated emission delta for one simulation run."""
    scenario_label: str
    co2_grams: float
    fuel_grams: float
    fuel_litres_petrol: float
    co2_kg: float
    vehicles_counted: int

    def vs_baseline(self, baseline: "EmissionSummary") -> "EmissionDelta":
        return EmissionDelta(
            co2_saved_kg=baseline.co2_kg - self.co2_kg,
            fuel_saved_litres=baseline.fuel_litres_petrol - self.fuel_litres_petrol,
            co2_saved_pct=(baseline.co2_kg - self.co2_kg) / max(baseline.co2_kg, 1e-9) * 100,
        )


@dataclass
class EmissionDelta:
    co2_saved_kg: float
    fuel_saved_litres: float
    co2_saved_pct: float

    @property
    def co2_saved_tonnes(self) -> float:
        return self.co2_saved_kg / 1000.0

    def summary_line(self) -> str:
        return (
            f"{self.co2_saved_tonnes:.3f} tonnes CO₂ saved "
            f"({self.co2_saved_pct:.1f}%) · "
            f"{self.fuel_saved_litres:.1f} litres fuel saved"
        )


def parse_sumo_emissions(xml_path: str | Path) -> EmissionSummary:
    """
    Parse SUMO --emission-output XML file.
    Returns aggregated CO₂ and fuel across all vehicles/timesteps.

    SUMO outputs per-vehicle per-timestep rows like:
      <vehicle id="veh0" CO2="1234.5" fuel="0.52" ... />
    """
    tree = ET.parse(str(xml_path))
    root = tree.getroot()

    total_co2 = 0.0
    total_fuel = 0.0
    vehicles: set = set()

    for elem in root.iter("vehicle"):
        co2 = float(elem.get("CO2", 0.0))     # mg/s at that timestep
        fuel = float(elem.get("fuel", 0.0))   # mg/s at that timestep
        dt = float(elem.get("duration", 1.0))  # integration window (s)

        # SUMO emits mg/s; integrate over dt to get mg, convert to g
        total_co2 += co2 * dt / 1000.0
        total_fuel += fuel * dt / 1000.0
        vehicles.add(elem.get("id", ""))

    fuel_litres = total_fuel / _FUEL_DENSITY["petrol"]

    return EmissionSummary(
        scenario_label=Path(xml_path).stem,
        co2_grams=total_co2,
        fuel_grams=total_fuel,
        fuel_litres_petrol=fuel_litres,
        co2_kg=total_co2 / 1000.0,
        vehicles_counted=len(vehicles),
    )


def compare_scenarios(
    rl_emission_xml: str | Path,
    baseline_emission_xml: str | Path,
) -> EmissionDelta:
    """
    Compare RL-controlled signals vs fixed-time baseline.
    Call this after both SUMO runs complete.
    """
    rl = parse_sumo_emissions(rl_emission_xml)
    baseline = parse_sumo_emissions(baseline_emission_xml)
    return rl.vs_baseline(baseline)
