"""Fernbedienung: jede Taste per remote.send_command (Aktionen wie ok/back/home oder Tasten der Zeichnung wie red)."""

from __future__ import annotations

import asyncio
from collections.abc import Iterable
from typing import Any

from homeassistant.components.remote import ATTR_DELAY_SECS, ATTR_NUM_REPEATS, RemoteEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import VisetvEntity


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([VisetvRemote(entry.runtime_data)])


class VisetvRemote(VisetvEntity, RemoteEntity):
    _attr_translation_key = "fernbedienung"

    def __init__(self, hub) -> None:
        super().__init__(hub, "remote")

    @property
    def is_on(self) -> bool:
        return self.st.get("bildschirm") is not False

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.hub.command("bildschirm", on=True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.hub.command("bildschirm", on=False)

    async def async_send_command(self, command: Iterable[str], **kwargs: Any) -> None:
        repeats, delay = kwargs.get(ATTR_NUM_REPEATS, 1), kwargs.get(ATTR_DELAY_SECS, 0.4)
        for i in range(repeats):
            for n, c in enumerate(command):
                if i or n:
                    await asyncio.sleep(delay)
                await self.hub.command("taste", taste=c)
