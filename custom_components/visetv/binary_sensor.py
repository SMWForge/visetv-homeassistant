"""Signage aktiv (wird vom Firmen-Portal gesteuert, daher nur Anzeige) und Verbindung zum Fernseher."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import VisetvEntity


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    hub = entry.runtime_data
    async_add_entities([VisetvSignage(hub), VisetvConnected(hub)])


class VisetvSignage(VisetvEntity, BinarySensorEntity):
    _attr_translation_key = "signage"

    def __init__(self, hub) -> None:
        super().__init__(hub, "signage")

    @property
    def is_on(self) -> bool:
        return bool((self.st.get("signage") or {}).get("aktiv"))

    @property
    def entity_registry_enabled_default(self) -> bool:
        return bool((self.hub.state.get("signage") or {}).get("eingerichtet"))


class VisetvConnected(VisetvEntity, BinarySensorEntity):
    _attr_translation_key = "verbunden"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, hub) -> None:
        super().__init__(hub, "verbunden")

    @property
    def available(self) -> bool:
        return True

    @property
    def is_on(self) -> bool:
        return self.hub.connected
