"""Vise-TV-Update (A/B mit Rücksprung): angebotene Version, Was ist neu, Installieren."""

from __future__ import annotations

from typing import Any

from homeassistant.components.update import UpdateDeviceClass, UpdateEntity, UpdateEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import VisetvEntity


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([VisetvUpdate(entry.runtime_data)])


class VisetvUpdate(VisetvEntity, UpdateEntity):
    _attr_translation_key = "system"
    _attr_device_class = UpdateDeviceClass.FIRMWARE
    _attr_supported_features = UpdateEntityFeature.INSTALL | UpdateEntityFeature.RELEASE_NOTES
    _attr_release_url = "https://visetv.smwforge.de"

    def __init__(self, hub) -> None:
        super().__init__(hub, "update")

    @property
    def u(self) -> dict:
        return self.st.get("update") or {}

    @property
    def installed_version(self) -> str | None:
        return self.u.get("installiert") or self.st.get("version")

    @property
    def latest_version(self) -> str | None:
        return self.u.get("verfuegbar") or self.installed_version

    @property
    def in_progress(self) -> bool:
        return bool(self.u.get("laeuft"))

    @property
    def release_summary(self) -> str | None:
        notes = self.u.get("notizen") or []
        return "\n".join("- " + n for n in notes)[:255] or None

    async def async_release_notes(self) -> str | None:
        return "\n".join("- " + n for n in self.u.get("notizen") or []) or None

    async def async_install(self, version: str | None, backup: bool, **kwargs: Any) -> None:
        await self.hub.command("update.installieren")

    async def async_update(self) -> None:
        await self.hub.command("update.pruefen")
