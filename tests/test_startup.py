"""The stream never ends, and Home Assistant must not wait for it when it starts."""

import asyncio
from unittest.mock import AsyncMock, patch

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.optibee.const import CONF_BASE_URL, CONF_TOKEN, DOMAIN


async def _endless_stream(self):
    await asyncio.Event().wait()
    yield {}


async def test_the_open_stream_does_not_hold_up_startup(hass):
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="box", data={CONF_BASE_URL: "https://192.0.2.1", CONF_TOKEN: "t"}
    )
    entry.add_to_hass(hass)
    client = "custom_components.optibee.OptiBeeApiClient"
    with (
        patch(f"{client}.state", AsyncMock(return_value={})),
        patch(f"{client}.stream", _endless_stream),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        async with asyncio.timeout(5):
            await hass.async_block_till_done()
        assert await hass.config_entries.async_unload(entry.entry_id)
