"""
Ingest legal PDFs → chunk → embed (BAAI/bge-m3) → upsert to Pinecone.

Place PDFs under:
  data/legal/india/mvact_1988.pdf
  data/legal/india/karnataka_mv_rules_2019.pdf
  data/legal/india/tn_mv_rules_2020.pdf
  ...

Run: uv run python scripts/ingest_legal.py --state Karnataka
"""
import argparse
import asyncio
import hashlib
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec
from pypdf import PdfReader

load_dotenv()

PINECONE_API_KEY = os.environ["PINECONE_API_KEY"]
PINECONE_INDEX = os.environ.get("PINECONE_INDEX_NAME", "nyaya-rakshak")
HF_TOKEN = os.environ["HF_TOKEN"]

HF_EMBED_URL = "https://api-inference.huggingface.co/models/BAAI/bge-m3"
CHUNK_SIZE = 400   # tokens approx
CHUNK_OVERLAP = 80


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i : i + size])
        chunks.append(chunk)
        i += size - overlap
    return chunks


async def embed_texts(texts: list[str]) -> list[list[float]]:
    headers = {"Authorization": f"Bearer {HF_TOKEN}"}
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(HF_EMBED_URL, headers=headers, json={"inputs": texts})
        resp.raise_for_status()
        return resp.json()


async def ingest_pdf(
    pdf_path: Path,
    act_name: str,
    jurisdiction: str,
    index,
    namespace: str = "legal",
):
    reader = PdfReader(str(pdf_path))
    all_chunks = []
    vectors = []

    for page_num, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        for chunk in chunk_text(text):
            if len(chunk.strip()) < 50:
                continue
            all_chunks.append((chunk, page_num))

    print(f"  {pdf_path.name}: {len(all_chunks)} chunks")

    # Embed in batches of 16
    batch_size = 16
    for i in range(0, len(all_chunks), batch_size):
        batch = all_chunks[i : i + batch_size]
        texts = [c[0] for c in batch]
        embeddings = await embed_texts(texts)

        for (chunk_text_str, page_num), embedding in zip(batch, embeddings):
            chunk_id = hashlib.md5(f"{pdf_path.name}:{page_num}:{chunk_text_str[:50]}".encode()).hexdigest()
            vectors.append({
                "id": chunk_id,
                "values": embedding,
                "metadata": {
                    "text": chunk_text_str[:1000],
                    "act_name": act_name,
                    "jurisdiction": jurisdiction,
                    "source_pdf": pdf_path.name,
                    "page_number": page_num,
                    "section": "",  # TODO: extract section numbers with regex
                },
            })

    # Upsert to Pinecone in batches of 100
    for i in range(0, len(vectors), 100):
        index.upsert(vectors=vectors[i : i + 100], namespace=namespace)
        print(f"  Upserted {min(i + 100, len(vectors))}/{len(vectors)}")

    print(f"  Done: {pdf_path.name}")


async def main(state_filter: str | None):
    pc = Pinecone(api_key=PINECONE_API_KEY)

    # Create index if needed
    if PINECONE_INDEX not in [i.name for i in pc.list_indexes()]:
        pc.create_index(
            name=PINECONE_INDEX,
            dimension=1024,  # bge-m3 output dim
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1"),
        )
        print(f"Created Pinecone index: {PINECONE_INDEX}")

    index = pc.Index(PINECONE_INDEX)

    legal_dir = Path("data/legal")
    pdf_configs = [
        # (relative_path, act_name, jurisdiction)
        ("india/mvact_1988.pdf", "Motor Vehicles Act 1988", "India"),
        ("india/karnataka_mv_rules_2019.pdf", "Karnataka Motor Vehicle Rules 2019", "Karnataka"),
        ("india/tn_mv_rules_2020.pdf", "Tamil Nadu Motor Vehicle Rules 2020", "Tamil Nadu"),
        ("india/mh_mv_rules.pdf", "Maharashtra Motor Vehicle Rules", "Maharashtra"),
        ("india/delhi_mv_rules.pdf", "Delhi Motor Vehicle Rules", "Delhi"),
        ("bangladesh/road_transport_act_2018.pdf", "Road Transport Act 2018", "Bangladesh"),
        ("nepal/motor_vehicles_act.pdf", "Nepal Motor Vehicles and Transport Management Act", "Nepal"),
    ]

    for rel_path, act_name, jurisdiction in pdf_configs:
        if state_filter and state_filter.lower() not in jurisdiction.lower():
            continue
        pdf_path = legal_dir / rel_path
        if not pdf_path.exists():
            print(f"SKIP (not found): {pdf_path}")
            continue
        print(f"Ingesting: {act_name} ({jurisdiction})")
        await ingest_pdf(pdf_path, act_name, jurisdiction, index)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--state", default=None, help="Filter by jurisdiction (e.g. Karnataka)")
    args = parser.parse_args()
    asyncio.run(main(args.state))
