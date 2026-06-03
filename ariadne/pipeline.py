"""
Ariadne — end-to-end pipeline integration.

Single function that wires all DRISHTI modules together for a live camera feed.
Used by the demo script and the Flipkart Grid live presentation.

Pipeline per frame:
  1. RFDETRDetector  → raw detections
  2. ByteTrack       → track IDs
  3. ANPRPipeline    → plate number per vehicle bbox
  4. MonocularSpeed  → speed_kmh per track
  5. ZoneAnalytics   → wrong-way / no-park dwell events
  6. LineCrossAnalytics → turning-movement counts
  7. StoppedVehicle  → stopped-in-live-lane alerts
  8. CLIPReIDEncoder + ReIDGallery → OD flow cross-camera
  9. ActiveLearning  → route each violation (auto_issue / review / reject)
  10. ChallanBuilder → e-challan packet
  11. Narration      → multilingual BTP report (Sarvam)
  12. Qwen3-VL       → scene description (async, non-blocking)
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np

from ariadne.drishti.detector import RFDETRDetector, ByteTrackWrapper
from ariadne.drishti.anpr import ANPRPipeline
from ariadne.drishti.speed import MonocularSpeedEstimator, build_default_estimator
from ariadne.drishti.analytics import ZoneAnalytics, LineCrossAnalytics, StoppedVehicleDetector
from ariadne.drishti.reid import ReIDGallery, CLIPReIDEncoder
from ariadne.pratikriya.active_learning import ActiveLearningQueue
from ariadne.pratikriya.challan import build_challan, ChallanPacket
from ariadne.pratikriya.narration import generate_btp_report
from ariadne.vlm.qwen_vlm import Qwen3VL


@dataclass
class FrameResult:
    camera_id: str
    timestamp_ms: float
    detections: int
    challans: List[ChallanPacket] = field(default_factory=list)
    zone_events: list = field(default_factory=list)
    line_events: list = field(default_factory=list)
    stopped_alerts: list = field(default_factory=list)
    od_updates: list = field(default_factory=list)
    scene_description: Optional[str] = None


class AriadnePipeline:
    """
    Stateful per-camera pipeline.
    One instance per camera; share ReIDGallery across instances.
    """

    def __init__(
        self,
        camera_id: str,
        frame_width: int = 1920,
        frame_height: int = 1080,
        fps: float = 25.0,
        speed_limit_kmh: float = 50.0,
        camera_lat: Optional[float] = None,
        camera_lon: Optional[float] = None,
        zone_cfg: Optional[Dict] = None,
        line_cfg: Optional[Dict] = None,
        reid_gallery: Optional[ReIDGallery] = None,
    ):
        self.camera_id = camera_id
        self.camera_lat = camera_lat
        self.camera_lon = camera_lon

        self._detector = RFDETRDetector()
        self._tracker = ByteTrackWrapper(fps=fps)
        self._anpr = ANPRPipeline()
        self._speed = build_default_estimator(frame_width, frame_height, fps, speed_limit_kmh)
        self._zone = ZoneAnalytics(**(zone_cfg or {"zones": {}}))
        self._line = LineCrossAnalytics(line_cfg or {})
        self._stopped = StoppedVehicleDetector(threshold_s=15.0, fps=fps)
        self._reid_gallery = reid_gallery or ReIDGallery()
        self._reid_encoder = CLIPReIDEncoder()
        self._al_queue = ActiveLearningQueue()
        self._vlm = Qwen3VL()

    async def process(self, frame: np.ndarray) -> FrameResult:
        import supervision as sv
        result = FrameResult(
            camera_id=self.camera_id,
            timestamp_ms=time.time() * 1000,
            detections=0,
        )

        # 1-2: Detect + track
        raw = self._detector.detect(frame, self.camera_id)
        if not raw:
            return result

        xyxy = np.array([d.bbox_xyxy for d in raw])
        confs = np.array([d.confidence for d in raw])
        cids = np.array([d.class_id for d in raw])
        sv_dets = sv.Detections(xyxy=xyxy, confidence=confs, class_id=cids)
        sv_dets = self._tracker.update(sv_dets)
        result.detections = len(sv_dets)
        tids = sv_dets.tracker_id.tolist() if sv_dets.tracker_id is not None else []

        # 3-4: ANPR + speed
        speed_map = {r.tracker_id: r for r in self._speed.update(tids, sv_dets.xyxy.tolist())}

        # 5-7: Zone / line / stopped analytics
        result.zone_events = self._zone.update(sv_dets, self.camera_id)
        result.line_events = self._line.update(sv_dets, self.camera_id)
        result.stopped_alerts = self._stopped.update(sv_dets, self.camera_id)

        # 8: ReID
        for i, tid in enumerate(tids):
            crop = self._crop(frame, sv_dets.xyxy[i])
            emb = self._reid_encoder.encode(crop)
            if emb is not None:
                od = self._reid_gallery.add(self.camera_id, int(tid), emb)
                if od:
                    result.od_updates.append(od)

        # 9-10: Violations → challans
        for i, tid in enumerate(tids):
            bbox = sv_dets.xyxy[i].tolist()
            conf_v = float(sv_dets.confidence[i]) if sv_dets.confidence is not None else 0.5

            v_type = None
            speed_kmh = None
            sr = speed_map.get(tid)
            if sr and sr.overspeeding:
                v_type, speed_kmh = "overspeeding", sr.speed_kmh

            for ze in result.zone_events:
                if ze.tracker_id == tid and ze.event_type == "wrong_way":
                    v_type = "wrong_way"
            for sa in result.stopped_alerts:
                if sa.tracker_id == tid:
                    v_type = "stopped_in_live_lane"

            if not v_type:
                continue

            plate = self._anpr.read_plate(frame, bbox)
            plate_num = plate.normalised if plate else "UNKNOWN"
            plate_conf = plate.confidence if plate else 0.0

            route = self._al_queue.route(conf_v, self.camera_id, frame, {
                "tracker_id": tid, "bbox": bbox, "violation": v_type
            })
            challan = build_challan(
                v_type, plate_num, plate_conf,
                frame if route == "auto_issue" else None,
                self.camera_id, self.camera_lat, self.camera_lon,
                speed_kmh=speed_kmh,
            )
            result.challans.append(challan)

        # 11-12: Async narration + scene description (fire-and-forget)
        if result.challans:
            asyncio.create_task(self._narrate(result.challans[0]))

        return result

    async def _narrate(self, challan: ChallanPacket) -> None:
        scene = await self._vlm.describe_scene(np.zeros((1, 1, 3), dtype=np.uint8))
        await generate_btp_report(challan.to_dict(), officer_lang="kn", qwen_analysis=scene)

    @staticmethod
    def _crop(frame: np.ndarray, bbox: np.ndarray) -> np.ndarray:
        x1, y1, x2, y2 = (int(v) for v in bbox)
        h, w = frame.shape[:2]
        return frame[max(0, y1):min(h, y2), max(0, x1):min(w, x2)]
