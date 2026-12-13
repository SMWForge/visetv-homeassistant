"""Verbindung zu einem Fernseher: Zustand per WebSocket, Befehle per HTTPS, Wiederverbinden mit wachsender Pause."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError

from .api import VisetvAuthError, VisetvClient, VisetvError

_LOGGER = logging.getLogger(__name__)


class VisetvHub:
    def __init__(self, hass: HomeAssistant, client: VisetvClient, info: dict) -> None:
        self.hass, self.client, self.info = hass, client, info
        self.state: dict[str, Any] = {}
        self.connected = False
        self._listeners: list[Callable[[], None]] = []
        self._task: asyncio.Task | None = None
        self.auth_failed = False
        self._was_up = False

    @property
    def device_id(self) -> str:
        return self.info["id"]

    @callback
    def add_listener(self, fn: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(fn)
        return lambda: self._listeners.remove(fn)

    @callback
    def _notify(self) -> None:
        for fn in list(self._listeners):
            fn()

    async def async_start(self, entry) -> None:
        self.state = await self.client.state()  # erster Zustand sofort; Fehler → Setup wird wiederholt
        self.connected = True
        self._task = entry.async_create_background_task(self.hass, self._run(entry), "visetv-ws")

    async def async_stop(self) -> None:
        if self._task:
            self._task.cancel()

    async def _run(self, entry) -> None:
        delay = 2
        while True:
            try:
                await self.client.listen(self._on_state, self._on_connect)
            except VisetvAuthError:
                _LOGGER.warning("Vise TV %s: Kopplung ungültig – bitte neu koppeln", self.client.host)
                self.auth_failed = True
                self._on_connect(False)
                entry.async_start_reauth(self.hass)
                return
            except VisetvError as err:
                _LOGGER.debug("Vise TV %s getrennt: %s", self.client.host, err)
            except asyncio.CancelledError:
                raise
            if self._was_up:  # stand die Verbindung, gleich wieder kurz warten
                self._was_up, delay = False, 2
            await asyncio.sleep(delay)
            delay = min(delay * 2, 60)

    @callback
    def _on_connect(self, up: bool) -> None:
        if up:
            self._was_up = True
        if self.connected != up:
            self.connected = up
            self._notify()

    @callback
    def _on_state(self, state: dict) -> None:
        self.state = state
        self._notify()

    async def command(self, cmd: str, **args: Any) -> Any:
        try:
            return await self.client.command(cmd, **args)
        except VisetvAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except VisetvError as err:
            raise HomeAssistantError(f"Vise TV: {err}") from err
