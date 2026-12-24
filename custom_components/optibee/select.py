"""Select platform for OptiBee."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import OptiBeeCoordinator
from .entity import OptiBeeEntityBase, async_add_platform_entities


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: OptiBeeCoordinator = entry.runtime_data
    async_add_platform_entities(entry, coordinator, async_add_entities, "select", OptiBeeSelect)


class OptiBeeSelect(OptiBeeEntityBase, SelectEntity):
    """OptiBee select."""

    @property
    def options(self) -> list[str]:
        return list(self._point.options)

    @property
    def current_option(self) -> str | None:
        value = self._native_value
        return None if value is None else str(value)

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.api.control(self._point.unique_id, option)
        await self.coordinator.async_request_refresh()
