"""Consolidated event bus for ReconX workflows."""

import asyncio
from collections.abc import Callable
from typing import Any

try:
    from horizon.engines.platform.event_bus import EventBus as HorizonEventBus
except ImportError:
    HorizonEventBus = None


class EventBus:
    """ReconX workflow event bus with standalone in-process pub/sub and optional external bridging."""

    def __init__(self, horizon_bus: Any = None):
        self._subscribers: dict[str, list[Callable]] = {}
        if horizon_bus is not None:
            self._horizon_bus = horizon_bus
        elif HorizonEventBus is not None:
            try:
                self._horizon_bus = HorizonEventBus()
            except Exception:
                self._horizon_bus = None
        else:
            self._horizon_bus = None

    def subscribe(self, event_type: str, callback: Callable):
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(callback)

    async def publish(self, event_type: str, payload: Any):
        # 1. Dispatch directly to registered callbacks
        if event_type in self._subscribers:
            callbacks = self._subscribers[event_type]
            for cb in callbacks:
                if asyncio.iscoroutinefunction(cb):
                    await cb(payload)
                else:
                    cb(payload)

        # 2. Mirror into optional external event bus if configured
        if self._horizon_bus is not None:
            try:
                payload_dict = payload if isinstance(payload, dict) else {"data": str(payload)}
                agg_id = str(payload_dict.get("id") or payload_dict.get("job_id") or "global")
                await self._horizon_bus.publish(
                    event_type=event_type,
                    aggregate_id=agg_id,
                    payload=payload_dict,
                    producer="reconx.workflow",
                )
            except Exception:
                pass


event_bus = EventBus()
