# ARIADNE Swarm (Eraya) — 2-Minute Demo Video Script

## Shot List & Voiceover

**Total runtime: 120 seconds**
**Format: Screen recording + voiceover (no face cam needed)**
**Music: Subtle ambient/electronic — low volume, fade in/out**

---

### SHOT 1 — HOOK (0:00–0:12)

**Visual:** Dark screen. Stats appear one by one with typewriter animation:
```
1,68,491 people died on Indian roads in 2022.
73% of rural India uses feature phones.
The average wait for legal aid? 47 days.
```

**Voiceover:**
> "Every 3 minutes, someone dies on an Indian road. Most victims can't
> dial for help in their own language. Most will never see a lawyer.
> We built ERAYA to change that."

**Transition:** Stats dissolve into the ERAYA logo.

---

### SHOT 2 — ARCHITECTURE (0:12–0:28)

**Visual:** Animated Mermaid diagram — agents light up as described:
- SENTINEL (red pulse)
- RESPONDER (green pulse)
- MEDIATOR (yellow pulse)
- CHRONICLER (blue pulse)
Show the 12 integration icons around the perimeter.

**Voiceover:**
> "ERAYA is an immune-mirrored agent swarm. Four agents — SENTINEL,
> RESPONDER, MEDIATOR, CHRONICLER — modeled after the human immune
> system. Connected to 12 real-world integrations. Delivered across
> 5 channels — including USSD, which works on a ₹500 feature phone
> with zero internet."

---

### SHOT 3 — LIVE DEMO: PUNJAB SCENARIO (0:28–1:10)

**Visual:** Terminal running `python scripts/demo_eraya_extended.py`.
Camera zooms into each agent's output as voiceover narrates.

**Sub-shot 3a — Scenario setup (0:28–0:36)**
```
SCENARIO: Rural Punjab Hit-and-Run
User: Feature phone, dials *123#
Input: ਸੜਕ ਹਾਦਸਾ ਹੋਇਆ ਹੈ, ਮਾਰ ਕੇ ਭੱਜ ਗਿਆ
GPS: NONE — cell tower 404:20:4321:12345
```

**Voiceover:**
> "A motorcyclist is hit by a truck in rural Punjab. His friend dials
> star-one-two-three-hash on a basic phone. No smartphone. No GPS.
> Speaks only Punjabi."

**Sub-shot 3b — SENTINEL (0:36–0:44)**
Highlight red: triage output, categories, severity.

**Voiceover:**
> "SENTINEL triages in under 400 milliseconds. Keyword regex catches
> 'ਸੜਕ ਹਾਦਸਾ' — road accident — and 'ਮਾਰ ਕੇ ਭੱਜ' — hit and run.
> Severity 4 out of 5. No LLM needed — deterministic, zero-latency."

**Sub-shot 3c — RESPONDER (0:44–0:56)**
Highlight green: location, 112 dispatch, hospital, FIR draft.

**Voiceover:**
> "RESPONDER resolves location from the cell tower via OpenCellID.
> Dispatches 112 — ambulance ETA 8 minutes to Civil Hospital Ludhiana.
> Drafts an FIR under Section 304A and 279 IPC — in both Punjabi and
> English. Synthesizes a Bhashini voice callback in Punjabi."

**Sub-shot 3d — MEDIATOR (0:56–1:02)**
Highlight yellow: Lok Adalat, family SMS, dedup.

**Voiceover:**
> "MEDIATOR locates the nearest Lok Adalat for free legal aid. Sends
> a family alert SMS with the recovery code. An idempotency gate
> prevents duplicate dispatches."

**Sub-shot 3e — CHRONICLER (1:02–1:10)**
Highlight blue: encrypted PII, IPFS CID, recovery code.

**Voiceover:**
> "CHRONICLER encrypts all PII with libsodium sealed boxes, uploads
> an immutable incident log to IPFS, and returns a recovery code.
> Even a feature phone user can dial back and check their case status
> weeks later — using only that code."

---

### SHOT 4 — RESPONSE TO USER (1:10–1:22)

**Visual:** The Punjabi USSD response displayed large on screen:
```
ਸ਼ਾਂਤ ਰਹੋ। ਮਦਦ ਆ ਰਹੀ ਹੈ।
ਐਂਬੂਲੈਂਸ 8 ਮਿੰਟ → Civil Hospital Ludhiana
FIR ਤਿਆਰ। ਕੇਸ ਕੋਡ: ABC12345
```

**Voiceover:**
> "The victim's friend sees this on the USSD screen — in Punjabi.
> Stay calm. Ambulance in 8 minutes. FIR drafted. Case code.
> Total processing time: under 4 seconds. Zero external API calls."

---

### SHOT 5 — DESIGN PRINCIPLES (1:22–1:42)

**Visual:** Six principles appear as animated icons:
- 📵 Offline-first (USSD on 2G)
- 🌐 22 languages (Bhashini)
- 📱 No smartphone needed
- 🔒 Privacy by default
- 📍 No GPS required
- 🔗 Immutable evidence (IPFS)

**Voiceover:**
> "Every design decision is a social-good decision. Offline-first,
> because 73% of rural India has no reliable internet. Language equity,
> because emergencies don't wait for translation. Privacy by default,
> because a domestic violence victim's phone number must never leak.
> And immutable evidence, because a corrupt system can't delete an
> IPFS hash."

---

### SHOT 6 — TECH STACK (1:42–1:50)

**Visual:** Tech logos in a grid:
FastAPI · Python 3.12 · Pydantic v2 · Redis · PostgreSQL
Bhashini · Groq · IPFS · Twilio · OpenCellID

**Voiceover:**
> "Built solo in 11 days. Python, FastAPI, Pydantic v2. Runs on a
> 2-gigabyte RAM laptop. Every integration has a mock mode — the
> demo runs with zero API keys."

---

### SHOT 7 — CLOSING (1:50–2:00)

**Visual:** ERAYA logo with tagline:
```
ERAYA — एरया
The one that moves toward, navigates, adapts.

NextGenHacks 2026 · Social Good · EVOLET
```

**Voiceover:**
> "ERAYA. Because when someone dials for help from a ₹500 phone in
> rural Punjab, the system should respond in their language, in under
> 4 seconds, and never forget their case. Thank you."

**Fade to black.**

---

## Production Notes

- **Recording tool:** OBS Studio (free) — 1920×1080, 30fps
- **Terminal font:** Cascadia Code or JetBrains Mono (for Gurmukhi rendering)
- **Terminal theme:** Dark background, high contrast ANSI colours
- **Voiceover:** Record in quiet room, Audacity for noise reduction
- **Music:** [Uppbeat](https://uppbeat.io) free tier — search "ambient technology"
- **Export:** MP4 H.264, ≤50MB for submission upload
- **Subtitles:** Add English captions (accessibility requirement)
