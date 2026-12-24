"""The gateway's problem sensor: attributes, category and live refresh."""

import contextlib
from unittest.mock import AsyncMock, MagicMock

from homeassistant.helpers.entity import EntityCategory

from custom_components.optibee.coordinator import OptiBeeCoordinator, _changes_snapshot
from custom_components.optibee.entity import OptiBeeEntityBase
from custom_components.optibee.models import OptiBeeEntity, OptiBeeState

PROBLEM = {
    "unique_id": "m:inv:alerts:problem",
    "device_uid": "inv",
    "capability_id": "alerts",
    "name": "Problem",
    "platform": "binary_sensor",
    "device_class": "problem",
    "entity_category": "diagnostic",
}

PROBLEM_STATE = {
    "value": True,
    "quality": "good",
    "attributes": {
        "alert_count": 1,
        "muted_count": 0,
        "worst_severity": "critical",
        "alerts": [{"id": "a1", "code": "device.vendor_fault", "severity": "critical"}],
    },
}


def _entity(hass, description: dict, state: dict) -> OptiBeeEntityBase:
    coordinator = OptiBeeCoordinator(hass, MagicMock())
    coordinator._apply_snapshot(
        {"devices": [], "entities": [description], "state": {description["unique_id"]: state}}
    )
    return OptiBeeEntityBase(coordinator, OptiBeeEntity.from_api(description))


async def test_gateway_attributes_reach_home_assistant(hass) -> None:
    attrs = _entity(hass, PROBLEM, PROBLEM_STATE).extra_state_attributes
    assert attrs["alert_count"] == 1
    assert attrs["worst_severity"] == "critical"
    assert attrs["alerts"][0]["code"] == "device.vendor_fault"
    assert attrs["capability_id"] == "alerts"
    assert attrs["quality"] == "good"


async def test_gateway_cannot_shadow_the_integration_attributes(hass) -> None:
    state = {**PROBLEM_STATE, "attributes": {"capability_id": "spoofed", "quality": "spoofed"}}
    attrs = _entity(hass, PROBLEM, state).extra_state_attributes
    assert attrs["capability_id"] == "alerts"
    assert attrs["quality"] == "good"


async def test_entity_category_follows_the_gateway(hass) -> None:
    assert _entity(hass, PROBLEM, PROBLEM_STATE).entity_category is EntityCategory.DIAGNOSTIC
    config = {**PROBLEM, "entity_category": "config"}
    assert _entity(hass, config, PROBLEM_STATE).entity_category is EntityCategory.CONFIG
    for value in (None, "", "unheard-of"):
        plain = {**PROBLEM, "entity_category": value}
        assert _entity(hass, plain, PROBLEM_STATE).entity_category is None


def test_state_without_attributes() -> None:
    assert OptiBeeState.from_api({"value": 1}).attributes == {}
    assert OptiBeeState.from_api({"value": 1, "attributes": ["not", "a", "dict"]}).attributes == {}


def test_stream_events_that_refresh_the_snapshot() -> None:
    for event in (
        "point.update",
        "points.batch",
        "device.delta",
        "alert.raised",
        "alert.updated",
        "alert.cleared",
    ):
        assert _changes_snapshot(event), event
    for event in ("ping", "error", "message", None, 3):
        assert not _changes_snapshot(event), event


async def test_alert_event_on_the_stream_requests_a_refresh(hass) -> None:
    api = MagicMock()

    async def stream():
        yield {"event": "ping", "data": {}}
        yield {"event": "alert.raised", "data": {"id": "a1"}}
        raise _Stop

    api.stream = stream
    coordinator = OptiBeeCoordinator(hass, api)
    coordinator.async_request_refresh = AsyncMock()
    with contextlib.suppress(_Stop):
        await coordinator._stream_loop()
    coordinator.async_request_refresh.assert_awaited_once()


class _Stop(Exception):
    """Ends the otherwise endless stream loop in a test."""
