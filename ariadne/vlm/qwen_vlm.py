"""
VLM — Qwen3-VL scene understanding for traffic incident narration.

Models (choose at runtime):
  qwen3-vl-2b  → runs on L4 GPU (16 GB), fast edge inference
  qwen3-vl-32b → cloud / high-accuracy, served via vLLM

Capabilities used here:
  - Describe the traffic scene from a camera frame
  - Identify violation type from raw image (no detector needed for review queue)
  - 2D grounding: return bounding box of suspected violation
  - OCR for plate text (32 languages incl. Indic) as ANPR fallback
  - 3D spatial reasoning for stopped-vehicle lane-position assessment
"""
from __future__ import annotations

import base64
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
import numpy as np

# vLLM endpoint (local or remote)
_VLLM_URL = os.getenv("VLLM_URL", "http://127.0.0.1:8100/v1")
_QWEN_MODEL = os.getenv("QWEN_MODEL", "Qwen/Qwen3-VL-2B-Instruct")


def _frame_to_b64(frame: np.ndarray) -> str:
    import cv2
    _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return base64.b64encode(buf.tobytes()).decode()


class Qwen3VL:
    """
    Qwen3-VL client — works against:
      1. vLLM OpenAI-compatible endpoint (preferred, batched)
      2. HuggingFace transformers local (fallback, single GPU)
    """

    def __init__(self, backend: str = "auto"):
        self._backend = backend if backend != "auto" else self._detect_backend()

    def _detect_backend(self) -> str:
        # Prefer vLLM if server is reachable
        try:
            import httpx as _hx
            r = _hx.get(f"{_VLLM_URL}/models", timeout=1.0)
            if r.status_code == 200:
                return "vllm"
        except Exception:
            pass
        try:
            from transformers import Qwen2VLForConditionalGeneration  # noqa: F401
            return "transformers"
        except ImportError:
            pass
        return "none"

    # ------------------------------------------------------------------
    async def describe_scene(self, frame: np.ndarray) -> str:
        """
        Returns a natural-language description of the traffic scene.
        Used as input to PRATIKRIYA narration and BTP incident report.
        """
        prompt = (
            "You are a traffic safety analyst. "
            "Describe what you see in this intersection camera frame in 2-3 sentences. "
            "Note any violations, unusual vehicle positions, or safety hazards."
        )
        return await self._infer(frame, prompt)

    async def classify_violation(self, frame: np.ndarray) -> Dict[str, Any]:
        """
        Returns: {"violation": str, "confidence": float, "bbox": [x1,y1,x2,y2] | null}
        Used in the active-learning review queue to suggest a label.
        """
        prompt = (
            "Identify the traffic violation in this image. "
            "Reply in JSON with keys: violation (one of: overspeeding, red_light, "
            "wrong_way, no_helmet, no_seatbelt, stopped_in_live_lane, no_parking_dwell, none), "
            "confidence (0.0-1.0), bbox ([x1,y1,x2,y2] in pixels or null)."
        )
        raw = await self._infer(frame, prompt)
        try:
            import json
            start = raw.find("{")
            end = raw.rfind("}") + 1
            return json.loads(raw[start:end])
        except Exception:
            return {"violation": "none", "confidence": 0.0, "bbox": None}

    async def read_plate_ocr(self, frame: np.ndarray) -> str:
        """
        ANPR fallback: ask Qwen3-VL to read the number plate directly.
        Works across 32 languages incl. Indic scripts.
        """
        prompt = (
            "Read the vehicle number plate in this image. "
            "Return ONLY the plate text, nothing else. "
            "If no plate is visible, return NONE."
        )
        return (await self._infer(frame, prompt)).strip()

    # ------------------------------------------------------------------
    async def _infer(self, frame: np.ndarray, prompt: str) -> str:
        if self._backend == "vllm":
            return await self._infer_vllm(frame, prompt)
        if self._backend == "transformers":
            return self._infer_transformers(frame, prompt)
        return ""

    async def _infer_vllm(self, frame: np.ndarray, prompt: str) -> str:
        b64 = _frame_to_b64(frame)
        payload = {
            "model": _QWEN_MODEL,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                        {"type": "text", "text": prompt},
                    ],
                }
            ],
            "max_tokens": 256,
            "temperature": 0.1,
        }
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(f"{_VLLM_URL}/chat/completions", json=payload)
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]

    def _infer_transformers(self, frame: np.ndarray, prompt: str) -> str:
        from transformers import AutoProcessor, Qwen2VLForConditionalGeneration
        import torch
        from qwen_vl_utils import process_vision_info  # shipped with Qwen3-VL

        import cv2
        from PIL import Image as PILImage
        pil_img = PILImage.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

        model_path = str(Path("E:/cache/models") / _QWEN_MODEL.split("/")[-1])
        proc = AutoProcessor.from_pretrained(_QWEN_MODEL, cache_dir=model_path)
        model = Qwen2VLForConditionalGeneration.from_pretrained(
            _QWEN_MODEL,
            torch_dtype=torch.float16,
            device_map="auto",
            cache_dir=model_path,
        )
        messages = [{"role": "user", "content": [
            {"type": "image", "image": pil_img},
            {"type": "text", "text": prompt},
        ]}]
        text = proc.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        image_inputs, _ = process_vision_info(messages)
        inputs = proc(text=[text], images=image_inputs, return_tensors="pt").to(model.device)
        out = model.generate(**inputs, max_new_tokens=256)
        trimmed = out[:, inputs.input_ids.shape[1]:]
        return proc.batch_decode(trimmed, skip_special_tokens=True)[0]
