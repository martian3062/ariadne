"""
DRISHTI — Monocular speed estimation via perspective homography.

Uses supervision ViewTransformer (MIT) — ~50 lines.
No radar or specialised hardware required.
Outputs speed_kmh per tracker_id; overspeeding → violation flag.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np

# supervision ViewTransformer handles the perspective → real-world mapping
import supervision as sv


@dataclass
class SpeedReading:
    tracker_id: int
    speed_kmh: float
    overspeeding: bool
    limit_kmh: float


class MonocularSpeedEstimator:
    """
    Usage:
        # Define SOURCE corners in the camera image (pixels):
        source_pts = np.array([[x1,y1],[x2,y2],[x3,y3],[x4,y4]], dtype=np.float32)
        # Define TARGET corners in real-world metres:
        target_pts = np.array([[0,0],[0,20],[10,20],[10,0]], dtype=np.float32)

        estimator = MonocularSpeedEstimator(source_pts, target_pts, fps=25, limit_kmh=50)
        readings = estimator.update(tracker_ids, bboxes_xyxy)
    """

    def __init__(
        self,
        source_pts: np.ndarray,
        target_pts: np.ndarray,
        fps: float = 25.0,
        limit_kmh: float = 50.0,
        smoothing_window: int = 5,
    ):
        self._transformer = sv.ViewTransformer(
            source=source_pts, target=target_pts
        )
        self._fps = fps
        self._limit_kmh = limit_kmh
        self._window = smoothing_window
        self._positions: Dict[int, List[np.ndarray]] = {}

    def update(
        self,
        tracker_ids: List[int],
        bboxes_xyxy: List[List[float]],
    ) -> List[SpeedReading]:
        # Use bottom-centre of bbox as the ground-contact point
        points = np.array(
            [[(b[0] + b[2]) / 2, b[3]] for b in bboxes_xyxy], dtype=np.float32
        )
        if len(points) == 0:
            return []

        real_pts = self._transformer.transform_points(points)

        readings = []
        for tid, real_pt in zip(tracker_ids, real_pts):
            if tid not in self._positions:
                self._positions[tid] = []
            self._positions[tid].append(real_pt)
            # Keep only last N positions for smoothing
            self._positions[tid] = self._positions[tid][-self._window:]

            speed = self._compute_speed(self._positions[tid])
            if speed is None:
                continue
            readings.append(SpeedReading(
                tracker_id=tid,
                speed_kmh=speed,
                overspeeding=speed > self._limit_kmh,
                limit_kmh=self._limit_kmh,
            ))
        return readings

    def _compute_speed(self, pts: List[np.ndarray]) -> Optional[float]:
        if len(pts) < 2:
            return None
        # average displacement over the window
        displacements = [
            np.linalg.norm(pts[i] - pts[i - 1]) for i in range(1, len(pts))
        ]
        avg_disp_m = float(np.mean(displacements))
        speed_ms = avg_disp_m * self._fps
        return speed_ms * 3.6   # m/s → km/h


def build_default_estimator(
    frame_width: int = 1920,
    frame_height: int = 1080,
    road_width_m: float = 7.0,
    road_length_m: float = 40.0,
    fps: float = 25.0,
    limit_kmh: float = 50.0,
) -> MonocularSpeedEstimator:
    """
    Convenience factory with a sensible default trapezoid covering one lane.
    Override source_pts with actual calibration points per camera.
    """
    w, h = frame_width, frame_height
    source_pts = np.array([
        [int(w * 0.35), int(h * 0.55)],
        [int(w * 0.65), int(h * 0.55)],
        [int(w * 0.90), int(h * 0.95)],
        [int(w * 0.10), int(h * 0.95)],
    ], dtype=np.float32)
    target_pts = np.array([
        [0, 0], [road_width_m, 0],
        [road_width_m, road_length_m], [0, road_length_m],
    ], dtype=np.float32)
    return MonocularSpeedEstimator(source_pts, target_pts, fps, limit_kmh)
