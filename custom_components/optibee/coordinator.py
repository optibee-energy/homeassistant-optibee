"""Data coordinator for OptiBee."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import OptiBeeApiClient, OptiBeeApiError
from .const import DOMAIN, GATEWAY_DEVICE_UID, STREAM_RETRY_S
from .models import OptiBeeDevice, OptiBeeEntity, OptiBeeState

_LOGGER = logging.getLogger(__name__)


# Stream events (edge-platform's own SSE names, forwarded as is) after which
# the state snapshot differs. Requests are debounced by the coordinator, so a
# burst of updates costs one snapshot.
_SNAPSHOT_EVENTS = {"point.update", "points.batch", "device.delta"}
_SNAPSHOT_EVENT_PREFIXES = ("alert.",)


def _changes_snapshot(event: Any) -> bool:
    return isinstance(event, str) and (
        event in _SNAPSHOT_EVENTS or event.startswith(_SNAPSHOT_EVENT_PREFIXES)
    )


class OptiBeeCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Keep OptiBee device/entity/state data current."""

    def __init__(self, hass: HomeAssistant, api: OptiBeeApiClient) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(minutes=5),
        )
        self.api = api
        self.devices_by_uid: dict[str, OptiBeeDevice] = {}
        self.entities_by_unique_id: dict[str, OptiBeeEntity] = {}
        self.states_by_unique_id: dict[str, OptiBeeState] = {}
        self._stream_task: asyncio.Task[None] | None = None

    @property
    def gateway_id(self) -> str | None:
        """The id the gateway prefixes every exported unique_id and identifier with."""
        gateway = self.devices_by_uid.get(GATEWAY_DEVICE_UID)
        return gateway.identifiers[0] if gateway and gateway.identifiers else None

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            payload = await self.api.state()
        except OptiBeeApiError as err:
            raise UpdateFailed(str(err)) from err
        self._apply_snapshot(payload)
        return payload

    async def async_start_stream(self) -> None:
        """Start the push stream listener."""
        if self._stream_task is not None:
            return
        # A plain task would hold up the start of Home Assistant: it never ends.
        self._stream_task = self.hass.async_create_background_task(
            self._stream_loop(), f"{DOMAIN} stream"
        )

    async def async_stop_stream(self) -> None:
        """Stop the push stream listener."""
        if self._stream_task is None:
            return
        self._stream_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await self._stream_task
        self._stream_task = None

    async def _stream_loop(self) -> None:
        while True:
            try:
                async for message in self.api.stream():
                    if _changes_snapshot(message.get("event")):
                        await self.async_request_refresh()
            except asyncio.CancelledError:
                raise
            except OptiBeeApiError as err:
                _LOGGER.debug("OptiBee stream disconnected: %s", err)
            await asyncio.sleep(STREAM_RETRY_S)

    def _apply_snapshot(self, payload: dict[str, Any]) -> None:
        self.devices_by_uid = {
            device.uid: device
            for device in (OptiBeeDevice.from_api(item) for item in payload.get("devices", []))
        }
        self.entities_by_unique_id = {
            entity.unique_id: entity
            for entity in (OptiBeeEntity.from_api(item) for item in payload.get("entities", []))
        }
        self.states_by_unique_id = {
            unique_id: OptiBeeState.from_api(value)
            for unique_id, value in payload.get("state", {}).items()
            if isinstance(value, dict)
        }
