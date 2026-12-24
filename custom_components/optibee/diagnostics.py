"""Diagnostics support for OptiBee."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_BASE_URL, CONF_MACHINE_ID, CONF_TOKEN, DOMAIN

# People attach this file to public issues; the machine id is the serial number.
TO_REDACT = {CONF_BASE_URL, CONF_MACHINE_ID, CONF_TOKEN}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics with credentials redacted."""
    coordinator = entry.runtime_data
    return {
        "entry": async_redact_data(dict(entry.data), TO_REDACT),
        "counts": {
            "devices": len(coordinator.devices_by_uid),
            "entities": len(coordinator.entities_by_unique_id),
            "states": len(coordinator.states_by_unique_id),
        },
        "domain": DOMAIN,
    }
