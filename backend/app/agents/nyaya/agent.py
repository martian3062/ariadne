"""
NYAYA agent — legal advisory mode.
Handles: traffic law lookup, fines, FIR procedure, insurance steps.
Citation enforcement: if no retrieval match, bot says it doesn't know rather than hallucinate.
"""
from typing import Any
from groq import AsyncGroq
from app.config import get_settings
from app.rag.legal_rag import retrieve_legal_context

settings = get_settings()
groq_client = AsyncGroq(api_key=settings.groq_api_key)

NYAYA_SYSTEM = """\
You are NYAYA, the legal advisory mode of NYAYA-RAKSHAK.
You help road users understand traffic law, fines, and post-incident procedures.

STRICT CITATION RULE:
- You MUST cite the specific Act, Section, and fine range for every legal claim.
- If you cannot find a citation in the retrieved context, say:
  "I don't have a verified answer for this in my knowledge base. Please check [official source]."
- Never invent fine amounts, section numbers, or procedures.

Format your answer:
1. Direct answer (2-3 sentences)
2. Legal basis: [Act Name, Section X — fine range / procedure]
3. Your rights / next steps
4. Disclaimer (one line only)

Respond in English — translation layer handles the user's language.
"""

POST_INCIDENT_STEPS = {
    "fir": [
        "Visit the nearest police station (jurisdiction = where accident happened)",
        "Give your name, vehicle number, and account of events",
        "Request a copy of the FIR — you are legally entitled to it",
        "FIR must be filed within 24h for insurance purposes",
    ],
    "insurance": [
        "Intimate your insurer within 24h of the accident (most policies require this)",
        "Don't admit fault at the scene — it affects your claim",
        "Collect: FIR copy, medical bills, vehicle repair estimate, witness details",
        "Third-party claims fall under Motor Vehicles Act Section 166",
    ],
    "challan_contest": [
        "Pay the challan first if it is a minor compounding offence (avoid court)",
        "For major offences (Section 184, 185), you have the right to appear before a Magistrate",
        "File a representation at Lok Adalat for out-of-court settlement",
        "Keep all documents: challan receipt, vehicle papers, licence",
    ],
}


async def run_nyaya(state: dict[str, Any]) -> tuple[str, list[dict]]:
    """Returns (response_text, citations)."""
    query = state["translated_message"]
    legal_entities = state.get("legal_entities", {})
    jurisdiction = legal_entities.get("jurisdiction_state", "India")

    # Retrieve legal context from Pinecone / vector store
    retrieved_docs, citations = await retrieve_legal_context(
        query=query,
        jurisdiction=jurisdiction,
        top_k=4,
    )

    # Detect if this is a procedural question (FIR, insurance, contest)
    procedure_hint = _detect_procedure(query)
    procedure_steps = POST_INCIDENT_STEPS.get(procedure_hint, [])

    context_str = "\n\n".join(
        f"[Source: {d.get('source', 'Unknown')}, §{d.get('section', '?')}]\n{d.get('text', '')}"
        for d in retrieved_docs
    )
    if not context_str:
        context_str = "No relevant legal documents found in knowledge base."

    procedure_str = ""
    if procedure_steps:
        procedure_str = f"\nRelevant procedure steps ({procedure_hint}):\n" + "\n".join(
            f"{i+1}. {s}" for i, s in enumerate(procedure_steps)
        )

    messages = [
        {"role": "system", "content": NYAYA_SYSTEM},
        {
            "role": "user",
            "content": (
                f"User question: {query}\n\n"
                f"Jurisdiction: {jurisdiction}\n\n"
                f"Retrieved legal context:\n{context_str}"
                f"{procedure_str}"
            ),
        },
    ]

    for h in state.get("history", [])[-4:]:
        if isinstance(h, dict):
            messages.insert(-1, {"role": h.get("role", "user"), "content": h.get("content", "")})

    chat = await groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        max_tokens=700,
        temperature=0.2,
    )
    response = chat.choices[0].message.content

    return response, citations


def _detect_procedure(query: str) -> str:
    q = query.lower()
    if any(w in q for w in ["fir", "police report", "complaint"]):
        return "fir"
    if any(w in q for w in ["insurance", "claim", "insurer"]):
        return "insurance"
    if any(w in q for w in ["contest", "challan", "fine", "jurmana", "lok adalat"]):
        return "challan_contest"
    return ""
