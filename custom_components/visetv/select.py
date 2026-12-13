"""Profil umschalten."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import VisetvEntity


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([VisetvProfile(entry.runtime_data)])


class VisetvProfile(VisetvEntity, SelectEntity):
    _attr_translation_key = "profil"

    def __init__(self, hub) -> None:
        super().__init__(hub, "profil")

    @property
    def options(self) -> list[str]:
        return [p["name"] for p in self.st.get("profile") or []] or ["–"]

    @property
    def current_option(self) -> str | None:
        return next((p["name"] for p in self.st.get("profile") or [] if p["id"] == self.st.get("profil")), None)

    async def async_select_option(self, option: str) -> None:
        pid = next((p["id"] for p in self.st.get("profile") or [] if p["name"] == option), None)
        if pid:
            await self.hub.command("profil", id=pid)
