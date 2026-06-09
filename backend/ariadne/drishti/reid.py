"""
DRISHTI — Cross-camera vehicle Re-Identification → Origin-Destination flow.

Covers the hackathon brief's "identify movement patterns" requirement.
No per-track ID collision across cameras — uses embedding similarity instead.

Backend options (Apache 2.0 / MIT):
  - CLIP (OpenAI, MIT) — zero-shot, no training needed
  - DINOv2 (Meta, Apache 2.0) — stronger features, same interface

Flow reconstructed: camera A sees track #5 → embedding → match in camera B
→ pair (cam_A, cam_B, entry_ts, exit_ts) → OD matrix cell updated.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np
from collections import defaultdict

# gallery TTL — forget embeddings older than 10 minutes
_GALLERY_TTL_S = 600
_COS_THRESHOLD = 0.78       # cosine similarity threshold for a match


@dataclass
class ODRecord:
    origin_cam: str
    dest_cam: str
    origin_ts: float
    dest_ts: float
    travel_s: float


class ReIDGallery:
    """
    Per-camera rolling gallery of (embedding, timestamp).
    Cross-camera matching identifies the same vehicle across cameras.
    """

    def __init__(self):
        self._entries: Dict[str, List[Tuple[np.ndarray, float, str]]] = defaultdict(list)
        # {camera_id: [(embedding, ts, track_key), ...]}
        self._od_log: List[ODRecord] = []

    # ------------------------------------------------------------------
    def add(
        self, camera_id: str, track_id: int, embedding: np.ndarray
    ) -> Optional[ODRecord]:
        """
        Add a new embedding to the gallery.
        Returns an ODRecord if the vehicle was matched in another camera.
        """
        self._evict_stale()
        norm = embedding / (np.linalg.norm(embedding) + 1e-9)
        now = time.time()
        track_key = f"{camera_id}_{track_id}"

        match = self._match_other_cameras(camera_id, norm, now)
        self._entries[camera_id].append((norm, now, track_key))

        if match:
            rec = ODRecord(
                origin_cam=match[0],
                dest_cam=camera_id,
                origin_ts=match[1],
                dest_ts=now,
                travel_s=now - match[1],
            )
            self._od_log.append(rec)
            return rec
        return None

    def od_matrix(self) -> Dict[Tuple[str, str], int]:
        counts: Dict[Tuple[str, str], int] = defaultdict(int)
        for rec in self._od_log:
            counts[(rec.origin_cam, rec.dest_cam)] += 1
        return dict(counts)

    # ------------------------------------------------------------------
    def _match_other_cameras(
        self, current_cam: str, query: np.ndarray, now: float
    ) -> Optional[Tuple[str, float]]:
        best_sim, best_cam, best_ts = 0.0, None, None
        for cam, gallery in self._entries.items():
            if cam == current_cam:
                continue
            for emb, ts, _ in gallery:
                sim = float(np.dot(query, emb))
                if sim > best_sim:
                    best_sim, best_cam, best_ts = sim, cam, ts
        if best_sim >= _COS_THRESHOLD:
            return best_cam, best_ts
        return None

    def _evict_stale(self) -> None:
        cutoff = time.time() - _GALLERY_TTL_S
        for cam in list(self._entries.keys()):
            self._entries[cam] = [
                e for e in self._entries[cam] if e[1] > cutoff
            ]


class CLIPReIDEncoder:
    """CLIP image encoder for zero-shot vehicle ReID (MIT license)."""

    def __init__(self, model_name: str = "ViT-B/32"):
        self._model = None
        self._preprocess = None
        self._device = "cpu"
        self._load(model_name)

    def _load(self, name: str) -> None:
        try:
            import clip
            import torch
            self._device = "cuda" if torch.cuda.is_available() else "cpu"
            self._model, self._preprocess = clip.load(name, device=self._device)
        except ImportError:
            pass

    def encode(self, crop: np.ndarray) -> Optional[np.ndarray]:
        if self._model is None:
            return None
        import torch
        from PIL import Image
        img = Image.fromarray(crop[..., ::-1])     # BGR → RGB
        tensor = self._preprocess(img).unsqueeze(0).to(self._device)
        with torch.no_grad():
            feats = self._model.encode_image(tensor)
        return feats.cpu().numpy()[0]
