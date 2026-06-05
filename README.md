# NYAYA-RAKSHAK + ARIADNE

**न्याय-रक्षक · आरियाडनी**

> Two systems. One repo. Zero compromise on road safety.

---

## Systems at a Glance

| System | Purpose | Event |
|--------|---------|-------|
| **NYAYA-RAKSHAK** | Multilingual road-safety chatbot — emergency triage + legal advisory | IIT Madras Road Safety Hackathon 2026 |
| **ARIADNE** | Smart traffic intelligence — real-time violation detection, adaptive signals, CO₂ metrics | Flipkart Grid 2026 |

Both share the same repo, the same language stack (Sarvam AI), and the same backend monorepo. ARIADNE adds its own FastAPI app on port 8002 with a live dashboard.

---

# NYAYA-RAKSHAK — न्याय-रक्षक

**The Protector Who Knows the Law**

> One chatbot · Every road user · Every road situation · 22+ Indian languages

IIT Madras Road Safety Hackathon 2026 — Topic: RoadSoS + DriveLegal hybrid

## What It Does

NYAYA-RAKSHAK is a unified multilingual AI chatbot that handles the full road-safety lifecycle through a single conversational interface — accessible via WhatsApp, SMS, and Web.

The system auto-detects whether a user needs emergency help or legal guidance and routes accordingly:

| Mode | Trigger | What happens |
|------|---------|--------------|
| **RAKSHAK** (Emergency) | "accident", "bleeding", "unconscious", दुर्घटना, … | Location resolved → nearest trauma center routed → 108 dispatch → first-aid steps in user's language |
| **NYAYA** (Legal) | "fine", "challan", "FIR", "helmet", jurmana, … | Motor Vehicles Act retrieved → citation-grounded answer → procedure steps (FIR / insurance / contest) |
| **Handoff** | "ambulance came, now what?" | Detects incident is stabilised → switches from emergency to legal next-steps in the same conversation |

## Architecture

```
USER (WhatsApp / SMS / Web)
        │
        ▼
LANGUAGE GATEWAY
  Lingua detect → Sarvam translate (22 Indian languages)
  NLLB-200 fallback (Burmese, Thai, Dzongkha)
        │
        ▼
INTENT CLASSIFIER
  Deterministic keyword guard (zero-latency emergency trigger)
  + Groq Llama 3.3 70B structured output (PydanticAI)
        │
   ┌────┴────┐
   ▼         ▼
RAKSHAK    NYAYA
  │           │
  ├ PostGIS   ├ Pinecone RAG (bge-m3 embeddings)
  │   hospital│   MVA 1988 + state amendments
  ├ OSM       ├ Neo4j knowledge graph
  │   routing │   fine amounts, jurisdictions
  ├ First-aid ├ Citation enforcement
  │   corpus  │   (no hallucinated fine amounts)
  └ 108/SMS   └ Procedure advisor
    dispatch      FIR / insurance / contest
        │
        ▼
TRANSLATE OUTPUT → USER'S LANGUAGE
```

**LangGraph** orchestrates the stateful workflow. **PydanticAI** enforces structured outputs. Every node is independently testable.

## Tech Stack

| Layer | Choice |
|-------|--------|
| Web UI | Next.js 16 + React 19 + Tailwind v4 + shadcn/ui |
| API | FastAPI + Python 3.12 + uv |
| Agent orchestration | LangGraph + PydanticAI |
| Primary LLM | Groq Llama 3.3 70B (< 300 ms classification) |
| Indian language AI | Sarvam AI (saarika STT, bulbul TTS, mayura translate) |
| BIMSTEC fallback | NLLB-200 via HuggingFace Inference API |
| Language detection | Lingua v2 (10 Indic + Thai) |
| Vector store | Pinecone (bge-m3 1024-dim embeddings) |
| Graph DB | Neo4j Community (legal knowledge graph) |
| Relational DB | PostgreSQL 16 + pgvector + PostGIS |
| Cache / Queue | Redis + Celery |
| Geocoding | OSM Nominatim (free, no API key) |
| Routing | OSRM (self-hosted Docker) |
| Web scraping | Firecrawl (law gazette ingestion) |
| Observability | structlog + Sentry + OpenTelemetry |
| Deploy | Docker Compose → Railway / Fly.io |

