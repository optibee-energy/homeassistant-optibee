"""OptiBee Home Assistant integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import OptiBeeApiClient
from .const import CONF_BASE_URL, CONF_TOKEN, DOMAIN, PLATFORMS
from .coordinator import OptiBeeCoordinator
from .migration import async_migrate_gateway_id

type OptiBeeConfigEntry = ConfigEntry[OptiBeeCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: OptiBeeConfigEntry) -> bool:
    """Set up OptiBee from a config entry."""
    # OptiBee gateways serve HTTPS with a self-signed certificate on the local
    # network; TLS verification must be disabled (matches config_flow.py). The
    # WebSocket stream reuses this session, so this covers it too.
    session = async_get_clientsession(hass, verify_ssl=False)
    api = OptiBeeApiClient(session, entry.data[CONF_BASE_URL], entry.data.get(CONF_TOKEN))
    coordinator = OptiBeeCoordinator(hass, api)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    gateway_id = coordinator.gateway_id
    if gateway_id is not None:
        async_migrate_gateway_id(hass, entry, gateway_id)
    # A gateway id change while running would register a duplicate of every
    # device and entity; reloading lets the migration above run instead.
    reload_scheduled = False

    @callback
    def _reload_on_gateway_id_change() -> None:
        nonlocal reload_scheduled
        if reload_scheduled or coordinator.gateway_id in (None, gateway_id):
            return
        reload_scheduled = True
        hass.config_entries.async_schedule_reload(entry.entry_id)

    entry.async_on_unload(coordinator.async_add_listener(_reload_on_gateway_id_change))
    _register_devices(hass, entry, coordinator)
    # Devices, like entities, are exported as the gateway discovers them, so keep
    # the registry in sync on every update instead of only at setup time.
    entry.async_on_unload(
        coordinator.async_add_listener(lambda: _register_devices(hass, entry, coordinator))
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await coordinator.async_start_stream()
    return True


@callback
def _register_devices(
    hass: HomeAssistant, entry: OptiBeeConfigEntry, coordinator: OptiBeeCoordinator
) -> None:
    """Register every device OptiBee reports, straight from its device list.

    Devices are created automatically from the gateway's export — there is no
    manual configuration. Registering them here (rather than relying on entities
    to imply their device) means the gateway hub and any device without entities
    still appear, and each child can be linked to its parent here: creating a
    device with ``via_device`` ends in Home Assistant 2027.8, and its successor
    does not exist in the oldest version this integration supports.
    """
    registry = dr.async_get(hass)
    registry_ids: dict[str, str] = {}
    for device in coordinator.devices_by_uid.values():
        identifiers = {(DOMAIN, ident) for ident in device.identifiers} or {(DOMAIN, device.uid)}
        kwargs: dict[str, object] = {
            "config_entry_id": entry.entry_id,
            "identifiers": identifiers,
            "name": device.name,
            "manufacturer": device.manufacturer or "Beeker",
        }
        if device.model:
            kwargs["model"] = device.model
        registry_ids[device.uid] = registry.async_get_or_create(**kwargs).id
    for device in coordinator.devices_by_uid.values():
        parent = registry_ids.get(device.via_device_uid or "")
        if parent is not None and device.via_device_uid != device.uid:
            registry.async_update_device(registry_ids[device.uid], via_device_id=parent)


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: OptiBeeConfigEntry, device_entry: dr.DeviceEntry
) -> bool:
    """Allow deleting a device only once the gateway no longer exports it.

    Without this hook Home Assistant refuses every deletion, so a device removed
    on the gateway stays in the registry for good as an empty, unavailable shell.
    A device the gateway still exports would be re-registered on the next
    update, so deleting it is refused rather than silently undone.
    """
    exported = {
        (DOMAIN, ident)
        for device in entry.runtime_data.devices_by_uid.values()
        for ident in (device.identifiers or (device.uid,))
    }
    return not device_entry.identifiers & exported


async def async_unload_entry(hass: HomeAssistant, entry: OptiBeeConfigEntry) -> bool:
    """Unload an OptiBee config entry."""
    await entry.runtime_data.async_stop_stream()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
