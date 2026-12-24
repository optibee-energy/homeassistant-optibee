"""Constants for the OptiBee integration."""

from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "optibee"
NAME = "OptiBee"
CONF_BASE_URL = "base_url"
CONF_TOKEN = "token"
CONF_MACHINE_ID = "machine_id"
GATEWAY_DEVICE_UID = "gateway"

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.SWITCH,
    Platform.NUMBER,
    Platform.SELECT,
]

DEFAULT_PORT = 443
DEFAULT_PATH = "/app/io.optibee.home-assistant"
REQUEST_TIMEOUT = 15
STREAM_RETRY_S = 15
