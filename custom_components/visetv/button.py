"""Neu starten (Oberfläche oder Gerät), nach Updates suchen."""

from __future__ import annotations

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import VisetvEntity

BUTTONS = [("neustart_oberflaeche", "neustart", {"was": "oberflaeche"}, ButtonDeviceClass.RESTART),
           ("neustart_geraet", "neustart", {"was": "geraet"}, ButtonDeviceClass.RESTART),
           ("update_pruefen", "update.pruefen", {}, None)]


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities(VisetvButton(entry.runtime_data, *b) for b in BUTTONS)


class VisetvButton(VisetvEntity, ButtonEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, hub, key, cmd, args, dc) -> None:
        super().__init__(hub, key)
        self._attr_translation_key = key
        self._attr_device_class = dc
        self._cmd, self._args = cmd, args

    async def async_press(self) -> None:
        await self.hub.command(self._cmd, **self._args)
