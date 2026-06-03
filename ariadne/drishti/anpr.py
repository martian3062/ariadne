"""
DRISHTI — ANPR (Automatic Number Plate Recognition) for Indian plates.

Two backends (both Apache 2.0 / MIT):
  1. fast-plate-ocr  — CPU-first, designed for Indian plates, ~5 ms/crop
  2. PaddleOCR PP-OCRv5 — multilingual fallback, handles degraded plates

Output feeds directly into PRATIKRIYA challan builder.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import List, Optional

import numpy as np

# Indian plate regex — both BH-series and state-series
_IND_PLATE_RE = re.compile(
    r"\b([A-Z]{2}[\s-]?\d{2}[\s-]?[A-Z]{0,3}[\s-]?\d{1,4}|"   # state series
    r"BH[\s-]?\d{4}[\s-]?[A-Z]{2})\b",                          # BH series
    re.IGNORECASE,
)


@dataclass
class PlateResult:
    raw_text: str
    normalised: str            # e.g. "KA01AB1234"
    confidence: float
    bbox_xyxy: List[float]
    timestamp_ms: float


def _normalise(text: str) -> str:
    return re.sub(r"[\s\-_]", "", text.upper())


class ANPRPipeline:
    """
    Crop vehicle bbox from frame → detect plate sub-region → OCR → validate.
    """

    def __init__(self, backend: str = "auto"):
        self._ocr = None
        self._backend = backend
        self._load_backend()

    def _load_backend(self) -> None:
        if self._backend in ("auto", "fast-plate-ocr"):
            try:
                from fast_plate_ocr import ONNXPlateRecognizer
                self._ocr = ONNXPlateRecognizer("global-plates-mobile-vit-v2-model")
                self._backend = "fast-plate-ocr"
                return
            except ImportError:
                pass
        if self._backend in ("auto", "paddle"):
            try:
                from paddleocr import PaddleOCR
                self._ocr = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
                self._backend = "paddle"
                return
            except ImportError:
                pass
        self._backend = "none"

    def read_plate(
        self, frame: np.ndarray, vehicle_bbox: List[float]
    ) -> Optional[PlateResult]:
        """Extract plate text from a vehicle crop."""
        x1, y1, x2, y2 = (int(v) for v in vehicle_bbox)
        # add 20 % vertical margin to catch plates that hang low
        h = y2 - y1
        y2 = min(frame.shape[0], y2 + int(h * 0.20))
        crop = frame[y1:y2, x1:x2]
        if crop.size == 0:
            return None

        if self._backend == "fast-plate-ocr":
            return self._read_fastplate(crop, vehicle_bbox)
        if self._backend == "paddle":
            return self._read_paddle(crop, vehicle_bbox)
        return None

    def _read_fastplate(
        self, crop: np.ndarray, bbox: List[float]
    ) -> Optional[PlateResult]:
        texts, confidences = self._ocr.run(crop)
        if not texts:
            return None
        text = " ".join(texts)
        conf = float(np.mean(confidences)) if confidences else 0.0
        return self._build_result(text, conf, bbox)

    def _read_paddle(
        self, crop: np.ndarray, bbox: List[float]
    ) -> Optional[PlateResult]:
        result = self._ocr.ocr(crop, cls=True)
        if not result or not result[0]:
            return None
        lines = [(r[1][0], r[1][1]) for r in result[0]]
        text = " ".join(l[0] for l in lines)
        conf = float(np.mean([l[1] for l in lines]))
        return self._build_result(text, conf, bbox)

    def _build_result(
        self, raw: str, conf: float, bbox: List[float]
    ) -> Optional[PlateResult]:
        norm = _normalise(raw)
        if not _IND_PLATE_RE.search(norm):
            return None                     # drop non-plate OCR noise
        return PlateResult(
            raw_text=raw,
            normalised=norm,
            confidence=conf,
            bbox_xyxy=bbox,
            timestamp_ms=time.time() * 1000,
        )
