"""
ERAYA — End-to-end demo simulation.

Scenario: Rural Punjab user, feature phone, dials *123#.
          Hit-and-run victim. Doesn't speak English. No GPS.

Runs with ZERO real API calls (ERAYA_MOCK_MODE=true).
Prints each agent's decision with timing and reasoning.

Run:
  python scripts/demo_eraya.py
  python scripts/demo_eraya.py --lang pa  (Punjabi output)
  python scripts/demo_eraya.py --channel sms
"""
from __future__ import annotations

import asyncio
import argparse
import json
import os
import sys
import time
from pathlib import Path

# Ensure repo root and backend are on sys.path
repo_root = Path(__file__).parent.parent
sys.path.insert(0, str(repo_root))
sys.path.insert(0, str(repo_root / "backend"))

# Force mock mode for the demo
os.environ["ERAYA_MOCK_MODE"] = "true"

from eraya.orchestrator import ERAYAOrchestrator
from eraya.schemas.incident import IncidentRequest, DeliveryChannel

# ── ANSI colours ─────────────────────────────────────────────────────────────
R = "\033[91m"; G = "\033[92m"; Y = "\033[93m"
B = "\033[94m"; M = "\033[95m"; C = "\033[96m"
W = "\033[97m"; DIM = "\033[2m"; RST = "\033[0m"
BOLD = "\033[1m"

AGENT_COLOURS = {
    "sentinel": R,
    "responder": G,
    "mediator": Y,
    "chronicler": B,
}

def _print_banner():
    print(f"""
{BOLD}{M}╔═══════════════════════════════════════════════════════════╗
║  ERAYA — Immune-Mirrored Citizen Safety Swarm             ║
║  SENTINEL · RESPONDER · MEDIATOR · CHRONICLER             ║
║  NextGenHacks 2026 — EVOLET Solo Build                    ║
╚═══════════════════════════════════════════════════════════╝{RST}
""")

def _print_scenario():
    print(f"{BOLD}SCENARIO:{RST}")
    print(f"  {DIM}User:{RST}     Rural Punjab, feature phone, dials *123#")
    print(f"  {DIM}Input:{RST}    ਸੜਕ ਹਾਦਸਾ ਹੋਇਆ ਹੈ, ਮਾਰ ਕੇ ਭੱਜ ਗਿਆ")
    print(f"  {DIM}English:{RST}  \"Road accident happened, hit-and-run\"")
    print(f"  {DIM}Channel:{RST}  USSD (*123#)")
    print(f"  {DIM}GPS:{RST}      NONE — using cell tower 404:20:4321:12345")
    print(f"  {DIM}Language:{RST} Punjabi (pa)")
    print()

def _print_agent(name: str, action: str, payload: dict, latency_ms: float):
    color = AGENT_COLOURS.get(name, W)
    print(f"{color}{BOLD}[{name.upper()}]{RST} {action}  {DIM}({latency_ms:.0f}ms){RST}")
    for k, v in payload.items():
        if isinstance(v, list):
            for item in v:
                print(f"  {DIM}→{RST} {C}{item}{RST}")
        elif v is not None:
            print(f"  {DIM}{k}:{RST} {W}{v}{RST}")
    print()

async def run_demo(channel: str = "ussd", lang: str = "pa"):
    _print_banner()
    _print_scenario()

    orchestrator = ERAYAOrchestrator()

    req = IncidentRequest(
        channel=channel,
        raw_input="ਸੜਕ ਹਾਦਸਾ ਹੋਇਆ ਹੈ, ਮਾਰ ਕੇ ਭੱਜ ਗਿਆ",
        language_code=lang,
        session_phone="+919812345678",          # will be hashed
        cell_tower_id="404:20:4321:12345",       # MCC:MNC:LAC:CID
        location=None,                           # no GPS
    )

    print(f"{BOLD}PIPELINE RUNNING...{RST}\n")
    t0 = time.perf_counter()

    response = await orchestrator.handle(req)

    total_ms = (time.perf_counter() - t0) * 1000

    # Print each agent's decision from audit log
    for line in response.audit_log_summary:
        parts = line.split("] ", 1)
        agent_name = parts[0].strip("[").lower()
        rest = parts[1] if len(parts) > 1 else line
        color = AGENT_COLOURS.get(agent_name, W)
        print(f"  {color}{BOLD}[{agent_name.upper()}]{RST} {rest}")
    print()

    # ── Results ──────────────────────────────────────────────────────────────
    print(f"{BOLD}{'─'*60}{RST}")
    print(f"{BOLD}FINAL RESPONSE{RST}")
    print(f"{BOLD}{'─'*60}{RST}")
    print(f"  {DIM}Incident ID:{RST}    {W}{response.incident_id}{RST}")
    print(f"  {DIM}Recovery Code:{RST}  {BOLD}{G}{response.recovery_code}{RST}  {DIM}(dial *123# + this code to check status){RST}")
    print(f"  {DIM}Categories:{RST}     {C}{', '.join(response.categories)}{RST}")
    print(f"  {DIM}Severity:{RST}       {R}{response.severity}/5{RST}")
    print(f"  {DIM}Language:{RST}       {response.language_code}")
    print(f"  {DIM}Status:{RST}         {G}{response.status}{RST}")

    if response.nearest_hospital:
        h = response.nearest_hospital
        print(f"  {DIM}Hospital:{RST}       {G}{h.name}{RST} — {h.address}")
        if h.phone:
            print(f"              ☎  {h.phone}")

    if response.nearest_police:
        p = response.nearest_police
        print(f"  {DIM}Police:{RST}         {h.name if False else p.name}{RST} — {p.address}")

    if response.fir_draft_url:
        print(f"  {DIM}FIR Draft:{RST}      {Y}{response.fir_draft_url}{RST}")

    if response.ipfs_cid:
        print(f"  {DIM}IPFS CID:{RST}       {B}{response.ipfs_cid}{RST}")
        print(f"              {DIM}https://ipfs.io/ipfs/{response.ipfs_cid}{RST}")

    print(f"\n  {DIM}Actions taken:{RST}")
    for act in response.actions_taken:
        print(f"    {G}✓{RST} {act}")

    print(f"\n  {DIM}Response (Punjabi):{RST}")
    print(f"    {W}{response.response_text}{RST}")

    print(f"\n  {DIM}Total processing:{RST} {BOLD}{total_ms:.0f}ms{RST}")
    print()

    # ── Privacy / ethics callout ──────────────────────────────────────────────
    print(f"{BOLD}DESIGN PRINCIPLES:{RST}")
    print(f"  {G}✓{RST} Offline-first: works on 2G USSD, zero internet needed from user")
    print(f"  {G}✓{RST} Language equity: Punjabi response, 22 Indian languages total")
    print(f"  {G}✓{RST} Accessibility: feature phone (*123#), no smartphone required")
    print(f"  {G}✓{RST} Privacy-by-default: phone number hashed (SHA-256), PII sealed-box encrypted")
    print(f"  {G}✓{RST} Immutable evidence: IPFS CID cannot be altered after logging")
    print(f"  {G}✓{RST} No GPS required: cell-tower triangulation for rural users")
    print(f"  {G}✓{RST} Mock mode: this entire demo ran with zero external API calls")
    print()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="ERAYA demo — hit-and-run Punjab scenario")
    p.add_argument("--lang", default="pa", help="BCP-47 language code (default: pa)")
    p.add_argument("--channel", default="ussd", help="Delivery channel (default: ussd)")
    args = p.parse_args()
    asyncio.run(run_demo(args.channel, args.lang))
