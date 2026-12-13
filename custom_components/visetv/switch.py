"""Bildschirm (Fernseher) per HDMI-CEC ein/aus, ohne die Wiedergabe anzufassen."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import VisetvEntity


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([VisetvScreen(entry.runtime_data)])


class VisetvScreen(VisetvEntity, SwitchEntity):
    _attr_translation_key = "bildschirm"

    def __init__(self, hub) -> None:
        super().__init__(hub, "bildschirm")

    @property
    def is_on(self) -> bool:
        return self.st.get("bildschirm") is not False

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.hub.command("bildschirm", on=True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.hub.command("bildschirm", on=False)
