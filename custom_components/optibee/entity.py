"""Shared OptiBee entity helpers."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity, EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import OptiBeeApiError
from .const import DOMAIN
from .coordinator import OptiBeeCoordinator
from .models import OptiBeeDevice, OptiBeeEntity


@callback
def async_add_platform_entities(
    entry: ConfigEntry,
    coordinator: OptiBeeCoordinator,
    async_add_entities: AddEntitiesCallback,
    platform: str,
    factory: Callable[[OptiBeeCoordinator, OptiBeeEntity], Entity],
) -> None:
    """Add the platform's entities now and any that appear in later updates.

    OptiBee exports an entity only once its underlying point has been polled, so
    the entity set is not complete when a platform is first set up (a device the
    gateway has not read yet contributes no entities). Subscribing to coordinator
    updates lets late-arriving entities register on their own, matching the design
    goal that devices under OptiBee appear automatically without a manual reload.
    """
    known: set[str] = set()

    @callback
    def _add_new() -> None:
        fresh: list[Entity] = []
        for unique_id, entity in coordinator.entities_by_unique_id.items():
            if entity.platform == platform and unique_id not in known:
                known.add(unique_id)
                fresh.append(factory(coordinator, entity))
        if fresh:
            async_add_entities(fresh)

    _add_new()
    entry.async_on_unload(coordinator.async_add_listener(_add_new))


class OptiBeeEntityBase(CoordinatorEntity[OptiBeeCoordinator]):
    """Base class for OptiBee entities."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: OptiBeeCoordinator, description: OptiBeeEntity) -> None:
        super().__init__(coordinator)
        self.coordinator = coordinator
        self._point = description
        self._attr_unique_id = description.unique_id
        self._attr_name = description.name
        if not description.enabled_default:
            self._attr_entity_registry_enabled_default = False
        self._attr_entity_category = _entity_category(description.entity_category)

    @property
    def available(self) -> bool:
        state = self.coordinator.states_by_unique_id.get(self._point.unique_id)
        return state is not None and state.quality not in {"bad", "unavailable"}

    @property
    def device_info(self) -> DeviceInfo:
        device = self.coordinator.devices_by_uid.get(self._point.device_uid)
        if device is None:
            return DeviceInfo(identifiers={(DOMAIN, self._point.device_uid)})
        info: DeviceInfo = {
            "identifiers": {(DOMAIN, ident) for ident in device.identifiers}
            or {(DOMAIN, device.uid)},
            "name": device.name,
            "manufacturer": device.manufacturer or "Beeker",
        }
        if device.model:
            info["model"] = device.model
        return info

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Attributes that stay the same while the value does.

        Home Assistant stores a row whenever the state or an attribute changes,
        so the time of the gateway's sample is not one of them.
        """
        state = self.coordinator.states_by_unique_id.get(self._point.unique_id)
        if state is None:
            return None
        attrs: dict[str, Any] = {**state.attributes, "capability_id": self._point.capability_id}
        if state.quality:
            attrs["quality"] = state.quality
        return attrs

    async def _async_control(self, value: Any) -> None:
        """Send a new value to the gateway; a refusal reaches the user as text."""
        try:
            await self.coordinator.api.control(self._point.unique_id, value)
        except OptiBeeApiError as err:
            raise HomeAssistantError(str(err)) from err
        await self.coordinator.async_request_refresh()

    @property
    def _native_value(self) -> Any:
        state = self.coordinator.states_by_unique_id.get(self._point.unique_id)
        return None if state is None else state.value

    @property
    def should_poll(self) -> bool:
        return False


def _entity_category(value: str | None) -> EntityCategory | None:
    """The gateway's category, or none for a value this Home Assistant does not know."""
    try:
        return EntityCategory(value) if value else None
    except ValueError:
        return None