## Quick Start

### Prerequisites
- Docker Desktop (for PostgreSQL, Redis, Neo4j)
- Python 3.12 + [uv](https://docs.astral.sh/uv/)
- Node.js 22+

### 1. Clone and configure

```bash
git clone <repo>
cd nyaya-rakshak
cp .env.example .env
# Edit .env — add your GROQ_API_KEY, SARVAM_API_KEY, PINECONE_API_KEY
```

### 2. Start infrastructure

```bash
docker compose up postgres redis neo4j -d
# Wait ~30s for Neo4j to initialise
```

### 3. Start the backend

```bash
cd backend
uv venv .venv --python 3.12
uv pip install -e ".[dev]"
.venv/Scripts/uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

### 4. Start the frontend

```bash
cd frontend
npm install
npm run dev
# Opens at http://localhost:3000
```

### 5. Seed data

```bash
# Seed 14 trauma centres (TN, KA, MH, Delhi, WB + BD, NP)
cd backend
.venv/Scripts/python ../scripts/seed_hospitals.py

# Ingest legal corpus (place PDFs in data/legal/ first)
.venv/Scripts/python ../scripts/ingest_legal.py
```

## API Endpoints

### Health
```
GET /health
→ {"status": "ok", "service": "nyaya-rakshak"}
```

### Web Chat
```
POST /chat/message
Body: {"message": "string", "session_id": "string|null"}
→ {
    "session_id": "uuid",
    "response": "string",
    "mode": "emergency|legal|handoff|unknown",
    "urgency": "critical|high|medium|low",
    "actions_taken": ["dispatch_108_sent", "hospital_located:Apollo"],
    "citations": [{"act_name": "...", "section": "...", "fine_min": 1000}],
    "detected_language": "hi"
  }

GET  /chat/session/{id}/history
DELETE /chat/session/{id}
```

### WhatsApp Webhook
```
GET  /webhook/whatsapp   ← Meta verification handshake
POST /webhook/whatsapp   ← Incoming messages
```

## Demo Script (90 seconds)

**Beat 1 — Emergency** (Tamil input via WhatsApp):
> இரண்டு பேர் காயம் பட்டிருக்காங்க, ஒருத்தர் தலையில் இரத்தம் வருது, Anna Salai metro station அருகே

Expected: Nearest trauma center + ETA + first-aid steps + 108 dispatch — in Tamil.

**Beat 2 — Mode switch** (8 min later):
> Ambulance வந்தாச்சு. அவன் hospital-ல இருக்கான். இப்போ என்ன பண்ணணும்?

Expected: Cross-mode handoff → FIR steps + insurance procedure — in Tamil.

**Beat 3 — Legal** (Tamil):
> Police ennoda friend தப்பு-ன்னு சொல்றாங்க. Spot-la fine கட்டச் சொல்றாங்க. கட்டணுமா?

Expected: MVA Section 184 cited, ₹1000–5000 range, right to contest — in Tamil.

## Legal Corpus

Place PDFs in `data/legal/` before running `scripts/ingest_legal.py`:

```
data/legal/
├── india/
│   ├── mvact_1988.pdf              ← Motor Vehicles Act 1988 (India Code)
│   ├── karnataka_mv_rules_2019.pdf
│   ├── tn_mv_rules_2020.pdf
│   ├── mh_mv_rules.pdf
│   └── delhi_mv_rules.pdf
└── bimstec/
    ├── bangladesh/road_transport_act_2018.pdf
    └── nepal/motor_vehicles_act.pdf
```

## Safety Design Decisions

1. **Emergency default** — classifier always routes to RAKSHAK on ambiguity. Safety > accuracy.
2. **Keyword guard** — 25+ emergency keywords (English + Devanagari + Tamil) bypass the LLM entirely. Zero-latency emergency detection.
3. **Citation enforcement** — NYAYA refuses to answer if retrieval confidence < 0.55. Says "I don't have a verified answer" rather than hallucinating fine amounts.
4. **First-aid is WHO-grade only** — no model-generated medical advice. Steps come from a curated WHO/AHA corpus, injected verbatim.
5. **No location without consent** — location is only processed when the user volunteers it in their message.

---

# ARIADNE — आरियाडनी

**Smart Traffic Intelligence Platform**

> DRISHTI sees · PRATIKRIYA enforces · PRAVAHA optimises

Flipkart Grid 2026 — Real-Time Traffic Management

## What It Does

ARIADNE is a three-module smart traffic platform that turns junction cameras into an end-to-end enforcement and optimisation system — no radar, no per-camera ML engineers, no footage leaving the junction.

| Module | Role | Key output |
|--------|------|-----------|
| **DRISHTI** (perception) | RF-DETR detection + ANPR + speed + ReID | Violation events per vehicle |
| **PRATIKRIYA** (enforcement) | e-Challan builder + active learning + narration | Legally-formatted challan packet |
| **PRAVAHA** (optimisation) | MARL signal control + SUMO HBEFA emissions | CO₂/fuel saved vs baseline |

## Architecture

```
CAMERA FEEDS (RTSP / JPEG)
        │
        ▼
┌─────────────────────────────────────────────────────┐
│  DRISHTI — Perception Pipeline                      │
│                                                     │
│  RF-DETR (Apache 2.0, ICLR 2026, 60+ AP COCO)      │
│  ↓ ByteTrack (MIT) — track IDs across frames        │
│  ↓ ANPRPipeline — fast-plate-ocr → PaddleOCR v5    │
│  ↓ MonocularSpeed — supervision ViewTransformer     │
│  ↓ ZoneAnalytics — wrong-way, no-park dwell         │
│  ↓ StoppedVehicle — kinematics rule, no model       │
│  ↓ CLIPReID + Gallery — cross-camera OD matrix      │
│  ↓ FederatedClient — Flower/flwr, weights only      │
└──────────────────────────┬──────────────────────────┘
                           │  violation events
                           ▼
┌─────────────────────────────────────────────────────┐
│  PRATIKRIYA — Enforcement                           │
│                                                     │
│  ActiveLearning — uncertainty → review queue        │
│  ChallanBuilder — plate + section + GPS + frame     │
│  Narration — Sarvam → Kannada/Hindi BTP report      │
│  Qwen3-VL — scene description + plate OCR fallback  │
└──────────────────────────┬──────────────────────────┘
                           │  challan packets
                           ▼  (to VAHAN API / Postgres)
┌─────────────────────────────────────────────────────┐
│  PRAVAHA — Signal Control + Emissions               │
│                                                     │
│  CityFlow (Apache 2.0) — fast policy training       │
│  SUMO-RL (MIT, Gymnasium) — physics validation      │
│  PPO agent — queue-length + CO₂ reward              │
│  HBEFA emission parser — CO₂ kg, fuel litres saved  │
│  TraCI live control — real junction phase updates   │
└─────────────────────────────────────────────────────┘
        │
        ▼
DASHBOARD (http://localhost:3000/dashboard)
  CO₂ saved · live violations SSE · OD matrix · camera grid
```

## Differentiators

### 1. CO₂ / Fuel-Saved Metric (PRAVAHA)
SUMO ships HBEFA emission outputs built-in — zero new dependency. The dashboard shows **X tonnes CO₂ / Y litres fuel saved** next to the wait-time number. Two viability metrics for free. A BTP/Flipkart panel loves a sustainability KPI.

### 2. ANPR → Issuable Challan (DRISHTI → PRATIKRIYA)
Turns a "flagged violation" into an **actually-issuable evidence packet**: plate + MVA section + fine range + GPS + timestamped frame. Not a demo annotation — a VAHAN-ready JSON.

### 3. Federated DRISHTI Training (EVOLET IP)
Flower/flwr (Apache 2.0). Train detectors across camera nodes **without centralising footage**. Directly reuses EVOLET's federated-learning patent IP. Video never leaves the junction — satisfies Karnataka Data Protection Act § 8(3). Pre-answers the privacy question before the panel asks it.

### 4. Monocular Speed → Overspeeding
Roboflow `supervision.ViewTransformer` (perspective homography, MIT). New violation class with no radar or hardware — ~50 lines.

### 5. Cross-Camera Re-ID → OD Flow
CLIP embeddings + cosine gallery reconstructs corridor origin→destination flow city-wide, not just per-junction counts. Covers the brief's explicit "identify movement patterns."

### 6. Active-Learning Loop
Low-confidence challans → review queue → human labels → new training samples. Model improves each cycle. System **compounds** — a differentiator in long-term pitches.

## ARIADNE Tech Stack

| Layer | Choice | License |
|-------|--------|---------|
| Object detection | RF-DETR (ICLR 2026, DINOv2 backbone) | Apache 2.0 |
| Detection fallback | YOLOv11 via Ultralytics | AGPL-3.0 |
| Tracking | ByteTrack (via supervision) | MIT |
| Vision glue | supervision 0.25+ | MIT |
| ANPR primary | fast-plate-ocr (ONNX, Indian plates) | MIT |
| ANPR fallback | PaddleOCR PP-OCRv5 | Apache 2.0 |
| Speed estimation | supervision ViewTransformer | MIT |
| Vehicle Re-ID | CLIP ViT-B/32 | MIT |
| Federated learning | Flower / flwr | Apache 2.0 |
| RL training env | CityFlow (fast) + SUMO-RL (physics) | Apache 2.0 / MIT |
| RL algorithm | PPO via stable-baselines3 | MIT |
| Traffic simulation | SUMO + HBEFA | EPL-2.0 (free) |
| VLM | Qwen3-VL-2B/32B | Apache 2.0 |
| VLM serving | vLLM | Apache 2.0 |
| Multilingual narration | Sarvam AI (shared with NYAYA-RAKSHAK) | Commercial free tier |
| Object storage | MinIO (evidence frames) | AGPL-3.0 |

## ARIADNE Quick Start

### Install Flipkart deps

```bash
cd backend
uv pip install -e ".[flipkart]"
# or: uv pip install -r ../requirements-flipkart.txt
```

### Start the Ariadne API

```bash
# From repo root (PYTHONPATH must include repo root)
cd backend
.venv/Scripts/uvicorn ariadne.app:app --host 127.0.0.1 --port 8002 --reload
# → http://127.0.0.1:8002
```

### Start with Docker (GPU)

```bash
docker compose -f docker-compose.yml -f docker-compose.flipkart.yml up vllm ariadne minio -d
# vLLM (Qwen3-VL-2B) on port 8100
# Ariadne API on port 8002
# MinIO evidence store on port 9000
```

### Start vLLM separately

```bash
python ariadne/vlm/vllm_server.py --model Qwen/Qwen3-VL-2B-Instruct --port 8100
```

### Run the panel demo

```bash
# All 4 beats (violation → CO₂ → narration → federated pitch)
.venv/Scripts/python scripts/demo_flipkart.py

# Single beat
.venv/Scripts/python scripts/demo_flipkart.py --beat 2
```

## ARIADNE API Endpoints

```
GET  /health                      → {"status":"ok","service":"ariadne"}

POST /drishti/frame               ← JPEG frame as base64; returns detections + violations
GET  /drishti/od-matrix           → {"cam_A→cam_B": 42, ...}
GET  /drishti/review-queue        → {"pending": 12, "confirmed": 87}
POST /drishti/review/{id}         ← human label for active-learning item
GET  /drishti/alerts/live         ← SSE stream of violation events

GET  /pravaha/metrics             → CO₂ saved kg/tonnes, fuel saved litres, % reduction
GET  /pravaha/signals             → live junction phase + queue lengths from SUMO
POST /pravaha/signals/override    ← manual phase override (ambulance clearance)
GET  /pravaha/emissions/live      ← SSE stream of live CO₂ mg/s
```

## ARIADNE Demo Script (4 beats, 90 seconds)

**Beat 1 — Live Violation + e-Challan**
```
Camera cam_majestic_01 detects KA01AB1234 at 78.4 km/h (limit 50)
→ ANPR plate extracted in 5 ms (fast-plate-ocr ONNX)
→ Challan: MVA 1988 § 183, ₹1000–2000, GPS 12.9767°N 77.5713°E
→ Evidence frame saved, auto-issued
```

**Beat 2 — Sustainability Metric**
```
RL signals (PPO, trained on CityFlow) vs fixed-time baseline (SUMO HBEFA):
→ 0.033 tonnes CO₂ saved (21.6%) · 783.8 litres fuel saved
→ Extrapolated: ~132 tonnes CO₂/day across 50 Bengaluru junctions
```

**Beat 3 — Multilingual BTP Report (Kannada)**
```
PRATIKRIYA + Sarvam mayura:v1 auto-writes the incident report in Kannada.
Officer reads it in their language; English version appended for records.
```

**Beat 4 — Federated Privacy Answer**
```
Q: "Does your system store camera footage?"
A: Video never leaves the junction. Only gradient weight updates
   travel to the aggregation server (Flower FedAvg). Satisfies
   Karnataka Data Protection Act § 8(3).
```

---

## Project Structure

```
nyaya-rakshak/                          ← repo root
├── backend/
│   ├── app/                            ← NYAYA-RAKSHAK FastAPI app (port 8001)
│   │   ├── agents/
│   │   │   ├── graph.py                # LangGraph state machine
│   │   │   ├── classifier.py           # PydanticAI + Groq intent classifier
│   │   │   ├── rakshak/                # Emergency mode
│   │   │   └── nyaya/                  # Legal mode
│   │   ├── language/
│   │   │   ├── sarvam.py               # Sarvam STT / TTS / translate
│   │   │   ├── detect.py               # Lingua language detection
│   │   │   └── nllb.py                 # NLLB-200 BIMSTEC fallback
│   │   ├── rag/legal_rag.py            # Pinecone retrieval + citation
│   │   ├── geo/                        # OSM Nominatim + PostGIS routing
│   │   └── api/                        # chat.py + whatsapp webhook
│   ├── pyproject.toml                  # uv deps incl. [flipkart] extra
│   └── tests/
├── ariadne/                            ← ARIADNE platform (port 8002)
│   ├── drishti/
│   │   ├── detector.py                 # RF-DETR + YOLO + ByteTrack
│   │   ├── anpr.py                     # fast-plate-ocr / PaddleOCR
│   │   ├── speed.py                    # monocular speed (ViewTransformer)
│   │   ├── reid.py                     # CLIP ReID + OD gallery
│   │   ├── federated.py                # Flower FedAvg client + server
│   │   └── analytics.py                # PolygonZone, LineZone, stopped-vehicle
│   ├── pratikriya/
│   │   ├── challan.py                  # e-Challan packet builder
│   │   ├── active_learning.py          # uncertainty sampling review queue
│   │   └── narration.py                # multilingual BTP report (Sarvam)
│   ├── pravaha/
│   │   ├── emissions.py                # SUMO HBEFA CO₂/fuel parser
│   │   ├── signal_control.py           # PPO on SUMO-RL + CityFlow
│   │   └── sumo_runner.py              # TraCI live junction control
│   ├── vlm/
│   │   ├── qwen_vlm.py                 # Qwen3-VL scene understanding
│   │   └── vllm_server.py              # vLLM launcher
│   ├── api/
│   │   ├── drishti_api.py              # /drishti/* endpoints + SSE stream
│   │   └── pravaha_api.py              # /pravaha/* endpoints
│   ├── pipeline.py                     # AriadnePipeline.process(frame) — 12 steps
│   └── app.py                          # FastAPI app on port 8002
├── frontend/
│   ├── app/
│   │   ├── page.tsx                    # NYAYA-RAKSHAK chat UI
│   │   └── dashboard/page.tsx          # ARIADNE live dashboard
│   └── components/
│       ├── chat/ChatInterface.tsx
│       └── dashboard/
│           ├── MetricsBar.tsx          # CO₂ / fuel saved tiles
│           ├── ViolationsTable.tsx     # SSE live challan feed
│           ├── ODMatrix.tsx            # cross-camera flow bars
│           └── CameraGrid.tsx          # junction status grid
├── scripts/
│   ├── init_db.sql                     # PostGIS + pgvector schema
│   ├── seed_hospitals.py               # 14 trauma centres seed
│   ├── ingest_legal.py                 # PDF → Pinecone ingestion
│   └── demo_flipkart.py                # 4-beat panel demo
├── data/
│   ├── legal/                          # Place law PDFs here
│   ├── first_aid/                      # WHO / AHA source PDFs
│   └── sumo/                           # SUMO .net.xml + .rou.xml
├── docker-compose.yml                  # Base: postgres, redis, neo4j
├── docker-compose.flipkart.yml         # Overlay: vLLM, ariadne, minio, sumo
├── requirements-flipkart.txt           # Flipkart extra deps (annotated)
└── .env                                # All API keys (never commit)
```

---

## Hackathon Submissions

| Event | System | Deadline |
|-------|--------|----------|
| IIT Madras Road Safety Hackathon 2026 | NYAYA-RAKSHAK | June 15, 2026 |
| Flipkart Grid 2026 | ARIADNE | TBD |

**Team**: Solo build — EVOLET

---

## Attributions

### NYAYA-RAKSHAK
- [Groq](https://groq.com) — Llama 3.3 70B inference
- [Sarvam AI](https://sarvam.ai) — Indian language STT / TTS / translation
- [AI4Bharat](https://ai4bharat.iitm.ac.in) — IndicTrans2 research basis
- [Meta AI](https://ai.meta.com) — NLLB-200, Llama model family
- [OpenStreetMap](https://openstreetmap.org) — Map data © ODbL contributors
- [WHO](https://www.who.int) — First-aid guidelines
- [India Code](https://indiacode.nic.in) — Motor Vehicles Act corpus
- [LangGraph](https://langchain.com) — Agent orchestration
- [PydanticAI](https://ai.pydantic.dev) — Structured LLM outputs
- [Pinecone](https://pinecone.io) — Vector search

### ARIADNE
- [Roboflow](https://roboflow.com) — RF-DETR (ICLR 2026), supervision
- [Eclipse / DLR](https://sumo.dlr.de) — SUMO traffic simulator + HBEFA
- [Flower](https://flower.ai) — Federated learning framework
- [OpenAI](https://openai.com/research/clip) — CLIP (MIT)
- [PaddlePaddle](https://www.paddlepaddle.org.cn) — PaddleOCR PP-OCRv5
- [Qwen Team / Alibaba](https://github.com/QwenLM/Qwen-VL) — Qwen3-VL
- [vLLM](https://vllm.ai) — High-throughput VLM serving
- [CityFlow](https://cityflow-project.github.io) — Fast traffic simulation
