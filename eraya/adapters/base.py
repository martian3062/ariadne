"""
Base adapter pattern — every external integration implements this.

Mock mode: set ERAYA_MOCK_MODE=true (default). All adapters return
plausible mock data and NEVER make real HTTP calls.
Each adapter logs whether it ran in mock or live mode.
"""
from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from eraya.config import MOCK_MODE


@dataclass
class AdapterResult:
    success: bool
    data: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    mock: bool = MOCK_MODE
    latency_ms: float = 0.0


class AdapterError(Exception):
    pass


class BaseAdapter(ABC):
    """All adapters extend this. Override `_mock_*` and `_live_*` methods."""

    def __init__(self, mock: Optional[bool] = None):
        self.mock = MOCK_MODE if mock is None else mock

    def _timed(self, fn, *args, **kwargs) -> AdapterResult:
        t0 = time.perf_counter()
        try:
            result = fn(*args, **kwargs)
            result.latency_ms = (time.perf_counter() - t0) * 1000
            return result
        except Exception as exc:
            return AdapterResult(
                success=False,
                error=str(exc),
                mock=self.mock,
                latency_ms=(time.perf_counter() - t0) * 1000,
            )

    async def _timed_async(self, coro) -> AdapterResult:
        import asyncio
        t0 = time.perf_counter()
        try:
            result = await coro
            result.latency_ms = (time.perf_counter() - t0) * 1000
            return result
        except Exception as exc:
            return AdapterResult(
                success=False,
                error=str(exc),
                mock=self.mock,
                latency_ms=(time.perf_counter() - t0) * 1000,
            )
