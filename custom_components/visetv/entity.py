"""Gemeinsame Basis: ein Gerät pro Fernseher, verfügbar solange die Verbindung steht."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN, MANUFACTURER
from .hub import VisetvHub


class VisetvEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, hub: VisetvHub, key: str) -> None:
        self.hub = hub
        self._attr_unique_id = f"{hub.device_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, hub.device_id)},
            name=f"Vise TV {hub.info.get('name', '')}".strip(),
            manufacturer=MANUFACTURER,
            model=hub.info.get("model", "Raspberry Pi 4"),
            sw_version=(hub.state or {}).get("version") or hub.info.get("version"),
            configuration_url="homeassistant://visetv",  # „Besuchen“ öffnet die Fernbedienung
        )

    @property
    def available(self) -> bool:
        return self.hub.connected

    @property
    def st(self) -> dict:
        return self.hub.state or {}

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.hub.add_listener(self.async_write_ha_state))
