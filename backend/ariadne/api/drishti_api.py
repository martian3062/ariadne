"""
DRISHTI API — FastAPI router for camera events, violation detection, ANPR.

Endpoints:
  POST /drishti/frame          — process a single JPEG frame
  GET  /drishti/cameras        — list registered cameras + status
  GET  /drishti/od-matrix      — origin-destination flow matrix
  GET  /drishti/review-queue   — active-learning queue stats
  POST /drishti/review/{id}    — submit human label for review item
  GET  /drishti/alerts/live    — SSE stream of live violation alerts
"""
from __future__ import annotations

import asyncio
import base64
import io
import time
from typing import Any, AsyncGenerator, Dict, List, Optional

import numpy as np
from fastapi import APIRouter, Body, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ariadne.drishti.analytics import ZoneAnalytics, LineCrossAnalytics, StoppedVehicleDetector
from ariadne.drishti.anpr import ANPRPipeline
from ariadne.drishti.detector import RFDETRDetector, ByteTrackWrapper
from ariadne.drishti.reid import ReIDGallery, CLIPReIDEncoder
from ariadne.drishti.speed import MonocularSpeedEstimator, build_default_estimator
from ariadne.pratikriya.active_learning import ActiveLearningQueue
from ariadne.pratikriya.challan import build_challan
from ariadne.pratikriya.narration import generate_btp_report

router = APIRouter(prefix="/drishti", tags=["drishti"])

# Singleton instances (one per process)
_detector = RFDETRDetector()
_tracker = ByteTrackWrapper(fps=25.0)
_anpr = ANPRPipeline()
_reid_gallery = ReIDGallery()
_reid_encoder = CLIPReIDEncoder()
_al_queue = ActiveLearningQueue(low_threshold=0.45, high_threshold=0.70)
_speed_estimators: Dict[str, MonocularSpeedEstimator] = {}
_alert_subscribers: List[asyncio.Queue] = []


class FrameRequest(BaseModel):
    camera_id: str
    frame_b64: str                  # JPEG encoded as base64
    fps: float = 25.0
    speed_limit_kmh: float = 50.0
    camera_lat: Optional[float] = None
    camera_lon: Optional[float] = None


class ViolationEvent(BaseModel):
    challan_id: str
    camera_id: str
    violation_type: str
    plate_number: str
    confidence: float
    section: str
    fine_min: int
    fine_max: int
    timestamp_ist: str
    routed: str                     # "auto_issue" | "review" | "reject"
    speed_kmh: Optional[float] = None


@router.post("/frame", response_model=Dict[str, Any])
async def process_frame(req: FrameRequest):
    """Process one camera frame — detect, track, ANPR, speed, violations."""
    # Decode frame
    frame_bytes = base64.b64decode(req.frame_b64)
    import cv2
    nparr = np.frombuffer(frame_bytes, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if frame is None:
        raise HTTPException(400, "Invalid frame data")

    h, w = frame.shape[:2]

    # Detect + track
    raw_dets = _detector.detect(frame, req.camera_id)
    if not raw_dets:
        return {"camera_id": req.camera_id, "detections": 0, "violations": []}

    import supervision as sv_lib
    xyxy = np.array([d.bbox_xyxy for d in raw_dets])
    conf = np.array([d.confidence for d in raw_dets])
    cids = np.array([d.class_id for d in raw_dets])
    sv_dets = sv_lib.Detections(xyxy=xyxy, confidence=conf, class_id=cids)
    sv_dets = _tracker.update(sv_dets)

    # Speed estimation
    if req.camera_id not in _speed_estimators:
        _speed_estimators[req.camera_id] = build_default_estimator(
            w, h, fps=req.fps, limit_kmh=req.speed_limit_kmh
        )
    speed_est = _speed_estimators[req.camera_id]
    tids = sv_dets.tracker_id.tolist() if sv_dets.tracker_id is not None else []
    speed_readings = speed_est.update(tids, sv_dets.xyxy.tolist())
    speed_map = {r.tracker_id: r for r in speed_readings}

    violations = []
    for i, tid in enumerate(tids):
        bbox = sv_dets.xyxy[i].tolist()
        conf_val = float(sv_dets.confidence[i]) if sv_dets.confidence is not None else 0.5

        # ANPR
        plate = _anpr.read_plate(frame, bbox)
        plate_num = plate.normalised if plate else "UNKNOWN"
        plate_conf = plate.confidence if plate else 0.0

        # Violation detection
        v_type = None
        speed_kmh = None
        sr = speed_map.get(tid)
        if sr and sr.overspeeding:
            v_type = "overspeeding"
            speed_kmh = sr.speed_kmh

        if v_type is None:
            continue

        # Active-learning routing
        route = _al_queue.route(conf_val, req.camera_id, frame, {
            "tracker_id": tid, "bbox": bbox, "violation": v_type
        })

        challan = build_challan(
            violation_type=v_type,
            plate_number=plate_num,
            plate_confidence=plate_conf,
            frame=frame if route == "auto_issue" else None,
            camera_id=req.camera_id,
            camera_lat=req.camera_lat,
            camera_lon=req.camera_lon,
            speed_kmh=speed_kmh,
            speed_limit_kmh=req.speed_limit_kmh,
        )

        event = ViolationEvent(
            challan_id=challan.challan_id,
            camera_id=req.camera_id,
            violation_type=v_type,
            plate_number=plate_num,
            confidence=conf_val,
            section=challan.section,
            fine_min=challan.fine_min,
            fine_max=challan.fine_max,
            timestamp_ist=challan.timestamp_ist,
            routed=route,
            speed_kmh=speed_kmh,
        )
        violations.append(event.model_dump())

        # Broadcast to SSE subscribers
        for q in _alert_subscribers:
            await q.put(event.model_dump())

    return {
        "camera_id": req.camera_id,
        "detections": len(tids),
        "violations": violations,
    }


@router.get("/od-matrix")
async def od_matrix():
    matrix = _reid_gallery.od_matrix()
    return {f"{k[0]}→{k[1]}": v for k, v in matrix.items()}


@router.get("/review-queue")
async def review_queue_stats():
    return {
        "pending": _al_queue.pending_count(),
        "confirmed": _al_queue.confirmed_count(),
    }


class ReviewSubmit(BaseModel):
    label: str


@router.post("/review/{item_id}")
async def submit_review(item_id: str, body: ReviewSubmit):
    _al_queue.confirm(item_id, body.label)
    return {"status": "confirmed", "item_id": item_id}


@router.get("/alerts/live")
async def alerts_live(request: Request):
    """Server-Sent Events stream of live violation alerts."""
    queue: asyncio.Queue = asyncio.Queue()
    _alert_subscribers.append(queue)

    async def event_gen() -> AsyncGenerator[str, None]:
        try:
            while True:
                if await request.is_disconnected():
                    break
                try:
                    data = await asyncio.wait_for(queue.get(), timeout=15.0)
                    import json
                    yield f"data: {json.dumps(data)}\n\n"
                except asyncio.TimeoutError:
                    yield ": heartbeat\n\n"
        finally:
            _alert_subscribers.remove(queue)

    return StreamingResponse(event_gen(), media_type="text/event-stream")
