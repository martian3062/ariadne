"""
DRISHTI — Object detection: RF-DETR (primary) + YOLO ensemble fallback.

RF-DETR: ICLR 2026, first real-time model to exceed 60 AP on COCO.
         Apache 2.0. Backbone: DINOv2. Native Jetson deployment.
         Installs supervision automatically.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

import numpy as np

# supervision is the glue layer — zones, speed, annotation (MIT)
import supervision as sv

MODEL_CACHE = Path("E:/cache/models")


@dataclass
class Detection:
    class_id: int
    class_name: str
    confidence: float
    bbox_xyxy: List[float]          # [x1, y1, x2, y2] in pixels
    tracker_id: Optional[int] = None
    camera_id: Optional[str] = None
    timestamp_ms: float = field(default_factory=lambda: time.time() * 1000)


class RFDETRDetector:
    """
    RF-DETR real-time detector.
    Model weights auto-download to E:/cache/models on first run.
    Falls back to YOLO if RF-DETR is not installed.
    """

    COCO_TRAFFIC_CLASSES = {
        2: "car", 3: "motorcycle", 5: "bus", 7: "truck",
        0: "person",
    }

    def __init__(self, model_size: str = "base", conf_threshold: float = 0.45):
        self.conf_threshold = conf_threshold
        self._model = None
        self._model_size = model_size
        self._backend = "none"
        self._load_model()

    def _load_model(self) -> None:
        try:
            from rfdetr import RFDETRBase, RFDETRLarge  # noqa: F401
            import os
            os.environ.setdefault("TORCH_HOME", str(MODEL_CACHE / "torch"))
            cls = RFDETRLarge if self._model_size == "large" else RFDETRBase
            self._model = cls()
            self._backend = "rfdetr"
        except ImportError:
            try:
                from ultralytics import YOLO
                weights = MODEL_CACHE / "yolo" / "yolo11m.pt"
                weights.parent.mkdir(parents=True, exist_ok=True)
                self._model = YOLO(str(weights))
                self._backend = "yolo"
            except ImportError:
                # No detector installed — return empty detections
                self._backend = "none"

    def detect(self, frame: np.ndarray, camera_id: str = "cam0") -> List[Detection]:
        if self._backend == "rfdetr":
            return self._detect_rfdetr(frame, camera_id)
        if self._backend == "yolo":
            return self._detect_yolo(frame, camera_id)
        return []

    def _detect_rfdetr(self, frame: np.ndarray, camera_id: str) -> List[Detection]:
        results = self._model.predict(frame)
        sv_dets = sv.Detections.from_rfdetr(results)
        return self._sv_to_detections(sv_dets, camera_id)

    def _detect_yolo(self, frame: np.ndarray, camera_id: str) -> List[Detection]:
        results = self._model(frame, conf=self.conf_threshold, verbose=False)
        sv_dets = sv.Detections.from_ultralytics(results[0])
        return self._sv_to_detections(sv_dets, camera_id)

    def _sv_to_detections(
        self, sv_dets: "sv.Detections", camera_id: str
    ) -> List[Detection]:
        out = []
        for i in range(len(sv_dets)):
            class_id = int(sv_dets.class_id[i]) if sv_dets.class_id is not None else -1
            if class_id not in self.COCO_TRAFFIC_CLASSES:
                continue
            conf = float(sv_dets.confidence[i]) if sv_dets.confidence is not None else 1.0
            if conf < self.conf_threshold:
                continue
            out.append(Detection(
                class_id=class_id,
                class_name=self.COCO_TRAFFIC_CLASSES[class_id],
                confidence=conf,
                bbox_xyxy=sv_dets.xyxy[i].tolist(),
                tracker_id=int(sv_dets.tracker_id[i]) if sv_dets.tracker_id is not None else None,
                camera_id=camera_id,
            ))
        return out


class ByteTrackWrapper:
    """ByteTrack (MIT) — pure tracker, no AGPL exposure unlike boxmot."""

    def __init__(self, fps: float = 25.0):
        self._tracker = sv.ByteTrack(frame_rate=int(fps))

    def update(self, detections: "sv.Detections") -> "sv.Detections":
        return self._tracker.update_with_detections(detections)
