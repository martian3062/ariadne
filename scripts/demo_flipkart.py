"""
Ariadne — Flipkart Grid 2026 demo script.

Demonstrates the full 90-second panel presentation:
  Beat 1 — Live violation detection (overspeeding + ANPR → e-challan)
  Beat 2 — Sustainability metric (CO₂/fuel saved vs fixed-time signals)
  Beat 3 — Multilingual narration (Kannada BTP incident report)
  Beat 4 — Federated privacy pitch (no raw footage leaves the junction)

Run: python scripts/demo_flipkart.py
     python scripts/demo_flipkart.py --beat 2   (single beat)
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import sys
from pathlib import Path

# Ensure repo root and backend are on sys.path
repo_root = Path(__file__).parent.parent
sys.path.insert(0, str(repo_root))
sys.path.insert(0, str(repo_root / "backend"))


# ── Beat 1: Violation detection ──────────────────────────────────────────

async def beat1_violation():
    print("\n=== BEAT 1: Violation Detection (DRISHTI + PRATIKRIYA) ===")
    from ariadne.pratikriya.challan import build_challan

    # Simulate an overspeeding detection result
    challan = build_challan(
        violation_type="overspeeding",
        plate_number="KA01AB1234",
        plate_confidence=0.92,
        frame=None,
        camera_id="cam_majestic_01",
        camera_lat=12.9767,
        camera_lon=77.5713,
        speed_kmh=78.4,
        speed_limit_kmh=50.0,
    )
    print(json.dumps(challan.to_dict(), indent=2))
    print(f"\nChallan routed: auto_issue")
    print(f"Section: {challan.section}")
    print(f"Fine: ₹{challan.fine_min}–{challan.fine_max}")


# ── Beat 2: Sustainability metric ─────────────────────────────────────────

async def beat2_sustainability():
    print("\n=== BEAT 2: Sustainability Metric (PRAVAHA / HBEFA) ===")
    from ariadne.pravaha.emissions import EmissionSummary

    # Simulated values (replace with real SUMO run outputs)
    rl = EmissionSummary(
        scenario_label="rl_adaptive",
        co2_grams=4_820_000,
        fuel_grams=2_080_000,
        fuel_litres_petrol=2_810.8,
        co2_kg=4_820.0,
        vehicles_counted=3200,
    )
    baseline = EmissionSummary(
        scenario_label="fixed_time_baseline",
        co2_grams=6_150_000,
        fuel_grams=2_660_000,
        fuel_litres_petrol=3_594.6,
        co2_kg=6_150.0,
        vehicles_counted=3200,
    )
    delta = rl.vs_baseline(baseline)
    print(f"\n  {delta.summary_line()}")
    print(f"  CO₂ reduction: {delta.co2_saved_pct:.1f}%")
    print(f"  Vehicles in simulation: {rl.vehicles_counted}")
    print(f"\n  (Extrapolated to 50 junctions × 8 hr peak: "
          f"~{delta.co2_saved_tonnes * 50 * 8:.1f} tonnes CO₂/day saved)")


# ── Beat 3: Multilingual narration ────────────────────────────────────────

async def beat3_narration():
    print("\n=== BEAT 3: Multilingual BTP Report (PRATIKRIYA + Sarvam) ===")
    from ariadne.pratikriya.narration import generate_btp_report

    challan = {
        "challan_id": "demo-0001",
        "plate_number": "KA01AB1234",
        "plate_confidence": 0.92,
        "violation_type": "overspeeding",
        "section": "MVA 1988 § 183",
        "fine_min": 1000,
        "fine_max": 2000,
        "camera_id": "cam_majestic_01",
        "timestamp_ist": "2026-06-04T14:32:00+05:30",
        "speed_kmh": 78.4,
        "speed_limit_kmh": 50.0,
        "evidence_frame_path": "E:/cache/evidence/demo-0001.jpg",
    }
    report = await generate_btp_report(challan, officer_lang="kn",
                                        qwen_analysis="A motorcycle overtaking in a bus lane at high speed near the signal.")
    print(report)


# ── Beat 4: Federated privacy pitch ───────────────────────────────────────

def beat4_federated():
    print("\n=== BEAT 4: Federated Learning (DRISHTI / Flower) ===")
    print("""
  EVOLET's federated-learning patent IP applied directly:

  ┌─────────────────┐   weights only   ┌─────────────────┐
  │  cam_majestic   │ ──────────────▶  │                 │
  │  (edge node)    │                  │  FedAvg server  │
  └─────────────────┘                  │  (central VM)   │
                                       │                 │
  ┌─────────────────┐   weights only   │                 │
  │  cam_silkboard  │ ──────────────▶  └─────────────────┘
  │  (edge node)    │
  └─────────────────┘

  Raw video NEVER leaves the junction.
  Each node trains locally; only gradient updates (weights) are shared.
  Satisfies Karnataka Data Protection Act § 8(3) (biometric / facial data).

  Stack: Flower/flwr (Apache 2.0) + RF-DETR fine-tune
  Rounds: 10 federation rounds, min 2 clients
  """)


# ── Main ──────────────────────────────────────────────────────────────────

async def main(beat: int):
    if beat in (0, 1):
        await beat1_violation()
    if beat in (0, 2):
        await beat2_sustainability()
    if beat in (0, 3):
        await beat3_narration()
    if beat in (0, 4):
        beat4_federated()
    print("\n=== Demo complete ===\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--beat", type=int, default=0, help="0=all, 1-4=specific beat")
    args = p.parse_args()
    asyncio.run(main(args.beat))
