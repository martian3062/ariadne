"""
PRATIKRIYA — Active learning loop.

Low-confidence challan detections in the review queue become new labels.
Each human-confirmed correction → new training sample → model improves each cycle.
Uses uncertainty sampling: detections with confidence in [low_thr, high_thr] are
queued for review rather than auto-issued.

Strategy: modAL-style margin sampling, implemented directly (~20 lines core logic).
Compatible with RF-DETR / YOLO; integrates with the federated training loop.
"""
from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import List, Optional

import numpy as np

REVIEW_QUEUE_DIR = Path("E:/cache/active_learning/review_queue")
CONFIRMED_DIR = Path("E:/cache/active_learning/confirmed")


@dataclass
class ReviewItem:
    item_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    camera_id: str = ""
    frame_path: str = ""
    detections: List[dict] = field(default_factory=list)
    confidence_scores: List[float] = field(default_factory=list)
    uncertainty: float = 0.0
    queued_at: float = field(default_factory=time.time)
    label: Optional[str] = None
    reviewed: bool = False
    reviewed_at: Optional[float] = None

    def save(self) -> Path:
        REVIEW_QUEUE_DIR.mkdir(parents=True, exist_ok=True)
        p = REVIEW_QUEUE_DIR / f"{self.item_id}.json"
        p.write_text(json.dumps(asdict(self), indent=2))
        return p


class ActiveLearningQueue:
    """
    Uncertainty sampling: route detections with margin confidence in [low, high]
    to the human review queue instead of auto-issuing challans.

    After review, confirmed items move to CONFIRMED_DIR for retraining.
    """

    def __init__(
        self,
        low_threshold: float = 0.45,
        high_threshold: float = 0.70,
    ):
        self._low = low_threshold
        self._high = high_threshold

    def route(
        self,
        confidence: float,
        camera_id: str,
        frame: Optional[np.ndarray],
        detection_meta: dict,
    ) -> str:
        """
        Returns: "auto_issue" | "review" | "reject"
        Side-effect: saves uncertain items to REVIEW_QUEUE_DIR.
        """
        if confidence >= self._high:
            return "auto_issue"
        if confidence < self._low:
            return "reject"

        # Uncertain — queue for human review
        frame_path = ""
        if frame is not None:
            import cv2
            REVIEW_QUEUE_DIR.mkdir(parents=True, exist_ok=True)
            item_id = str(uuid.uuid4())
            frame_path = str(REVIEW_QUEUE_DIR / f"{item_id}_frame.jpg")
            cv2.imwrite(frame_path, frame, [cv2.IMWRITE_JPEG_QUALITY, 85])

        item = ReviewItem(
            camera_id=camera_id,
            frame_path=frame_path,
            detections=[detection_meta],
            confidence_scores=[confidence],
            uncertainty=1.0 - confidence,
        )
        item.save()
        return "review"

    def confirm(self, item_id: str, label: str) -> None:
        """Human confirms / corrects a review item — moves to training set."""
        src = REVIEW_QUEUE_DIR / f"{item_id}.json"
        if not src.exists():
            return
        data = json.loads(src.read_text())
        data["label"] = label
        data["reviewed"] = True
        data["reviewed_at"] = time.time()
        CONFIRMED_DIR.mkdir(parents=True, exist_ok=True)
        dst = CONFIRMED_DIR / f"{item_id}.json"
        dst.write_text(json.dumps(data, indent=2))
        src.unlink()

    def pending_count(self) -> int:
        REVIEW_QUEUE_DIR.mkdir(parents=True, exist_ok=True)
        return len(list(REVIEW_QUEUE_DIR.glob("*.json")))

    def confirmed_count(self) -> int:
        CONFIRMED_DIR.mkdir(parents=True, exist_ok=True)
        return len(list(CONFIRMED_DIR.glob("*.json")))
