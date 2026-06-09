"""
DRISHTI — Zone and line analytics via supervision (MIT).

Covers:
  - PolygonZone: wrong-way detection, no-parking dwell, turning-movement counts
  - LineZone: crossing counts per direction
  - Stopped-vehicle anomaly (kinematics rule, no model needed)

All geometry defined in pixel coords; JSON-configurable per camera.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np
import supervision as sv


# ---------------------------------------------------------------------------
# Zone analytics
# ---------------------------------------------------------------------------

@dataclass
class ZoneEvent:
    zone_name: str
    event_type: str          # "enter" | "dwell" | "exit" | "wrong_way"
    tracker_id: int
    camera_id: str
    timestamp_ms: float
    dwell_s: Optional[float] = None


class ZoneAnalytics:
    """
    Polygon-based zone monitoring.
    wrong_way_zones: list of zone names where presence = wrong-way violation.
    no_park_zones: list of zone names where dwell > dwell_limit_s = violation.
    """

    def __init__(
        self,
        zones: Dict[str, List[List[int]]],
        wrong_way_zones: Optional[List[str]] = None,
        no_park_zones: Optional[List[str]] = None,
        dwell_limit_s: float = 30.0,
    ):
        self._zones: Dict[str, sv.PolygonZone] = {
            name: sv.PolygonZone(polygon=np.array(pts, dtype=np.int32))
            for name, pts in zones.items()
        }
        self._wrong_way = set(wrong_way_zones or [])
        self._no_park = set(no_park_zones or [])
        self._dwell_limit = dwell_limit_s
        self._entry_times: Dict[Tuple[str, int], float] = {}

    def update(
        self,
        detections: "sv.Detections",
        camera_id: str,
    ) -> List[ZoneEvent]:
        events: List[ZoneEvent] = []
        now = time.time()

        for zone_name, zone in self._zones.items():
            mask = zone.trigger(detections)
            in_zone_ids = (
                detections.tracker_id[mask].tolist()
                if detections.tracker_id is not None
                else []
            )

            for tid in in_zone_ids:
                key = (zone_name, tid)
                if key not in self._entry_times:
                    self._entry_times[key] = now
                    events.append(ZoneEvent(
                        zone_name=zone_name,
                        event_type="wrong_way" if zone_name in self._wrong_way else "enter",
                        tracker_id=tid,
                        camera_id=camera_id,
                        timestamp_ms=now * 1000,
                    ))
                else:
                    dwell = now - self._entry_times[key]
                    if zone_name in self._no_park and dwell > self._dwell_limit:
                        events.append(ZoneEvent(
                            zone_name=zone_name,
                            event_type="dwell",
                            tracker_id=tid,
                            camera_id=camera_id,
                            timestamp_ms=now * 1000,
                            dwell_s=dwell,
                        ))

            # clean up tracks no longer in zone
            gone = {k for k in self._entry_times if k[0] == zone_name and k[1] not in in_zone_ids}
            for k in gone:
                events.append(ZoneEvent(
                    zone_name=zone_name,
                    event_type="exit",
                    tracker_id=k[1],
                    camera_id=camera_id,
                    timestamp_ms=now * 1000,
                    dwell_s=now - self._entry_times.pop(k),
                ))

        return events


# ---------------------------------------------------------------------------
# Line crossing counter
# ---------------------------------------------------------------------------

@dataclass
class LineCrossEvent:
    line_name: str
    direction: str       # "in" | "out"
    tracker_id: int
    camera_id: str
    timestamp_ms: float


class LineCrossAnalytics:
    """LineZone turning-movement counts per direction."""

    def __init__(self, lines: Dict[str, Tuple[List[int], List[int]]]):
        # lines: {"stop_line": ([x1,y1], [x2,y2]), ...}
        self._lines: Dict[str, sv.LineZone] = {
            name: sv.LineZone(
                start=sv.Point(*pts[0]),
                end=sv.Point(*pts[1]),
            )
            for name, pts in lines.items()
        }

    def update(
        self, detections: "sv.Detections", camera_id: str
    ) -> List[LineCrossEvent]:
        events: List[LineCrossEvent] = []
        now_ms = time.time() * 1000
        for line_name, lz in self._lines.items():
            crossed_in, crossed_out = lz.trigger(detections)
            ids = detections.tracker_id if detections.tracker_id is not None else []
            for tid, did_in, did_out in zip(ids, crossed_in, crossed_out):
                if did_in:
                    events.append(LineCrossEvent(line_name, "in", int(tid), camera_id, now_ms))
                if did_out:
                    events.append(LineCrossEvent(line_name, "out", int(tid), camera_id, now_ms))
        return events


# ---------------------------------------------------------------------------
# Stopped-vehicle anomaly — pure kinematics, no model
# ---------------------------------------------------------------------------

@dataclass
class StoppedVehicleAlert:
    tracker_id: int
    camera_id: str
    stopped_for_s: float
    last_bbox: List[float]
    timestamp_ms: float


class StoppedVehicleDetector:
    """
    Flags vehicles stationary for > threshold_s in a live lane.
    Uses track centroid displacement; velocity ≈ 0 for N frames → alert.
    """

    def __init__(
        self,
        threshold_s: float = 15.0,
        velocity_threshold_px: float = 3.0,
        fps: float = 25.0,
    ):
        self._threshold_s = threshold_s
        self._vel_thr = velocity_threshold_px
        self._fps = fps
        self._centroids: Dict[int, List[Tuple[float, float, float]]] = {}
        # tid → [(cx, cy, timestamp), ...]

    def update(
        self, detections: "sv.Detections", camera_id: str
    ) -> List[StoppedVehicleAlert]:
        if detections.tracker_id is None:
            return []
        now = time.time()
        alerts = []

        for i, tid in enumerate(detections.tracker_id):
            tid = int(tid)
            bbox = detections.xyxy[i]
            cx = float((bbox[0] + bbox[2]) / 2)
            cy = float((bbox[1] + bbox[3]) / 2)

            if tid not in self._centroids:
                self._centroids[tid] = []
            self._centroids[tid].append((cx, cy, now))
            # evict history older than 3× threshold
            cutoff = now - self._threshold_s * 3
            self._centroids[tid] = [(x, y, t) for x, y, t in self._centroids[tid] if t > cutoff]

            hist = self._centroids[tid]
            if len(hist) < int(self._fps):  # need at least 1 s of history
                continue

            # compute total displacement over history window
            dists = [
                np.hypot(hist[j][0] - hist[j-1][0], hist[j][1] - hist[j-1][1])
                for j in range(1, len(hist))
            ]
            if np.mean(dists) < self._vel_thr:
                stopped_for = now - hist[0][2]
                if stopped_for >= self._threshold_s:
                    alerts.append(StoppedVehicleAlert(
                        tracker_id=tid,
                        camera_id=camera_id,
                        stopped_for_s=stopped_for,
                        last_bbox=bbox.tolist(),
                        timestamp_ms=now * 1000,
                    ))

        return alerts
