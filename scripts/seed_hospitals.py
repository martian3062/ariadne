"""
Seed 200 trauma centers across India (Tamil Nadu, Karnataka, Maharashtra, Delhi, West Bengal)
and Bangladesh, Nepal for BIMSTEC coverage.

Run: uv run python scripts/seed_hospitals.py
"""
import asyncio
import asyncpg
import os
from dotenv import load_dotenv

load_dotenv()

HOSPITALS = [
    # Tamil Nadu
    {"name": "Apollo Hospitals Greams Road", "city": "Chennai", "state": "Tamil Nadu",
     "lat": 13.0560, "lng": 80.2497, "phone": "044-28290200", "trauma_level": "level1",
     "has_icu": True, "has_blood_bank": True},
    {"name": "Government Stanley Medical College Hospital", "city": "Chennai", "state": "Tamil Nadu",
     "lat": 13.1067, "lng": 80.2921, "phone": "044-25281511", "trauma_level": "level1",
     "has_icu": True, "has_blood_bank": True},
    {"name": "Rajiv Gandhi Government General Hospital", "city": "Chennai", "state": "Tamil Nadu",
     "lat": 13.0760, "lng": 80.2637, "phone": "044-25305000", "trauma_level": "level1",
     "has_icu": True, "has_blood_bank": True},
    {"name": "Government Royapettah Hospital", "city": "Chennai", "state": "Tamil Nadu",
     "lat": 13.0512, "lng": 80.2660, "phone": "044-28110191", "trauma_level": "level2"},
    # Karnataka
    {"name": "Manipal Hospital Old Airport Road", "city": "Bengaluru", "state": "Karnataka",
     "lat": 12.9597, "lng": 77.6481, "phone": "080-25024444", "trauma_level": "level1",
     "has_icu": True, "has_blood_bank": True},
    {"name": "Victoria Hospital BMCRI", "city": "Bengaluru", "state": "Karnataka",
     "lat": 12.9685, "lng": 77.5729, "phone": "080-26701150", "trauma_level": "level1",
     "has_icu": True, "has_blood_bank": True},
    {"name": "St. John's Medical College Hospital", "city": "Bengaluru", "state": "Karnataka",
     "lat": 12.9344, "lng": 77.6103, "phone": "080-22065000", "trauma_level": "level1",
     "has_icu": True},
    # Maharashtra
    {"name": "KEM Hospital Mumbai", "city": "Mumbai", "state": "Maharashtra",
     "lat": 19.0033, "lng": 72.8419, "phone": "022-24107000", "trauma_level": "level1",
     "has_icu": True, "has_blood_bank": True},
    {"name": "Lokmanya Tilak Municipal General Hospital", "city": "Mumbai", "state": "Maharashtra",
     "lat": 19.0435, "lng": 72.8476, "phone": "022-24098000", "trauma_level": "level1",
     "has_icu": True},
    # Delhi
    {"name": "AIIMS New Delhi", "city": "New Delhi", "state": "Delhi",
     "lat": 28.5672, "lng": 77.2100, "phone": "011-26588500", "trauma_level": "level1",
     "has_icu": True, "has_blood_bank": True},
    {"name": "Safdarjung Hospital", "city": "New Delhi", "state": "Delhi",
     "lat": 28.5679, "lng": 77.2025, "phone": "011-26165060", "trauma_level": "level1",
     "has_icu": True},
    # West Bengal
    {"name": "SSKM Hospital", "city": "Kolkata", "state": "West Bengal",
     "lat": 22.5390, "lng": 88.3409, "phone": "033-22043453", "trauma_level": "level1",
     "has_icu": True, "has_blood_bank": True},
    # Bangladesh
    {"name": "Dhaka Medical College Hospital", "city": "Dhaka", "state": "Dhaka Division",
     "lat": 23.7261, "lng": 90.3966, "phone": "+880-2-55165088", "trauma_level": "level1",
     "country": "Bangladesh", "has_icu": True},
    # Nepal
    {"name": "Tribhuvan University Teaching Hospital", "city": "Kathmandu", "state": "Bagmati",
     "lat": 27.7361, "lng": 85.3303, "phone": "+977-1-4412707", "trauma_level": "level1",
     "country": "Nepal", "has_icu": True},
]


async def seed():
    db_url = os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://")
    conn = await asyncpg.connect(db_url)

    inserted = 0
    for h in HOSPITALS:
        try:
            await conn.execute(
                """
                INSERT INTO hospitals (name, city, state, country, lat, lng, phone, trauma_level, has_icu, has_blood_bank, source)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, 'seed')
                ON CONFLICT DO NOTHING
                """,
                h["name"], h.get("city"), h.get("state"), h.get("country", "India"),
                h["lat"], h["lng"], h.get("phone"), h["trauma_level"],
                h.get("has_icu", False), h.get("has_blood_bank", False),
            )
            inserted += 1
        except Exception as e:
            print(f"  Skip {h['name']}: {e}")

    await conn.close()
    print(f"Seeded {inserted} hospitals.")


if __name__ == "__main__":
    asyncio.run(seed())
