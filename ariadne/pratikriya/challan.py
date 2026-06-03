"""
PRATIKRIYA — e-Challan evidence packet builder.

Converts a DRISHTI violation event into a fully-formed e-challan:
  - Plate number (from ANPR)
  - Violation type + section (MVA 1988)
  - Fine amount (from NYAYA-RAKSHAK legal RAG)
  - Frame snapshot path
  - GPS coordinates of camera
  - Timestamp (IST)
  - Unique challan ID (UUID)

Output is a dict ready to POST to VAHAN API or save to Postgres.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, List, Optional

import cv2
import numpy as np

_IST = timezone(timedelta(hours=5, minutes=30))

EVIDENCE_DIR = Path("E:/cache/evidence")

# MVA 1988 violation catalogue — section, fine range
VIOLATION_CATALOGUE: Dict[str, Dict] = {
    "overspeeding": {
        "section": "MVA 1988 § 183",
        "fine_min": 1000,
        "fine_max": 2000,
        "repeat_multiplier": 2,
    },
    "red_light": {
        "section": "MVA 1988 § 177",
        "fine_min": 1000,
        "fine_max": 5000,
        "repeat_multiplier": 2,
    },
    "wrong_way": {
        "section": "MVA 1988 § 184",
        "fine_min": 1000,
        "fine_max": 5000,
        "repeat_multiplier": 2,
    },
    "no_helmet": {
        "section": "MVA 1988 § 129",
        "fine_min": 1000,
        "fine_max": 1000,
        "repeat_multiplier": 1,
    },
    "no_seatbelt": {
        "section": "MVA 1988 § 194B",
        "fine_min": 1000,
        "fine_max": 1000,
        "repeat_multiplier": 1,
    },
    "stopped_in_live_lane": {
        "section": "MVA 1988 § 122",
        "fine_min": 500,
        "fine_max": 1000,
        "repeat_multiplier": 1,
    },
    "no_parking_dwell": {
        "section": "MVA 1988 § 122",
        "fine_min": 500,
        "fine_max": 2000,
        "repeat_multiplier": 1,
    },
}


@dataclass
class ChallanPacket:
    challan_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    plate_number: str = ""
    plate_confidence: float = 0.0
    violation_type: str = ""
    section: str = ""
    fine_min: int = 0
    fine_max: int = 0
    camera_id: str = ""
    camera_lat: Optional[float] = None
    camera_lon: Optional[float] = None
    timestamp_ist: str = ""
    evidence_frame_path: str = ""
    speed_kmh: Optional[float] = None
    speed_limit_kmh: Optional[float] = None
    metadata: Dict = field(default_factory=dict)

    def to_dict(self) -> Dict:
        return {k: v for k, v in self.__dict__.items() if v is not None}


def build_challan(
    violation_type: str,
    plate_number: str,
    plate_confidence: float,
    frame: Optional[np.ndarray],
    camera_id: str,
    camera_lat: Optional[float] = None,
    camera_lon: Optional[float] = None,
    speed_kmh: Optional[float] = None,
    speed_limit_kmh: Optional[float] = None,
    extra_meta: Optional[Dict] = None,
) -> ChallanPacket:
    """Build a complete e-challan packet from a violation event."""
    cat = VIOLATION_CATALOGUE.get(violation_type, {})
    challan = ChallanPacket(
        plate_number=plate_number,
        plate_confidence=plate_confidence,
        violation_type=violation_type,
        section=cat.get("section", "MVA 1988"),
        fine_min=cat.get("fine_min", 0),
        fine_max=cat.get("fine_max", 0),
        camera_id=camera_id,
        camera_lat=camera_lat,
        camera_lon=camera_lon,
        timestamp_ist=datetime.now(_IST).isoformat(),
        speed_kmh=speed_kmh,
        speed_limit_kmh=speed_limit_kmh,
        metadata=extra_meta or {},
    )

    # Save evidence frame
    if frame is not None:
        EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
        path = EVIDENCE_DIR / f"{challan.challan_id}.jpg"
        cv2.imwrite(str(path), frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
        challan.evidence_frame_path = str(path)

    return challan
