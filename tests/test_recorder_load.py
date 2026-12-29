"""What Home Assistant writes to its database for an OptiBee entity."""

from unittest.mock import MagicMock

from custom_components.optibee.coordinator import OptiBeeCoordinator
from custom_components.optibee.entity import OptiBeeEntityBase
from custom_components.optibee.models import OptiBeeEntity

VOLTAGE = {
    "unique_id": "m:meter:voltage_l1",
    "device_uid": "meter",
    "capability_id": "voltage_l1",
    "name": "Voltage L1",
    "platform": "sensor",
    "device_class": "voltage",
    "unit": "V",
}


def _attributes_at(hass, ts: str) -> dict:
    coordinator = OptiBeeCoordinator(hass, MagicMock())
    state = {"value": 230.1, "quality": "good", "ts": ts}
    coordinator._apply_snapshot(
        {"devices": [], "entities": [VOLTAGE], "state": {VOLTAGE["unique_id"]: state}}
    )
    entity = OptiBeeEntityBase(coordinator, OptiBeeEntity.from_api(VOLTAGE))
    return entity.extra_state_attributes


async def test_a_new_sample_of_the_same_value_changes_nothing(hass) -> None:
    """Home Assistant stores a row whenever the state or an attribute changes."""
    first = _attributes_at(hass, "2026-12-24T10:00:00Z")
    later = _attributes_at(hass, "2026-12-24T10:00:10Z")
    assert first == later
    assert first == {"capability_id": "voltage_l1", "quality": "good"}
