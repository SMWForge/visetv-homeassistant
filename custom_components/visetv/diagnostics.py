"""Diagnose-Download (ohne Schlüssel)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .const import CONF_TOKEN


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry) -> dict[str, Any]:
    hub = entry.runtime_data
    return {"entry": async_redact_data(dict(entry.data), {CONF_TOKEN}), "info": hub.info,
            "connected": hub.connected, "state": hub.state}
