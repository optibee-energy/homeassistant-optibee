"""Keep the registry attached to a gateway whose id changed.

Every unique_id and device identifier the gateway exports is prefixed with its
gateway id ("<gateway id>:<device>:<point>"; the gateway device itself is the
bare id). When that id changes (gateway firmware switched it from machine-id to
serial number), Home Assistant would otherwise see a brand-new gateway: a
duplicate "_2" entity for every point, while the original entities - the ones
dashboards, the energy panel and long-term statistics reference - go
unavailable for good.

A config entry is one gateway, so any registered prefix other than the current
gateway id is a former id of the same gateway. The original registry entries
are rewritten to the current id (keeping entity_id and history); duplicates
created under the new id in the meantime are dropped.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


@callback
def async_migrate_gateway_id(hass: HomeAssistant, entry: ConfigEntry, gateway_id: str) -> None:
    """Move every registry entry of this config entry onto ``gateway_id``."""
    ent_reg = er.async_get(hass)
    dev_reg = dr.async_get(hass)
    entities = er.async_entries_for_config_entry(ent_reg, entry.entry_id)
    former_ids = {e.unique_id.split(":", 1)[0] for e in entities if ":" in e.unique_id}
    former_ids.discard(gateway_id)
    for former_id in former_ids:
        _LOGGER.warning(
            "OptiBee gateway id changed from …%s to …%s; migrating its devices and entities",
            former_id[-4:],
            gateway_id[-4:],
        )
        _migrate_entities(ent_reg, entry, former_id, gateway_id)
        _migrate_devices(dev_reg, ent_reg, entry, former_id, gateway_id)


def _rebase(value: str, former_id: str, gateway_id: str) -> str | None:
    if value == former_id:
        return gateway_id
    if value.startswith(former_id + ":"):
        return gateway_id + value[len(former_id) :]
    return None


def _migrate_entities(
    ent_reg: er.EntityRegistry, entry: ConfigEntry, former_id: str, gateway_id: str
) -> None:
    for entity in er.async_entries_for_config_entry(ent_reg, entry.entry_id):
        target = _rebase(entity.unique_id, former_id, gateway_id)
        if target is None:
            continue
        duplicate = ent_reg.async_get_entity_id(entity.domain, DOMAIN, target)
        if duplicate is not None:
            ent_reg.async_remove(duplicate)
        ent_reg.async_update_entity(entity.entity_id, new_unique_id=target)


def _migrate_devices(
    dev_reg: dr.DeviceRegistry,
    ent_reg: er.EntityRegistry,
    entry: ConfigEntry,
    former_id: str,
    gateway_id: str,
) -> None:
    devices = dr.async_entries_for_config_entry(dev_reg, entry.entry_id)
    device_by_identifier = {ident: d for d in devices for ident in d.identifiers}
    for device in devices:
        new_identifiers = {
            (domain, _rebase(ident, former_id, gateway_id) or ident if domain == DOMAIN else ident)
            for domain, ident in device.identifiers
        }
        if new_identifiers == device.identifiers:
            continue
        for identifier in new_identifiers - device.identifiers:
            duplicate = device_by_identifier.get(identifier)
            if duplicate is not None and duplicate.id != device.id:
                _adopt_entities(ent_reg, duplicate.id, device.id)
                dev_reg.async_remove_device(duplicate.id)
        dev_reg.async_update_device(device.id, new_identifiers=new_identifiers)


def _adopt_entities(ent_reg: er.EntityRegistry, from_device_id: str, to_device_id: str) -> None:
    """Keep points that only exist since the id change, instead of deleting them."""
    for entity in er.async_entries_for_device(
        ent_reg, from_device_id, include_disabled_entities=True
    ):
        ent_reg.async_update_entity(entity.entity_id, device_id=to_device_id)
