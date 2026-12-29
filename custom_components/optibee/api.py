"""Async client for the OptiBee Home Assistant adapter API."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from typing import Any

from aiohttp import ClientError, ClientResponse, ClientSession, WSMsgType

from .const import REQUEST_TIMEOUT

_LOGGER = logging.getLogger(__name__)


class OptiBeeApiError(Exception):
    """Base OptiBee API error."""


class OptiBeeAuthError(OptiBeeApiError):
    """Authentication failed."""


async def _error(response: ClientResponse) -> OptiBeeApiError:
    """The gateway's own words when it gave any, so the user can act on them."""
    message = None
    try:
        body = await response.json(content_type=None)
        if isinstance(body, dict) and isinstance(body.get("message"), str):
            message = body["message"]
    except (ClientError, ValueError):
        pass
    # 403 with a message is a permission the owner has not given, not a bad token.
    if response.status == 401 or (response.status == 403 and message is None):
        return OptiBeeAuthError("OptiBee rejected the configured token")
    return OptiBeeApiError(message or f"OptiBee API returned HTTP {response.status}")


class OptiBeeApiClient:
    """Client for optibee-homeassistant-app."""

    def __init__(self, session: ClientSession, base_url: str, token: str | None = None) -> None:
        self._session = session
        self.base_url = base_url.rstrip("/")
        self.token = token

    async def info(self) -> dict[str, Any]:
        return await self._request("GET", "/api/v1/info")

    async def state(self) -> dict[str, Any]:
        return await self._request("GET", "/api/v1/state")

    async def control(self, unique_id: str, value: Any) -> dict[str, Any]:
        return await self._request(
            "POST",
            "/api/v1/control",
            json={"unique_id": unique_id, "value": value},
        )

    async def stream(self) -> AsyncIterator[dict[str, Any]]:
        """Yield messages from the OptiBee WebSocket stream."""
        url = self._websocket_url("/api/v1/stream")
        headers = self._headers()
        try:
            async with self._session.ws_connect(url, headers=headers, heartbeat=30) as ws:
                async for msg in ws:
                    if msg.type == WSMsgType.TEXT:
                        data = msg.json()
                        if isinstance(data, dict):
                            yield data
                    elif msg.type in (WSMsgType.CLOSED, WSMsgType.ERROR):
                        break
        except (asyncio.TimeoutError, ClientError) as err:
            raise OptiBeeApiError(f"WebSocket stream failed: {err}") from err

    async def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        headers = self._headers()
        try:
            async with self._session.request(
                method,
                f"{self.base_url}{path}",
                headers=headers,
                timeout=REQUEST_TIMEOUT,
                **kwargs,
            ) as response:
                if response.status >= 400:
                    raise await _error(response)
                data = await response.json()
                if not isinstance(data, dict):
                    raise OptiBeeApiError("OptiBee returned a non-object JSON payload")
                return data
        except (asyncio.TimeoutError, ClientError, ValueError) as err:
            raise OptiBeeApiError(f"Cannot reach OptiBee: {err}") from err

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _websocket_url(self, path: str) -> str:
        if self.base_url.startswith("https://"):
            return "wss://" + self.base_url.removeprefix("https://") + path
        if self.base_url.startswith("http://"):
            return "ws://" + self.base_url.removeprefix("http://") + path
        return self.base_url + path
