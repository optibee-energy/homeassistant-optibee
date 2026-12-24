"""Number platform for OptiBee."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import OptiBeeCoordinator
from .entity import OptiBeeEntityBase, async_add_platform_entities
from .models import coerce_numeric


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: OptiBeeCoordinator = entry.runtime_data
    async_add_platform_entities(entry, coordinator, async_add_entities, "number", OptiBeeNumber)


class OptiBeeNumber(OptiBeeEntityBase, NumberEntity):
    """OptiBee number."""

    @property
    def native_value(self) -> float | None:
        number = coerce_numeric(self._native_value)
        return None if number is None else float(number)

    @property
    def native_unit_of_measurement(self) -> str | None:
        return self._point.unit

    @property
    def native_min_value(self) -> float | None:
        return self._point.native_min

    @property
    def native_max_value(self) -> float | None:
        return self._point.native_max

    @property
    def native_step(self) -> float | None:
        return self._point.native_step

    @property
    def device_class(self) -> str | None:
        return self._point.device_class

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.api.control(self._point.unique_id, value)
        await self.coordinator.async_request_refresh()
