"""Binary sensor platform for OptiBee."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import OptiBeeCoordinator
from .entity import OptiBeeEntityBase, async_add_platform_entities


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: OptiBeeCoordinator = entry.runtime_data
    async_add_platform_entities(
        entry, coordinator, async_add_entities, "binary_sensor", OptiBeeBinarySensor
    )


class OptiBeeBinarySensor(OptiBeeEntityBase, BinarySensorEntity):
    """OptiBee binary sensor."""

    @property
    def is_on(self) -> bool | None:
        value = self._native_value
        if value is None:
            return None
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.lower() in {"1", "true", "on", "yes", "connected", "online"}
        return bool(value)

    @property
    def device_class(self) -> str | None:
        return self._point.device_class
