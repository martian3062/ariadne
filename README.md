# ARIADNE — Unified Traffic Intelligence & Citizen Safety AI

**ஆர்ியாடினி · আরিয়াডনি · आरियाडनी**

> A single collective, state-of-the-art road safety and traffic intelligence platform.
> Emergency Triage · Legal Advisory · Computer Vision Perception · Multi-Agent Reinforcement Learning · Immune-Mirrored Swarm

---

## ⚡ The Three Core Pillars of ARIADNE

ARIADNE is structured into three primary sub-systems, sharing a single monorepo backend, unified PostgreSQL/PostGIS databases, Redis state queues, and Bhashini/Sarvam Indic translation layers.

```
                             ┌──────────────────────────────────┐
                             │    ARIADNE UNIFIED APIS (8000)   │
                             └────────────────┬─────────────────┘
                                              │
         ┌────────────────────────────────────┼──────────────────────────────────┐
         ▼                                    ▼                                  ▼
┌──────────────────┐                 ┌──────────────────┐               ┌──────────────────┐
│   ARIADNE CHAT   │                 │  ARIADNE VISION  │               │  ARIADNE SWARM   │
│ (Emergency/Law)  │                 │  (Traffic Flow)  │               │  (Eraya Agents)  │
├──────────────────┤                 ├──────────────────┤               ├──────────────────┤
│ • 22+ Languages  │                 │ • RF-DETR ANPR   │               │ • Sentinel       │
│ • State-routing  │                 │ • CO₂ / Fuel RL  │               │ • Responder      │
│ • Pinecone RAG   │                 │ • MonocularSpeed │               │ • Mediator       │
│ • Neo4j KG       │                 │ • Re-ID Flows    │               │ • Chronicler     │
└──────────────────┘                 └──────────────────┘               └──────────────────┘
```

