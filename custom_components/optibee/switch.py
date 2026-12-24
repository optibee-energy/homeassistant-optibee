"""Switch platform for OptiBee."""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import OptiBeeCoordinator
from .entity import OptiBeeEntityBase, async_add_platform_entities


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: OptiBeeCoordinator = entry.runtime_data
    async_add_platform_entities(entry, coordinator, async_add_entities, "switch", OptiBeeSwitch)


class OptiBeeSwitch(OptiBeeEntityBase, SwitchEntity):
    """OptiBee switch."""

    @property
    def is_on(self) -> bool | None:
        value = self._native_value
        if value is None:
            return None
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.lower() in {"1", "true", "on", "yes", "enabled"}
        return bool(value)

    async def async_turn_on(self, **kwargs) -> None:
        await self.coordinator.api.control(self._point.unique_id, True)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.api.control(self._point.unique_id, False)
        await self.coordinator.async_request_refresh()
