# NYAYA-RAKSHAK — न्याय-रक्षक

**The Protector Who Knows the Law**

> One chatbot · Every road user · Every road situation · 22+ Indian languages

IIT Madras Road Safety Hackathon 2026 — Topic: RoadSoS + DriveLegal hybrid

---

## What It Does

NYAYA-RAKSHAK is a unified multilingual AI chatbot that handles the full road-safety lifecycle through a single conversational interface — accessible via WhatsApp, SMS, and Web.

The system auto-detects whether a user needs emergency help or legal guidance and routes accordingly:

| Mode | Trigger | What happens |
|------|---------|--------------|
| **RAKSHAK** (Emergency) | "accident", "bleeding", "unconscious", दुर्घटना, … | Location resolved → nearest trauma center routed → 108 dispatch → first-aid steps in user's language |
| **NYAYA** (Legal) | "fine", "challan", "FIR", "helmet", jurmana, … | Motor Vehicles Act retrieved → citation-grounded answer → procedure steps (FIR / insurance / contest) |
| **Handoff** | "ambulance came, now what?" | Detects incident is stabilised → switches from emergency to legal next-steps in the same conversation |

---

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

---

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

---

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

---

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

---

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

---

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

All source documents are freely available from India Code (indiacode.nic.in) and respective national gazettes.

---

## Safety Design Decisions

1. **Emergency default** — classifier always routes to RAKSHAK on ambiguity. Safety > accuracy.
2. **Keyword guard** — 25+ emergency keywords (English + Devanagari + Tamil) bypass the LLM entirely. Zero-latency emergency detection.
3. **Citation enforcement** — NYAYA refuses to answer if retrieval confidence < 0.55. Says "I don't have a verified answer" rather than hallucinating fine amounts.
4. **First-aid is WHO-grade only** — no model-generated medical advice. Steps come from a curated WHO/AHA corpus, injected verbatim.
5. **No location without consent** — location is only processed when the user volunteers it in their message.

---

## Project Structure

```
nyaya-rakshak/
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   │   ├── graph.py          # LangGraph state machine
│   │   │   ├── classifier.py     # PydanticAI + Groq intent classifier
│   │   │   ├── rakshak/          # Emergency mode
│   │   │   └── nyaya/            # Legal mode
│   │   ├── language/
│   │   │   ├── sarvam.py         # Sarvam STT / TTS / translate
│   │   │   ├── detect.py         # Lingua language detection
│   │   │   └── nllb.py           # NLLB-200 BIMSTEC fallback
│   │   ├── rag/
│   │   │   └── legal_rag.py      # Pinecone retrieval + citation
│   │   ├── geo/
│   │   │   ├── geocoding.py      # OSM Nominatim
│   │   │   └── routing.py        # PostGIS nearest hospital
│   │   ├── tools/
│   │   │   ├── first_aid.py      # WHO/AHA corpus lookup
│   │   │   └── dispatch.py       # 108 / SMS dispatch
│   │   └── api/
│   │       ├── chat.py           # Web chatbot endpoint
│   │       └── webhooks/
│   │           └── whatsapp.py   # Meta Cloud API webhook
│   └── tests/
├── frontend/
│   └── components/chat/
│       └── ChatInterface.tsx     # Chat UI with mode badges
├── scripts/
│   ├── init_db.sql               # PostGIS + pgvector schema
│   ├── seed_hospitals.py         # 14 trauma centres seed
│   └── ingest_legal.py           # PDF → Pinecone ingestion
├── data/
│   ├── legal/                    # Place law PDFs here
│   └── first_aid/                # WHO / AHA source PDFs
└── docker-compose.yml
```

---

## Hackathon Submission

- **Event**: IIT Madras Road Safety Hackathon 2026
- **Topic filed under**: RoadSoS (primary) — DriveLegal as integrated layer
- **Submission deadline**: June 15, 2026
- **Team**: Solo build

---

## Attributions

- [Groq](https://groq.com) — Llama 3.3 70B inference
- [Sarvam AI](https://sarvam.ai) — Indian language STT / TTS / translation
- [AI4Bharat](https://ai4bharat.iitm.ac.in) — IndicTrans2 research basis
- [Meta AI](https://ai.meta.com) — NLLB-200, Llama model family
- [OpenStreetMap](https://openstreetmap.org) — Map data © ODbL contributors
- [WHO](https://www.who.int/emergencies/emergency-health) — First-aid guidelines
- [India Code](https://indiacode.nic.in) — Motor Vehicles Act corpus
- [LangChain / LangGraph](https://langchain.com) — Agent orchestration
- [PydanticAI](https://ai.pydantic.dev) — Structured LLM outputs
- [Pinecone](https://pinecone.io) — Vector search

# ariadne
