"""Config flow for OptiBee."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import OptiBeeApiClient, OptiBeeApiError, OptiBeeAuthError
from .const import CONF_BASE_URL, CONF_MACHINE_ID, CONF_TOKEN, DEFAULT_PATH, DEFAULT_PORT, DOMAIN

if TYPE_CHECKING:
    from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo


class OptiBeeConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle an OptiBee config flow."""

    VERSION = 1

    def __init__(self) -> None:
        self._discovered_base_url: str | None = None
        self._discovered_name: str | None = None
        self._moved_entry: config_entries.ConfigEntry | None = None

    async def async_step_zeroconf(
        self, discovery_info: ZeroconfServiceInfo
    ) -> config_entries.ConfigFlowResult:
        """Handle Zeroconf discovery.

        Anyone on the network can announce any gateway id, so an announcement
        never decides where the token goes: only its host and port are used, and
        a known gateway gets a new address only when the user confirms it.
        """
        props = discovery_info.properties
        port = discovery_info.port or DEFAULT_PORT
        host = f"[{discovery_info.host}]" if ":" in discovery_info.host else discovery_info.host
        self._discovered_base_url = f"https://{host}:{port}{DEFAULT_PATH}"
        self._discovered_name = str(props.get("name") or discovery_info.name or "OptiBee Energy")
        machine_id = props.get("id")
        if machine_id:
            entry = await self.async_set_unique_id(str(machine_id))
            if entry is not None:
                return await self._async_known_gateway_announced(entry)
        # Also dedupe by URL: entries created while the adapter misreported its
        # machine id (it fell back to "unknown" before reading the platform.env
        # identity) carry a unique_id that can never match the mDNS id, so the
        # already-added gateway would keep showing up as a new discovery.
        self._async_abort_entries_match({CONF_BASE_URL: self._discovered_base_url})
        # Every OptiBee gateway advertises the same integration name, so surface
        # the per-device name (model-serial from the mDNS TXT) in the discovery
        # card and the add-form title. Without this, two gateways on one network
        # are indistinguishable in the discovery list.
        self.context["title_placeholders"] = {"name": self._discovered_name}
        return await self.async_step_user()

    async def _async_known_gateway_announced(
        self, entry: config_entries.ConfigEntry
    ) -> config_entries.ConfigFlowResult:
        current = entry.data.get(CONF_BASE_URL)
        if not current or current == self._discovered_base_url:
            return self.async_abort(reason="already_configured")
        if await self._async_gateway_answers(current):
            return self.async_abort(reason="already_configured")
        # Ignoring a flow deletes the entry that has its unique id: this flow must
        # not carry the gateway's own.
        if await self.async_set_unique_id(f"{entry.unique_id}@{self._discovered_base_url}"):
            return self.async_abort(reason="already_configured")
        self._moved_entry = entry
        self.context["title_placeholders"] = {"name": entry.title}
        return await self.async_step_confirm_address()

    async def _async_gateway_answers(self, base_url: str) -> bool:
        """Ask without the token whether a gateway answers at this address."""
        session = async_get_clientsession(self.hass, verify_ssl=False)
        try:
            await OptiBeeApiClient(session, base_url).info()
        except OptiBeeApiError:
            return False
        return True

    async def async_step_confirm_address(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Let the user decide whether a gateway that stopped answering has moved."""
        assert self._moved_entry is not None
        if user_input is not None:
            if await self._async_gateway_answers(self._moved_entry.data[CONF_BASE_URL]):
                return self.async_abort(reason="already_configured")
            return self.async_update_reload_and_abort(
                self._moved_entry,
                data_updates={CONF_BASE_URL: self._discovered_base_url},
                reason="address_updated",
            )
        return self.async_show_form(
            step_id="confirm_address",
            description_placeholders={
                "name": self._moved_entry.title,
                "old_address": self._moved_entry.data[CONF_BASE_URL],
                "new_address": self._discovered_base_url or "",
            },
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Collect the adapter URL and pairing token, then verify them.

        The pairing token is printed in the OptiBee Home Assistant adapter logs
        on the gateway; the user copies it here. There is no interactive
        approval step.
        """
        errors: dict[str, str] = {}
        if user_input is not None:
            base_url = str(user_input[CONF_BASE_URL]).rstrip("/")
            token = str(user_input[CONF_TOKEN]).strip()
            # OptiBee gateways serve HTTPS with a self-signed certificate on the
            # local network, so TLS verification must be disabled (matches the
            # runtime session in __init__.py).
            session = async_get_clientsession(self.hass, verify_ssl=False)
            client = OptiBeeApiClient(session, base_url, token)
            try:
                info = await client.info()
                await client.state()
            except OptiBeeAuthError:
                errors["base"] = "invalid_auth"
            except OptiBeeApiError:
                errors["base"] = "cannot_connect"
            else:
                machine_id = str(info.get("machine_id") or base_url)
                # A discovery flow already carries the authoritative unique_id
                # from the mDNS TXT record; never overwrite it with the
                # adapter-reported machine_id (a misconfigured adapter reports
                # "unknown", which would break discovery dedup for the entry).
                if self.unique_id is None:
                    await self.async_set_unique_id(machine_id)
                self._abort_if_unique_id_configured(updates={CONF_BASE_URL: base_url})
                machine_id = self.unique_id or machine_id
                # Prefer the discovered per-device name (model-serial) so multiple
                # gateways get distinct entry titles. The adapter-reported name is
                # the same "OptiBee Energy Gateway" on every device, so it can only
                # be a last-resort fallback for manual setups.
                return self.async_create_entry(
                    title=str(self._discovered_name or info.get("name") or "OptiBee Energy"),
                    data={
                        CONF_BASE_URL: base_url,
                        CONF_TOKEN: token,
                        CONF_MACHINE_ID: machine_id,
                    },
                )

        return self.async_show_form(step_id="user", data_schema=self._user_schema(), errors=errors)

    def _user_schema(self) -> vol.Schema:
        return vol.Schema(
            {
                vol.Required(CONF_BASE_URL, default=self._discovered_base_url or ""): str,
                vol.Required(CONF_TOKEN): str,
            }
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> config_entries.OptionsFlow:
        return OptiBeeOptionsFlow()


class OptiBeeOptionsFlow(config_entries.OptionsFlow):
    """Options flow placeholder for beta."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        return self.async_create_entry(title="", data={})
