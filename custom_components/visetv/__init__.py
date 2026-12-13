"""Vise TV – Streaming-Linux für den Raspberry Pi 4 – in Home Assistant steuern."""

from __future__ import annotations

import json
import logging
import os

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import VisetvAuthError, VisetvClient, VisetvError
from .const import CARD_URL, CONF_FINGERPRINT, CONF_TOKEN, DOMAIN
from .hub import VisetvHub

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.MEDIA_PLAYER, Platform.REMOTE, Platform.SELECT, Platform.SWITCH, Platform.UPDATE,
             Platform.BUTTON, Platform.SENSOR, Platform.BINARY_SENSOR]
FRONTEND = os.path.join(os.path.dirname(__file__), "frontend")

type VisetvConfigEntry = ConfigEntry[VisetvHub]


def _version() -> str:
    with open(os.path.join(os.path.dirname(__file__), "manifest.json")) as f:
        return json.load(f)["version"]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Dashboard-Karte custom:visetv-card bereitstellen (einmal, für alle Fernseher)."""
    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    version = await hass.async_add_executor_job(_version)
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, FRONTEND, cache_headers=False)])
    add_extra_js_url(hass, f"{CARD_URL}/visetv-card.js?v={version}")
    add_extra_js_url(hass, f"{CARD_URL}/visetv-remote.js?v={version}")  # Fernbedienungs-Karte + Kachel-Steuerkreuz
    # Eigener Eintrag „Vise TV“ in der Seitenleiste: Fernbedienung zum Anklicken, ohne Dashboard einzurichten
    from homeassistant.components import panel_custom

    if "visetv" not in hass.data.get("frontend_panels", {}):
        await panel_custom.async_register_panel(
            hass, webcomponent_name="visetv-panel", frontend_url_path="visetv", sidebar_title="Vise TV",
            sidebar_icon="mdi:remote-tv", module_url=f"{CARD_URL}/visetv-panel.js?v={version}",
            embed_iframe=False, require_admin=False)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: VisetvConfigEntry) -> bool:
    client = VisetvClient(async_get_clientsession(hass), entry.data[CONF_HOST], entry.data[CONF_PORT],
                          entry.data[CONF_TOKEN], entry.data[CONF_FINGERPRINT])
    try:
        info = await client.info()
        hub = VisetvHub(hass, client, info)
        await hub.async_start(entry)
    except VisetvAuthError as err:
        raise ConfigEntryAuthFailed(str(err)) from err
    except VisetvError as err:
        raise ConfigEntryNotReady(str(err)) from err
    entry.runtime_data = hub
    entry.async_on_unload(hub.async_stop)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: VisetvConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Gerät entfernt: Schlüssel am Fernseher zurückgeben (wenn er gerade erreichbar ist)."""
    client = VisetvClient(async_get_clientsession(hass), entry.data[CONF_HOST], entry.data[CONF_PORT],
                          entry.data[CONF_TOKEN], entry.data[CONF_FINGERPRINT])
    try:
        await client.unpair()
    except VisetvError:
        _LOGGER.info("Vise TV nicht erreichbar – Kopplung bitte am Fernseher entfernen")
