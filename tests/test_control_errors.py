"""What the user sees in Home Assistant when the gateway refuses a control."""

from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from custom_components.optibee.api import OptiBeeApiClient, OptiBeeApiError, OptiBeeAuthError
from custom_components.optibee.coordinator import OptiBeeCoordinator
from custom_components.optibee.models import OptiBeeEntity
from custom_components.optibee.number import OptiBeeNumber

BASE = "https://gateway.test/app/io.optibee.home-assistant"
NOT_ALLOWED = "OptiBee does not let Home Assistant control this device."
LIMIT = {
    "unique_id": "m:charger:cap:evse:set_import_limit",
    "device_uid": "charger",
    "capability_id": "set_import_limit",
    "name": "Import limit",
    "platform": "number",
    "writable": True,
}


def _client(hass) -> OptiBeeApiClient:
    return OptiBeeApiClient(async_get_clientsession(hass), BASE, "pairing-token")


async def test_a_refused_control_carries_the_gateway_message(hass, aioclient_mock) -> None:
    aioclient_mock.post(
        f"{BASE}/api/v1/control",
        status=403,
        json={"code": "CONTROL_NOT_ALLOWED", "message": NOT_ALLOWED},
    )
    with pytest.raises(OptiBeeApiError, match=NOT_ALLOWED) as raised:
        await _client(hass).control(LIMIT["unique_id"], 6000)
    assert not isinstance(raised.value, OptiBeeAuthError)


async def test_an_older_gateway_app_still_explains_itself(hass, aioclient_mock) -> None:
    message = 'edge-platform invoke returned 403: {"code":"FORBIDDEN"}'
    aioclient_mock.post(
        f"{BASE}/api/v1/control",
        status=502,
        json={"code": "EDGE_PLATFORM_UNAVAILABLE", "message": message},
    )
    with pytest.raises(OptiBeeApiError, match="returned 403"):
        await _client(hass).control(LIMIT["unique_id"], 6000)


async def test_a_wrong_pairing_token_is_still_an_auth_error(hass, aioclient_mock) -> None:
    aioclient_mock.get(
        f"{BASE}/api/v1/state",
        status=401,
        json={"code": "UNAUTHENTICATED", "message": "missing or invalid Home Assistant token"},
    )
    aioclient_mock.get(f"{BASE}/api/v1/info", status=403, text="Forbidden")
    with pytest.raises(OptiBeeAuthError):
        await _client(hass).state()
    with pytest.raises(OptiBeeAuthError):
        await _client(hass).info()


async def test_the_entity_shows_the_message_instead_of_a_traceback(hass) -> None:
    api = MagicMock()
    api.control = AsyncMock(side_effect=OptiBeeApiError(NOT_ALLOWED))
    coordinator = OptiBeeCoordinator(hass, api)
    coordinator.async_request_refresh = AsyncMock()
    number = OptiBeeNumber(coordinator, OptiBeeEntity.from_api(LIMIT))
    with pytest.raises(HomeAssistantError, match=NOT_ALLOWED):
        await number.async_set_native_value(6000)
    coordinator.async_request_refresh.assert_not_awaited()
