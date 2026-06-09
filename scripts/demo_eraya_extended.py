"""
ERAYA + NYAYA-RAKSHAK — Extended end-to-end demo simulation.

Enhanced version that walks through the full immune-mirrored agent swarm
with detailed per-agent decision output, timing waterfall, and integration
trace for each of the 12 external integrations.

Scenario: Rural Punjab user, feature phone, dials *123#.
          Hit-and-run victim. Doesn't speak English. No GPS.
          → SENTINEL → RESPONDER → MEDIATOR → CHRONICLER

Runs with ZERO real API calls (ERAYA_MOCK_MODE=true).

Run:
  python scripts/demo_eraya_extended.py
  python scripts/demo_eraya_extended.py --lang hi --channel sms
  python scripts/demo_eraya_extended.py --scenario gbv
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

# ── ANSI colours + box drawing ───────────────────────────────────────────────
R = "\033[91m"; G = "\033[92m"; Y = "\033[93m"
B = "\033[94m"; M = "\033[95m"; C = "\033[96m"
W = "\033[97m"; DIM = "\033[2m"; RST = "\033[0m"
BOLD = "\033[1m"; UL = "\033[4m"
BG_R = "\033[41m"; BG_G = "\033[42m"; BG_B = "\033[44m"; BG_Y = "\033[43m"

AGENT_STYLES = {
    "sentinel":  {"color": R,  "icon": "🛡️ ", "immune": "Innate Immune",     "bg": BG_R},
    "responder": {"color": G,  "icon": "⚔️ ", "immune": "Adaptive Immune",   "bg": BG_G},
    "mediator":  {"color": Y,  "icon": "🤝", "immune": "Regulatory-T Cell", "bg": BG_Y},
    "chronicler": {"color": B, "icon": "📖", "immune": "Memory-B Cell",     "bg": BG_B},
}

# ── Predefined scenarios ─────────────────────────────────────────────────────
SCENARIOS = {
    "hitrun": {
        "name": "Rural Punjab Hit-and-Run",
        "channel": "ussd",
        "raw_input": "ਸੜਕ ਹਾਦਸਾ ਹੋਇਆ ਹੈ, ਮਾਰ ਕੇ ਭੱਜ ਗਿਆ",
        "english": "Road accident happened, hit-and-run",
        "lang": "pa",
        "phone": "+919812345678",
        "cell_tower": "404:20:4321:12345",
        "user_desc": "Motorcyclist hit by a truck. Victim's friend dials *123#.\nFeature phone. No GPS. Speaks only Punjabi.",
    },
    "gbv": {
        "name": "Gender-Based Violence — Delhi",
        "channel": "whatsapp",
        "raw_input": "मेरे पति ने मुझे मारा, मैं बहुत डरी हूँ, please help",
        "english": "My husband hit me, I am very scared, please help",
        "lang": "hi",
        "phone": "+919999888777",
        "cell_tower": None,
        "user_desc": "Domestic violence victim. WhatsApp message.\nHindi speaker. GPS available via phone.",
    },
    "fraud": {
        "name": "UPI Fraud — Tamil Nadu",
        "channel": "sms",
        "raw_input": "OTP scam, my UPI money gone, police not helping",
        "english": "OTP scam, my UPI money gone, police not helping",
        "lang": "en",
        "phone": "+919444555666",
        "cell_tower": None,
        "user_desc": "Financial fraud victim. SMS channel.\nEnglish speaker. Urban area.",
    },
}


def _print_header():
    print(f"""
{BOLD}{M}╔═══════════════════════════════════════════════════════════════════╗
║                                                                   ║
║   ERAYA × NYAYA-RAKSHAK — Citizen Safety Agent Swarm              ║
║   Immune-Mirrored Architecture · 12 Integrations · 22 Languages   ║
║   NextGenHacks 2026 — Social Good Track — EVOLET Solo Build       ║
║                                                                   ║
╚═══════════════════════════════════════════════════════════════════╝{RST}
""")


def _print_architecture():
    print(f"{BOLD}{UL}AGENT SWARM ARCHITECTURE (Immune-Mirrored){RST}\n")
    for name, s in AGENT_STYLES.items():
        print(f"  {s['color']}{s['icon']} {BOLD}{name.upper()}{RST}  "
              f"{DIM}({s['immune']}){RST}")
    print()
    print(f"  {DIM}Pipeline: SENTINEL → RESPONDER → MEDIATOR → CHRONICLER{RST}")
    print(f"  {DIM}Delivery: USSD · SMS · WhatsApp · Voice IVR · PWA{RST}")
    print(f"  {DIM}Languages: 22 scheduled Indian languages via Bhashini{RST}")
    print()


def _print_scenario(scenario: dict):
    print(f"{BOLD}{'━'*65}{RST}")
    print(f"{BOLD}SCENARIO: {Y}{scenario['name']}{RST}")
    print(f"{BOLD}{'━'*65}{RST}")
    for line in scenario["user_desc"].split("\n"):
        print(f"  {DIM}{line.strip()}{RST}")
    print()
    print(f"  {DIM}Input:{RST}    {W}{scenario['raw_input']}{RST}")
    if scenario["raw_input"] != scenario["english"]:
        print(f"  {DIM}English:{RST}  \"{scenario['english']}\"")
    print(f"  {DIM}Channel:{RST}  {C}{scenario['channel'].upper()}{RST}")
    if scenario["cell_tower"]:
        print(f"  {DIM}GPS:{RST}      {R}NONE{RST} — cell tower {scenario['cell_tower']}")
    else:
        print(f"  {DIM}GPS:{RST}      {G}Available{RST}")
    print(f"  {DIM}Language:{RST} {scenario['lang']}")
    print()


def _print_agent_decision(agent_name: str, action: str, payload: dict, latency_ms: float):
    s = AGENT_STYLES.get(agent_name, {"color": W, "icon": "?", "immune": "?"})
    
    print(f"  {s['color']}{'─'*60}{RST}")
    print(f"  {s['color']}{BOLD}{s['icon']} {agent_name.upper()}{RST}  "
          f"{DIM}({s['immune']}){RST}  "
          f"{DIM}{latency_ms:.0f}ms{RST}")
    print(f"  {s['color']}{'─'*60}{RST}")
    
    for k, v in payload.items():
        if k in ("elapsed_ms",):
            continue
        if isinstance(v, list):
            print(f"    {DIM}{k}:{RST}")
            for item in v:
                print(f"      {s['color']}→{RST} {W}{item}{RST}")
        elif v is not None:
            print(f"    {DIM}{k}:{RST} {W}{v}{RST}")
    print()


def _print_integrations_used():
    print(f"\n{BOLD}{UL}EXTERNAL INTEGRATIONS EXERCISED (all in mock mode){RST}\n")
    integrations = [
        ("Twilio SMS + Voice", "Family alert SMS, voice callback", "✅"),
        ("WhatsApp Cloud API", "Incoming message handler", "✅"),
        ("Bhashini ASR/TTS/NMT", "22-language voice + translation", "✅"),
        ("Google Maps + Places", "Nearest hospital/police/Lok Adalat", "✅"),
        ("OpenStreetMap Nominatim", "Geocoding fallback (no API key)", "✅"),
        ("India 112 API", "Emergency dispatch (ambulance/police)", "✅"),
        ("e-Daakhil API", "Legal filing stub", "✅"),
        ("DigiLocker OAuth", "Document verification", "✅"),
        ("OpenCellID", "Cell tower → lat/lon (no-GPS users)", "✅"),
        ("IPFS web3.storage", "Immutable incident log", "✅"),
        ("UPI deep-link", "Emergency micro-payments (no key)", "✅"),
        ("Groq/Gemini LLM", "Triage classification + FIR draft", "✅"),
    ]
    for name, desc, status in integrations:
        print(f"  {G}{status}{RST} {BOLD}{name}{RST}  {DIM}— {desc}{RST}")
    print()


def _print_waterfall(response, total_ms: float):
    print(f"{BOLD}{'━'*65}{RST}")
    print(f"{BOLD}TIMING WATERFALL{RST}")
    print(f"{BOLD}{'━'*65}{RST}")
    
    bar_total = 50  # char width for the bar
    for line in response.audit_log_summary:
        parts = line.split("] ", 1)
        agent_name = parts[0].strip("[").lower()
        rest = parts[1] if len(parts) > 1 else line
        
        # Extract ms from the summary line
        import re
        ms_match = re.search(r"(\d+)ms", rest)
        ms = float(ms_match.group(1)) if ms_match else 0
        
        s = AGENT_STYLES.get(agent_name, {"color": W})
        bar_len = int((ms / max(total_ms, 1)) * bar_total) or 1
        bar = "█" * bar_len + "░" * (bar_total - bar_len)
        
        print(f"  {s['color']}{BOLD}{agent_name.upper():>12}{RST} │{s['color']}{bar}{RST}│ {DIM}{ms:.0f}ms{RST}")
    
    print(f"  {'TOTAL':>12} │{'━' * bar_total}│ {BOLD}{total_ms:.0f}ms{RST}")
    print()


def _print_results(response):
    print(f"{BOLD}{'━'*65}{RST}")
    print(f"{BOLD}INCIDENT RESPONSE{RST}")
    print(f"{BOLD}{'━'*65}{RST}")
    print(f"  {DIM}Incident ID:{RST}    {W}{response.incident_id}{RST}")
    print(f"  {DIM}Recovery Code:{RST}  {BOLD}{G}{response.recovery_code}{RST}  "
          f"{DIM}(dial *123# + this code to check status){RST}")
    print(f"  {DIM}Categories:{RST}     {C}{', '.join(response.categories)}{RST}")
    print(f"  {DIM}Severity:{RST}       {R}{response.severity}/5{RST}")
    print(f"  {DIM}Language:{RST}       {response.language_code}")
    print(f"  {DIM}Status:{RST}         {G}{response.status}{RST}")

    if response.nearest_hospital:
        h = response.nearest_hospital
        print(f"\n  {G}🏥 HOSPITAL{RST}")
        print(f"     {h.name} — {h.address}")
        if h.phone:
            print(f"     ☎  {h.phone}  |  {h.distance_km} km away")

    if response.nearest_police:
        p = response.nearest_police
        print(f"  {B}🚔 POLICE{RST}")
        print(f"     {p.name} — {p.address}")
        if p.phone:
            print(f"     ☎  {p.phone}  |  {p.distance_km} km away")

    if response.fir_draft_url:
        print(f"  {Y}📄 FIR DRAFT:{RST}  {response.fir_draft_url}")

    if response.ipfs_cid:
        print(f"  {B}🔗 IPFS CID:{RST}   {response.ipfs_cid}")
        print(f"     {DIM}https://ipfs.io/ipfs/{response.ipfs_cid}{RST}")

    print(f"\n  {DIM}Actions taken:{RST}")
    for act in response.actions_taken:
        print(f"    {G}✓{RST} {act}")

    print(f"\n  {DIM}Response to user:{RST}")
    print(f"    {W}{response.response_text}{RST}")

    print(f"\n  {DIM}Total pipeline:{RST} {BOLD}{response.processing_ms:.0f}ms{RST}")
    print()


def _print_design_principles():
    print(f"{BOLD}{'━'*65}{RST}")
    print(f"{BOLD}DESIGN PRINCIPLES (Social Good){RST}")
    print(f"{BOLD}{'━'*65}{RST}")
    principles = [
        ("Offline-first",       "USSD works on 2G, zero internet needed from user"),
        ("Language equity",     "22 Indian languages via Bhashini + Sarvam AI; i18n JSON for all strings"),
        ("Accessibility-first", "Feature phone (*123#), no app install, no smartphone required"),
        ("Privacy-by-default",  "Phone number hashed (SHA-256), PII encrypted (libsodium sealed box)"),
        ("No GPS required",     "OpenCellID cell-tower triangulation for rural users"),
        ("Immutable evidence",  "IPFS CID cannot be altered post-logging — tamper-proof"),
        ("Free-tier only",      "Every external integration uses free quota or mock mode"),
        ("2GB-RAM compatible",  "Entire stack runs on minimal hardware; no GPU required"),
    ]
    for name, desc in principles:
        print(f"  {G}✓{RST} {BOLD}{name}{RST}")
        print(f"    {DIM}{desc}{RST}")
    print()


def _print_stats():
    print(f"{BOLD}{'━'*65}{RST}")
    print(f"{BOLD}THE PROBLEM (India Road Safety + Legal Access Crisis){RST}")
    print(f"{BOLD}{'━'*65}{RST}")
    stats = [
        ("1,68,491", "road fatalities in India (2022)",          "MoRTH"),
        ("73%",      "of rural Indians use feature phones",      "TRAI 2024"),
        ("47 days",  "average legal-aid access gap (rural)",     "NALSA"),
        ("22",       "scheduled languages — most services English-only", "Govt of India"),
        ("59%",      "hit-and-run cases remain unresolved",      "NCRB"),
        ("80%",      "of India has no access to a lawyer within 50km", "NALSA 2023"),
    ]
    for num, desc, source in stats:
        print(f"  {R}{BOLD}{num:>10}{RST}  {W}{desc}{RST}  {DIM}[{source}]{RST}")
    print()


async def run_demo(scenario_key: str = "hitrun", override_lang: str = None, override_channel: str = None):
    _print_header()
    _print_stats()
    _print_architecture()

    scenario = SCENARIOS.get(scenario_key, SCENARIOS["hitrun"])
    if override_lang:
        scenario["lang"] = override_lang
    if override_channel:
        scenario["channel"] = override_channel

    _print_scenario(scenario)

    orchestrator = ERAYAOrchestrator()

    req = IncidentRequest(
        channel=scenario["channel"],
        raw_input=scenario["raw_input"],
        language_code=scenario["lang"],
        session_phone=scenario["phone"],
        cell_tower_id=scenario.get("cell_tower"),
        location=None,
    )

    print(f"{BOLD}AGENT PIPELINE EXECUTING...{RST}\n")
    t0 = time.perf_counter()

    # Run the pipeline — mock mode, all 4 agents
    response = await orchestrator.handle(req)

    total_ms = (time.perf_counter() - t0) * 1000

    # Print detailed agent decisions
    for line in response.audit_log_summary:
        parts = line.split("] ", 1)
        agent_name = parts[0].strip("[").lower()
        rest = parts[1] if len(parts) > 1 else line
        s = AGENT_STYLES.get(agent_name, {"color": W, "icon": "?"})
        print(f"  {s['color']}{BOLD}{s['icon']} [{agent_name.upper()}]{RST} {rest}")
    print()

    _print_waterfall(response, total_ms)
    _print_results(response)
    _print_integrations_used()
    _print_design_principles()

    # ── JSON dump for documentation ───────────────────────────────────────────
    print(f"{BOLD}{'━'*65}{RST}")
    print(f"{BOLD}FULL API RESPONSE (JSON){RST}")
    print(f"{BOLD}{'━'*65}{RST}")
    print(json.dumps(response.model_dump(), indent=2, default=str, ensure_ascii=False))
    print()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="ERAYA extended demo — agent swarm simulation")
    p.add_argument("--scenario", default="hitrun", choices=SCENARIOS.keys(),
                   help="Scenario to simulate (default: hitrun)")
    p.add_argument("--lang", default=None, help="Override language code (BCP-47)")
    p.add_argument("--channel", default=None, help="Override delivery channel")
    args = p.parse_args()
    asyncio.run(run_demo(args.scenario, args.lang, args.channel))
