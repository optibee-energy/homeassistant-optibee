"""Sensor platform for OptiBee."""

from __future__ import annotations

import logging

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import OptiBeeCoordinator
from .entity import OptiBeeEntityBase, async_add_platform_entities
from .models import coerce_numeric

_LOGGER = logging.getLogger(__name__)

# Sensor device classes whose state is text, not a measurement.
TEXTUAL_DEVICE_CLASSES = {"date", "timestamp", "enum"}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: OptiBeeCoordinator = entry.runtime_data
    async_add_platform_entities(entry, coordinator, async_add_entities, "sensor", OptiBeeSensor)


class OptiBeeSensor(OptiBeeEntityBase, SensorEntity):
    """OptiBee sensor."""

    @property
    def _is_numeric(self) -> bool:
        """Whether Home Assistant will require this sensor's state to be a number."""
        if self._point.device_class in TEXTUAL_DEVICE_CLASSES:
            return False
        return bool(self._point.state_class or self._point.unit or self._point.device_class)

    @property
    def native_value(self):
        value = self._native_value
        if value is None or not self._is_numeric:
            return value
        number = coerce_numeric(value)
        if number is None:
            _LOGGER.debug(
                "Ignoring non-numeric value %r for numeric sensor %s",
                value,
                self._point.unique_id,
            )
        return number

    @property
    def native_unit_of_measurement(self) -> str | None:
        return self._point.unit

    @property
    def device_class(self) -> str | None:
        return self._point.device_class

    @property
    def state_class(self) -> SensorStateClass | str | None:
        return self._point.state_class
