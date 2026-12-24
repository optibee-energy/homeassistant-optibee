"""Gateway id change: the original registry entries survive, duplicates go."""

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.optibee.const import DOMAIN
from custom_components.optibee.migration import async_migrate_gateway_id

OLD = "0123456789abcdef0123456789abcdef"
NEW = "A0000TEST"


def _gateway_with_meter(hass, entry, gateway_id):
    dev_reg = dr.async_get(hass)
    gateway = dev_reg.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, gateway_id)}, name="gw"
    )
    meter = dev_reg.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, f"{gateway_id}:twin:meter-local")},
        name="meter",
    )
    meter = dev_reg.async_update_device(meter.id, via_device_id=gateway.id)
    return gateway, meter


def _sensor(hass, entry, device, unique_id, suggested):
    return er.async_get(hass).async_get_or_create(
        "sensor",
        DOMAIN,
        unique_id,
        config_entry=entry,
        device_id=device.id,
        suggested_object_id=suggested,
    )


async def test_former_gateway_id_is_rebased_and_duplicates_dropped(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=OLD)
    entry.add_to_hass(hass)
    old_gateway, old_meter = _gateway_with_meter(hass, entry, OLD)
    original = _sensor(hass, entry, old_meter, f"{OLD}:meter-local:energy_import", "energy_import")
    _, new_meter = _gateway_with_meter(hass, entry, NEW)
    duplicate = _sensor(hass, entry, new_meter, f"{NEW}:meter-local:energy_import", "energy_import")
    new_only = _sensor(hass, entry, new_meter, f"{NEW}:meter-local:grid_power_l1", "grid_power_l1")
    assert duplicate.entity_id == "sensor.energy_import_2"

    async_migrate_gateway_id(hass, entry, NEW)

    ent_reg = er.async_get(hass)
    dev_reg = dr.async_get(hass)
    assert ent_reg.async_get(original.entity_id).unique_id == f"{NEW}:meter-local:energy_import"
    assert ent_reg.async_get(duplicate.entity_id) is None
    assert ent_reg.async_get(new_only.entity_id).device_id == old_meter.id
    assert dev_reg.async_get(old_meter.id).identifiers == {(DOMAIN, f"{NEW}:twin:meter-local")}
    assert dev_reg.async_get(old_gateway.id).identifiers == {(DOMAIN, NEW)}
    assert dev_reg.async_get(new_meter.id) is None
    assert len(dr.async_entries_for_config_entry(dev_reg, entry.entry_id)) == 2


async def test_unchanged_gateway_id_is_a_no_op(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=OLD)
    entry.add_to_hass(hass)
    _, meter = _gateway_with_meter(hass, entry, OLD)
    sensor = _sensor(hass, entry, meter, f"{OLD}:meter-local:energy_import", "energy_import")

    async_migrate_gateway_id(hass, entry, OLD)

    assert er.async_get(hass).async_get(sensor.entity_id).unique_id == sensor.unique_id
