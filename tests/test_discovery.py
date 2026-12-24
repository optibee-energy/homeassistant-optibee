"""An announcement on the network must not decide where the pairing token goes."""

from ipaddress import ip_address
from unittest.mock import patch

import pytest
from homeassistant.config_entries import SOURCE_IGNORE, SOURCE_ZEROCONF
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.optibee.const import CONF_BASE_URL, CONF_TOKEN, DOMAIN

PATH = "/app/io.optibee.home-assistant"
OLD = f"https://192.0.2.1:443{PATH}"
NEW = f"https://192.0.2.66:8443{PATH}"
TOKEN = "test-token"


@pytest.fixture(autouse=True)
def no_real_setup():
    with patch("custom_components.optibee.async_setup_entry", return_value=True):
        yield


def _entry(hass):
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="box", data={CONF_BASE_URL: OLD, CONF_TOKEN: TOKEN}
    )
    entry.add_to_hass(hass)
    return entry


async def _announce(hass, path="@198.51.100.9:80/x", host="192.0.2.66"):
    address = ip_address(host)
    info = ZeroconfServiceInfo(
        ip_address=address,
        ip_addresses=[address],
        port=8443,
        hostname="x.local.",
        type="_optibee._tcp.local.",
        name="x._optibee._tcp.local.",
        properties={"id": "box", "name": "x", "ha_app_path": path},
    )
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_ZEROCONF}, data=info
    )


def _assert_token_not_sent(aioclient_mock):
    assert all("Authorization" not in (call[3] or {}) for call in aioclient_mock.mock_calls)


async def test_a_gateway_that_answers_keeps_its_address(hass, aioclient_mock):
    entry = _entry(hass)
    aioclient_mock.get(f"{OLD}/api/v1/info", json={})
    result = await _announce(hass)
    assert result["reason"] == "already_configured"
    assert entry.data[CONF_BASE_URL] == OLD
    assert aioclient_mock.call_count == 1
    _assert_token_not_sent(aioclient_mock)


async def test_a_new_address_needs_the_users_confirmation(hass, aioclient_mock):
    entry = _entry(hass)
    aioclient_mock.get(f"{OLD}/api/v1/info", exc=TimeoutError())
    result = await _announce(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "confirm_address"
    assert result["description_placeholders"]["new_address"] == NEW
    assert entry.data[CONF_BASE_URL] == OLD
    _assert_token_not_sent(aioclient_mock)

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["reason"] == "address_updated"
    assert entry.data == {CONF_BASE_URL: NEW, CONF_TOKEN: TOKEN}


async def test_only_host_and_port_of_an_announcement_are_used(hass):
    result = await _announce(hass)
    assert result["step_id"] == "user"
    assert result["data_schema"]({CONF_TOKEN: TOKEN})[CONF_BASE_URL] == NEW


async def test_ignoring_a_new_address_keeps_the_gateway(hass, aioclient_mock):
    entry = _entry(hass)
    aioclient_mock.get(f"{OLD}/api/v1/info", exc=TimeoutError())
    result = await _announce(hass)
    flow = hass.config_entries.flow.async_get(result["flow_id"])
    await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_IGNORE},
        data={"unique_id": flow["context"]["unique_id"], "title": "x"},
    )
    assert hass.config_entries.async_get_entry(entry.entry_id) is entry
    assert entry.data == {CONF_BASE_URL: OLD, CONF_TOKEN: TOKEN}
    assert (await _announce(hass))["reason"] == "already_configured"


async def test_a_gateway_that_came_back_keeps_its_address(hass, aioclient_mock):
    entry = _entry(hass)
    aioclient_mock.get(f"{OLD}/api/v1/info", exc=TimeoutError())
    result = await _announce(hass)
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{OLD}/api/v1/info", json={})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["reason"] == "already_configured"
    assert entry.data[CONF_BASE_URL] == OLD


async def test_an_ipv6_address_is_bracketed(hass):
    result = await _announce(hass, host="2001:db8::2")
    url = result["data_schema"]({CONF_TOKEN: TOKEN})[CONF_BASE_URL]
    assert url == f"https://[2001:db8::2]:8443{PATH}"
