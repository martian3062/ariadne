"""
Legal RAG via Pinecone.
Retrieves Motor Vehicles Act / state amendment chunks with citation metadata.
"""
from pinecone import Pinecone
from groq import AsyncGroq
from app.config import get_settings

settings = get_settings()

_pc: Pinecone | None = None
_index = None


def _get_index():
    global _pc, _index
    if _index is None:
        _pc = Pinecone(api_key=settings.pinecone_api_key)
        _index = _pc.Index(settings.pinecone_index_name)
    return _index


async def _embed_query(query: str) -> list[float]:
    """Embed using Groq-compatible model via HF inference or local."""
    # Using HF BAAI/bge-m3 for multilingual embeddings via API
    import httpx
    headers = {"Authorization": f"Bearer {settings.hf_token}"}
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            "https://api-inference.huggingface.co/models/BAAI/bge-m3",
            headers=headers,
            json={"inputs": query},
        )
        resp.raise_for_status()
        data = resp.json()
        if isinstance(data, list):
            return data[0] if isinstance(data[0], list) else data
    return []


async def retrieve_legal_context(
    query: str,
    jurisdiction: str = "India",
    top_k: int = 4,
) -> tuple[list[dict], list[dict]]:
    """
    Returns (retrieved_docs, citations).
    retrieved_docs: [{text, source, section, jurisdiction}]
    citations: [{act_name, section, fine_min, fine_max, source_pdf, page_number}]
    """
    try:
        index = _get_index()
        embedding = await _embed_query(f"[{jurisdiction}] {query}")
        if not embedding:
            return [], []

        results = index.query(
            vector=embedding,
            top_k=top_k,
            include_metadata=True,
            filter={"jurisdiction": {"$in": [jurisdiction, "India", "Central"]}},
        )

        docs = []
        citations = []
        for match in results.get("matches", []):
            meta = match.get("metadata", {})
            if match.get("score", 0) < 0.55:
                continue
            docs.append({
                "text": meta.get("text", ""),
                "source": meta.get("act_name", "Motor Vehicles Act"),
                "section": meta.get("section", ""),
                "jurisdiction": meta.get("jurisdiction", "India"),
            })
            citations.append({
                "act_name": meta.get("act_name", "Motor Vehicles Act 1988"),
                "section": meta.get("section", ""),
                "jurisdiction": meta.get("jurisdiction", "India"),
                "fine_min": meta.get("fine_min"),
                "fine_max": meta.get("fine_max"),
                "source_pdf": meta.get("source_pdf", ""),
                "page_number": meta.get("page_number"),
                "excerpt": meta.get("text", "")[:200],
            })
        return docs, citations

    except Exception:
        return [], []