1. **[ARIADNE Chat (Emergency & Legal)](file:///e:/Ariadne_roadsafety/backend/app/)**
   - A conversational AI assistant accessible via WhatsApp, SMS, and Web, handling the entire road incident lifecycle in 22+ scheduled Indian languages.
   - Detects state (Emergency vs Legal), performs PostGIS trauma routing, pulls verified legal clauses from Pinecone RAG, and enforces citation grounding to prevent hallucinated traffic fines.
2. **[ARIADNE Vision & Flow (Traffic Intelligence)](file:///e:/Ariadne_roadsafety/backend/ariadne/)**
   - Real-time video perception and junction signal optimization.
   - Integrates **DRISHTI** (perception: RF-DETR object detection, ByteTrack tracking, monocular speed estimation, and CLIP vehicle Re-ID), **PRATIKRIYA** (automated challan building and active-learning queues), and **PRAVAHA** (Gymnasium SUMO-RL signal control with HBEFA emissions tracking).
3. **[ARIADNE Swarm (Immune-Mirrored Safety Swarm)](file:///e:/Ariadne_roadsafety/backend/eraya/)**
   - A NextGenHacks social-good 4-agent swarm (**SENTINEL**, **RESPONDER**, **MEDIATOR**, **CHRONICLER**) mimicking the human immune system.
   - Leverages 12 modular adapters (India 112, DigiLocker OAuth, web3.storage IPFS, Twilio communications, and OpenCellID cell triangulation) to deliver offline-first USSD triage for feature-phone users on 2G networks.

---

# 1. ARIADNE Chat (Emergency & Legal)

**The Conversational Advisor & First Responder**

### Functional Modes
- **Emergency (RAKSHAK)**: Instantly detects crisis inputs (e.g., accidents, bleeding, trauma). Geocodes position, queries nearest PostGIS hospitals, drafts emergency alerts, sends Twilio SMS to family, and details immediate first-aid instructions.
- **Legal (NYAYA)**: Handles inquiries regarding fines, challans, and rules. Retrieves verified context from Pinecone RAG (Motor Vehicles Act) and resolves State rules via Neo4j.
- **Handoff**: Gracefully transitions from emergency instructions to legal step-by-step guidance (FIR drafting, insurance claim documentation) once the situation is stabilized.

### Architecture Flow
```
USER (WhatsApp / SMS / Web) ──▶ Language Gateway (Lingua + Sarvam) ──▶ Intent Classifier (Groq Llama 3.3)
                                                                                  │
                                                                   ┌──────────────┴──────────────┐
                                                                   ▼ (Emergency)                 ▼ (Legal)
                                                             RAKSHAK Agent                 NYAYA Agent
                                                                   │                             │
                                                             PostGIS Routing               Pinecone RAG
                                                             OSM Nominatim                 Neo4j Graph
                                                                   └──────────────┬──────────────┘
                                                                                  ▼
                                                            Translated Response ──▶ USER'S CHANNEL
```

---

# 2. ARIADNE Vision & Flow (Traffic Intelligence)

**Junction Perception, Enforcement, and Green-Flow Signal Control**

### Sub-Modules
- **DRISHTI (Perception)**:
  - RF-DETR zero-shot vehicle detection with DINOv2 backbone.
  - Indian license plate OCR (~5 ms fast-plate-ocr ONNX engine).
  - homography perspective speed calculation (monocular overspeeding detection).
  - Cross-camera CLIP Re-ID to track vehicle movement patterns corridor-wide.
  - Federated Learning (Flower/flwr) to train local camera nodes without centralizing raw junction footage ( Karnataka Data Protection Act compliant).
- **PRATIKRIYA (Enforcement)**:
  - Generates VAHAN-ready e-challan JSONs containing timestamps, GPS, speed, and fine sections.
  - Active learning review queue: flags low-confidence OCRs for human validation, compounding accuracy over time.
- **PRAVAHA (Signal Optimization)**:
  - Multi-agent PPO reinforcement learning trained on CityFlow/SUMO.
  - Calculates real-time **CO₂ grams saved** and **fuel litres conserved** compared to fixed-time baselines.

---

# 3. ARIADNE Swarm (Immune-Mirrored Safety Swarm)

**Biological Analogies for Citizens in Crisis**

The swarm manages complex emergency calls through 4 immune-system analogies:
- **🛡️ SENTINEL (Innate Immune)**: Triages incoming distress signals in `< 2s` via keyword regex and Groq. Establishes severity (1-5) and language.
- **⚔️ RESPONDER (Adaptive Immune)**: Queries OpenCellID for tower coordinates, invokes India 112 dispatch, and compiles a bilingual FIR draft.
- **🤝 MEDIATOR (Regulatory T-Cell)**: Coordinates police/hospital dispatches, prevents duplicate dispatch alerts (rate-limits), and generates UPI payment links.
- **📖 CHRONICLER (Memory B-Cell)**: Encrypts citizen PII using libsodium (XSalsa20-Poly1305), publishes the audit logs to IPFS (web3.storage), and issues a feature-phone lookup code.

---

## 🛠️ Unified Folder Structure

The repository is organized as a consolidated monorepo. All Python modules live inside the `backend` package to share environments, databases, and configurations.

```
ariadne-roadsafety/
├── backend/
│   ├── app/                              ← Core Chatbot & Webhook API
│   │   ├── agents/
│   │   │   ├── graph.py                  # LangGraph state machine
│   │   │   ├── classifier.py             # PydanticAI intent classifier
│   │   │   ├── rakshak/                  # Emergency response agent
│   │   │   └── nyaya/                    # Legal advisory agent
│   │   ├── language/                     # Sarvam AI, Bhashini, NLLB translators
│   │   ├── rag/                          # Pinecone RAG client
│   │   ├── db/                           # PostgreSQL sessions & SQLAlchemy models
│   │   └── main.py                       # Unified FastAPI app entry point (port 8000)
│   ├── ariadne/                          ← Traffic Vision & Flow (Flipkart Grid)
│   │   ├── drishti/                      # RF-DETR, ByteTrack, speed homography, ReID
│   │   ├── pratikriya/                   # Challan builders & active learning queue
│   │   ├── pravaha/                      # SUMO emissions parser & PPO controllers
│   │   └── api/                          # Drishti and Pravaha routers
│   ├── eraya/                            ← Eraya Swarm & Adapters (NextGenHacks)
│   │   ├── agents/                       # Sentinel, Responder, Mediator, Chronicler
│   │   ├── adapters/                     # Twilio, Bhashini, Maps, IPFS, DigiLocker
│   │   └── i18n/                         # 22 translation files (Hindi, Punjabi, etc.)
│   ├── pyproject.toml                    # UV-managed python dependencies
│   └── Dockerfile                        # Backend production image
├── frontend/                             ← Next.js Web Interfaces
│   ├── app/
│   │   ├── page.tsx                      # ARIADNE Chat UI (Emergency/Legal chat)
│   │   └── dashboard/page.tsx            # ARIADNE Traffic Intelligence Dashboard
│   └── components/                       # Dashboard metrics, OD flows, and camera grid
├── scripts/                              ← Database seeding & demo simulation scripts
│   ├── init_db.sql                       # PostGIS & pgvector schemas
│   ├── seed_hospitals.py                 # Trauma hospital seeding script
│   ├── ingest_legal.py                   # Legal PDF Pinecone vector ingestion
│   ├── demo_flipkart.py                  # 4-beat Traffic Vision CLI simulation
│   ├── demo_eraya.py                     # Eraya USSD/SMS pipeline trace
│   └── demo_eraya_extended.py            # Detailed swarm waterfall CLI simulation
├── docker-compose.yml                    # Unified DB services (Postgres, Redis, Neo4j)
├── docker-compose.flipkart.yml           # Flipkart vision overlay (vLLM, MinIO, SUMO)
├── docker-compose.eraya.yml              # Eraya container overlay (port 8003 standalone)
└── .env                                  # Unified keys configuration
```

---

## 🚀 Setup & Installation

### Prerequisites
- Python 3.12+ with [uv](https://docs.astral.sh/uv/) installed.
- Docker Desktop.
- Node.js 22+.

### 1. Configure the Environment
Clone the repository and copy the environment template:
```bash
cp .env.example .env
# Edit .env and supply your GROQ_API_KEY, SARVAM_API_KEY, etc.
```

### 2. Start Base Databases (Docker)
Launch Postgres (with PostGIS/pgvector), Redis, and Neo4j:
```bash
docker compose up postgres redis neo4j -d
```

### 3. Initialize Databases
```bash
cd backend
uv venv .venv --python 3.12
source .venv/bin/activate  # or .venv/Scripts/activate on Windows
uv pip install -e ".[dev,flipkart]"
uv pip install -r ../requirements-eraya.txt

# Seed PostGIS hospitals and legal document vectors
python ../scripts/seed_hospitals.py
python ../scripts/ingest_legal.py
```

### 4. Run the Unified Backend
Start the unified FastAPI server which exposes all chatbot, vision, and swarm routes on a single port:
```bash
cd backend
.venv/Scripts/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Exposes:
- `http://localhost:8000/chat/*` & `/webhook/*`
- `http://localhost:8000/drishti/*` & `/pravaha/*`
- `http://localhost:8000/v1/incident/*` & `/v1/incident/{code}`

### 5. Launch the Frontend
```bash
cd frontend
npm install
npm run dev
```
- Web Chat opens at: `http://localhost:3000`
- Traffic Intelligence Dashboard opens at: `http://localhost:3000/dashboard`

---

## 🧪 Running Simulations & Demos

You can run CLI-based simulations of the subsystems without starting the full container network or setting up API keys (mock mode is enabled by default).

### Eraya Swarm USSD Simulation
Simulate a hit-and-run crash dial from a rural feature phone in Punjab. It triages, dispatches dispatches, routes hospitals, and hashes PII to IPFS:
```bash
# Set console encoding to UTF-8 on Windows command lines if needed:
# $env:PYTHONIOENCODING="utf-8"
python scripts/demo_eraya.py
```

### Extended Swarm Scenario Simulation (with waterfall timings)
Runs a Gender-Based Violence WhatsApp simulation in Delhi:
```bash
python scripts/demo_eraya_extended.py --scenario gbv
```

### Traffic Vision Beat Simulation
Demonstrates live ANPR challans, emission analytics, and federated learning pitches:
```bash
python scripts/demo_flipkart.py
```

---

## 📈 Tech Stack Summary

| Layer | Technology | Role |
|---|---|---|
| **Web UI** | Next.js 16 + React 19 + Tailwind CSS | Chat UI & Traffic analytics dashboard |
| **API Framework** | FastAPI + Uvicorn | High-performance async API |
| **AI Agents** | LangGraph + PydanticAI | Stateful chatbot & agent swarm routing |
| **LLMs** | Groq (Llama 3.3 70B) & Gemini 1.5 Flash | Intent classification & FIR generation |
| **Language AI** | Bhashini API & Sarvam AI | 22 Scheduled Indian languages translation |
| **Computer Vision** | RF-DETR (ICLR 2026) + ByteTrack | Video perception & tracking |
| **ANPR** | fast-plate-ocr (ONNX) + PaddleOCR | High-speed Indian plate OCR |
| **RL & Sim** | SUMO (HBEFA) + SUMO-RL + CityFlow | Signal scheduling & emissions metrics |
| **Storage** | MinIO + IPFS (web3.storage) | Evidence frames & immutable audits |
| **DB Core** | PostgreSQL 16 + PostGIS + pgvector | relational spatial schema |
| **Graph DB** | Neo4j Community | motor vehicle rules knowledge graph |

---

## 🤝 Attributions & Community

ARIADNE is built using open-source, government, and free-tier infrastructure:
- **Bhashini (Govt of India)**: National translation, transcription, and TTS pipelines.
- **Sarvam AI**: Indian language LLM translation models.
- **Roboflow**: RF-DETR perception models and homography ViewTransformers.
- **Eclipse SUMO & SUMO-RL**: Microscopic traffic physics & reinforcement learning simulator.
- **Flower (flwr)**: Privacy-preserving federated training.
- **libsodium (PyNaCl)**: Cryptographic sealed-box citizen data envelopes.
- **OpenCellID**: Triangulation database for off-grid phone locator backup.

---
**Team EVOLET** — Solo submitter for NextGenHacks 2026. Built with deep respect for safety, local language parity, and offline equity.
