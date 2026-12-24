"""Deleting a device: only those the gateway no longer exports."""

from unittest.mock import MagicMock

from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.optibee import async_remove_config_entry_device
from custom_components.optibee.const import DOMAIN
from custom_components.optibee.coordinator import OptiBeeCoordinator


async def test_only_devices_gone_from_the_gateway_can_be_deleted(hass) -> None:
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    coordinator = OptiBeeCoordinator(hass, MagicMock())
    coordinator._apply_snapshot(
        {
            "devices": [
                {"uid": "gateway", "name": "gw", "identifiers": ["m"]},
                {"uid": "dryer", "name": "Dryer", "identifiers": ["m:twin:dryer"]},
            ],
            "entities": [],
            "state": {},
        }
    )
    entry.runtime_data = coordinator
    dev_reg = dr.async_get(hass)

    def device(ident: str) -> dr.DeviceEntry:
        return dev_reg.async_get_or_create(
            config_entry_id=entry.entry_id, identifiers={(DOMAIN, ident)}
        )

    assert not await async_remove_config_entry_device(hass, entry, device("m"))
    assert not await async_remove_config_entry_device(hass, entry, device("m:twin:dryer"))
    assert await async_remove_config_entry_device(hass, entry, device("m:twin:old-plug"))
