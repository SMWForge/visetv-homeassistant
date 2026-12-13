"""Einrichten: Fernseher finden (Zeroconf oder Adresse), Code vom Bildschirm eingeben."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo
from homeassistant.helpers.service_info.ssdp import SsdpServiceInfo
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from yarl import URL

from .api import DEFAULT_PORT, VisetvClient, VisetvError, VisetvPairError, fetch_fingerprint
from .const import CONF_DEVICE_ID, CONF_FINGERPRINT, CONF_TOKEN, DOMAIN


class VisetvConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._host = ""
        self._port = DEFAULT_PORT
        self._fp = ""
        self._info: dict = {}
        self._client: VisetvClient | None = None
        self._hosts: list[str] = []       # gefundene Adressen, falls die erste Verbindung nicht klappt
        self._found_name = ""

    async def _connect(self, host: str, port: int) -> None:
        self._host, self._port = host, port
        self._fp = await fetch_fingerprint(host, port)
        self._client = VisetvClient(async_get_clientsession(self.hass), host, port, fingerprint=self._fp)
        self._info = await self._client.info()

    async def _connect_any(self, hosts: list[str], port: int) -> None:
        """Nacheinander alle Adressen probieren (IPv4, Name, IPv6)."""
        last: VisetvError | None = None
        for host in dict.fromkeys(h for h in hosts if h):
            try:
                await self._connect(host, port)
                return
            except VisetvError as err:
                last = err
        raise last or VisetvError("keine Adresse")

    @property
    def _name(self) -> str:
        if not self._info:
            return f"Vise TV {self._found_name}".strip()
        return f"Vise TV {self._info.get('name', '')}".strip()

    async def _discovered(self, hosts: list[str], port: int, name: str) -> ConfigFlowResult:
        """Gemeinsamer Weg für Zeroconf, DHCP und SSDP: Gerät zeigen, auch wenn die Schnittstelle (noch) nicht antwortet."""
        hosts = [h for h in hosts if h]
        for entry in self._async_current_entries(include_ignore=False):
            if entry.data.get(CONF_HOST) in hosts:
                return self.async_abort(reason="already_configured")
        self._hosts, self._port, self._found_name = hosts, port, name
        try:
            await self._connect_any(hosts, port)
        except VisetvError:
            # Fernseher ist da, aber Port 8787 antwortet nicht: trotzdem anzeigen und beim Bestätigen erklären
            await self.async_set_unique_id(f"host:{hosts[0]}")
            self._abort_if_unique_id_configured()
        else:
            await self.async_set_unique_id(self._info["id"])
            self._abort_if_unique_id_configured(updates={CONF_HOST: self._host, CONF_PORT: self._port})
        self.context["title_placeholders"] = {"name": self._name}
        return await self.async_step_confirm()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            try:
                await self._connect(user_input[CONF_HOST].strip(), user_input.get(CONF_PORT, DEFAULT_PORT))
            except VisetvError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(self._info["id"])
                self._abort_if_unique_id_configured(updates={CONF_HOST: self._host, CONF_PORT: self._port})
                return await self.async_step_pair()
        return self.async_show_form(
            step_id="user", errors=errors,
            data_schema=vol.Schema({vol.Required(CONF_HOST, default="visetv.local"): str,
                                    vol.Optional(CONF_PORT, default=DEFAULT_PORT): int}))

    async def async_step_zeroconf(self, discovery_info: ZeroconfServiceInfo) -> ConfigFlowResult:
        addrs = [str(a) for a in discovery_info.ip_addresses if not a.is_link_local]
        v4 = [a for a in addrs if ":" not in a]
        host = (discovery_info.hostname or "").rstrip(".")
        name = discovery_info.name.split("._visetv")[0].replace("Vise TV", "").strip()
        return await self._discovered(v4 + [host] + [a for a in addrs if ":" in a],
                                      discovery_info.port or DEFAULT_PORT, name)

    async def async_step_dhcp(self, discovery_info: DhcpServiceInfo) -> ConfigFlowResult:
        return await self._discovered([discovery_info.ip, f"{discovery_info.hostname}.local"], DEFAULT_PORT,
                                      discovery_info.hostname)

    async def async_step_ssdp(self, discovery_info: SsdpServiceInfo) -> ConfigFlowResult:
        host = URL(discovery_info.ssdp_location or "").host or ""
        name = discovery_info.upnp.get("friendlyName", "").replace("Vise TV", "").strip(" ()")
        return await self._discovered([host], DEFAULT_PORT, name)

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            if not self._client:
                try:
                    await self._connect_any(self._hosts, self._port)
                except VisetvError:
                    errors["base"] = "api_unreachable"
                else:
                    await self.async_set_unique_id(self._info["id"], raise_on_progress=False)
                    self._abort_if_unique_id_configured(updates={CONF_HOST: self._host, CONF_PORT: self._port})
            if not errors:
                return await self.async_step_pair()
        return self.async_show_form(step_id="confirm", errors=errors,
                                    description_placeholders={"name": self._name, "host": (self._hosts or [self._host])[0]})

    async def async_step_pair(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors = {}
        assert self._client
        if user_input is None:
            try:
                await self._client.pair_start()
            except VisetvError as err:
                return self.async_abort(reason="locked" if "gesperrt" in str(err) else "cannot_connect")
        else:
            try:
                data = await self._client.pair_finish(user_input["code"].strip(),
                                                      f"Home Assistant ({self.hass.config.location_name})")
            except VisetvPairError as err:
                if "gesperrt" in str(err):
                    return self.async_abort(reason="locked")
                if "kein Code" in str(err):
                    await self._client.pair_start()  # abgelaufen: neuen Code zeigen
                    errors["base"] = "expired"
                else:
                    errors["base"] = "invalid_code"
            except VisetvError:
                errors["base"] = "cannot_connect"
            else:
                entry_data = {CONF_HOST: self._host, CONF_PORT: self._port, CONF_TOKEN: data["token"],
                              CONF_FINGERPRINT: self._fp, CONF_DEVICE_ID: self._info["id"]}
                if self.source == "reauth":
                    return self.async_update_reload_and_abort(self._get_reauth_entry(), data=entry_data)
                return self.async_create_entry(title=self._name, data=entry_data)
        return self.async_show_form(step_id="pair", errors=errors, description_placeholders={"name": self._name},
                                    data_schema=vol.Schema({vol.Required("code"): str}))

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        try:
            await self._connect(entry_data[CONF_HOST], entry_data[CONF_PORT])
        except VisetvError:
            return self.async_abort(reason="cannot_connect")
        return await self.async_step_pair()
