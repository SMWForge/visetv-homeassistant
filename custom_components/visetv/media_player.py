"""Mediaplayer: was läuft, Steuerung, Lautstärke, Seite als Quelle, Bildschirm ein/aus per HDMI-CEC."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import voluptuous as vol

from homeassistant.components.media_player import (MediaPlayerDeviceClass, MediaPlayerEntity,
                                                   MediaPlayerEntityFeature, MediaPlayerState, MediaType)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv, entity_platform
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import SOURCES
from .entity import VisetvEntity

F = MediaPlayerEntityFeature
PAGES = list(SOURCES.values())


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([VisetvPlayer(entry.runtime_data)])
    p = entity_platform.async_get_current_platform()
    p.async_register_entity_service("taste", {vol.Required("taste"): cv.string}, "async_taste")
    p.async_register_entity_service("seite", {vol.Required("seite"): vol.In(PAGES)}, "async_seite")
    p.async_register_entity_service("hinweis", {vol.Required("text"): cv.string}, "async_hinweis")
    p.async_register_entity_service("claude_fragen", {vol.Required("frage"): cv.string}, "async_claude")
    p.async_register_entity_service("jellyfin_abspielen", {vol.Optional("suche"): cv.string,
                                                           vol.Optional("item_id"): cv.string,
                                                           vol.Optional("von_vorn", default=False): cv.boolean},
                                    "async_jellyfin")
    p.async_register_entity_service("youtube_abspielen", {vol.Optional("suche"): cv.string,
                                                          vol.Optional("url"): cv.string}, "async_youtube")
    p.async_register_entity_service("weiterschauen", {}, "async_weiterschauen")


class VisetvPlayer(VisetvEntity, MediaPlayerEntity):
    _attr_name = None
    _attr_device_class = MediaPlayerDeviceClass.TV
    _attr_source_list = list(SOURCES)
    _attr_media_content_type = MediaType.VIDEO
    _attr_supported_features = (F.PLAY | F.PAUSE | F.STOP | F.NEXT_TRACK | F.VOLUME_SET | F.VOLUME_MUTE
                                | F.VOLUME_STEP | F.SELECT_SOURCE | F.TURN_ON | F.TURN_OFF | F.PLAY_MEDIA)

    def __init__(self, hub) -> None:
        super().__init__(hub, "player")
        self._pos_key: Any = None
        self._pos_at: datetime | None = None

    @property
    def w(self) -> dict:
        return self.st.get("wiedergabe") or {}

    @property
    def state(self) -> MediaPlayerState:
        if self.st.get("bildschirm") is False:
            return MediaPlayerState.OFF
        if self.w.get("läuft"):
            return MediaPlayerState.PAUSED if self.w.get("pausiert") else MediaPlayerState.PLAYING
        return MediaPlayerState.IDLE

    @property
    def media_title(self) -> str | None:
        return self.w.get("titel") or None

    @property
    def app_name(self) -> str | None:
        return self.w.get("quelle") or None

    @property
    def source(self) -> str | None:
        return self.w.get("quelle") if self.w.get("läuft") else None

    @property
    def media_duration(self) -> float | None:
        return self.w.get("dauer")

    @property
    def media_position(self) -> float | None:
        return self.w.get("position")

    @property
    def media_position_updated_at(self) -> datetime | None:
        pos = self.w.get("position")
        if pos != self._pos_key:
            self._pos_key, self._pos_at = pos, dt_util.utcnow()
        return self._pos_at if pos is not None else None

    @property
    def volume_level(self) -> float | None:
        v = self.st.get("lautstaerke")
        return None if v is None else v / 100

    @property
    def is_volume_muted(self) -> bool | None:
        return self.st.get("stumm")

    @property
    def extra_state_attributes(self) -> dict:
        return {"thema": self.st.get("thema") or {}, "version": self.st.get("version"),
                "profil": self.st.get("profil"), "geraet": self.hub.device_id}

    async def async_media_play(self) -> None:
        await self.hub.command("pause", an=False)

    async def async_media_pause(self) -> None:
        await self.hub.command("pause", an=True)

    async def async_media_stop(self) -> None:
        await self.hub.command("stopp")

    async def async_media_next_track(self) -> None:
        await self.hub.command("taste", taste="next")

    async def async_set_volume_level(self, volume: float) -> None:
        await self.hub.command("lautstaerke", wert=round(volume * 100))

    async def async_volume_up(self) -> None:
        await self.hub.command("taste", taste="volup")

    async def async_volume_down(self) -> None:
        await self.hub.command("taste", taste="voldown")

    async def async_mute_volume(self, mute: bool) -> None:
        await self.hub.command("stumm", an=mute)

    async def async_select_source(self, source: str) -> None:
        await self.hub.command("seite", seite=SOURCES[source])

    async def async_turn_on(self) -> None:
        await self.hub.command("bildschirm", on=True)

    async def async_turn_off(self) -> None:
        await self.hub.command("stopp")
        await self.hub.command("bildschirm", on=False)

    async def async_play_media(self, media_type: str, media_id: str, **kwargs: Any) -> None:
        """media_id: YouTube-Adresse, „jellyfin:<id>“ oder „youtube:<suche>“."""
        if media_id.startswith("jellyfin:"):
            await self.hub.command("jellyfin.abspielen", id=media_id[9:])
        elif "youtube.com/watch" in media_id or "youtu.be/" in media_id:
            await self.hub.command("youtube.abspielen", url=media_id, titel="")
        elif media_id.startswith("youtube:"):
            await self.async_youtube(suche=media_id[8:])
        else:
            raise HomeAssistantError("Unterstützt: YouTube-Adresse, jellyfin:<id>, youtube:<suche>")

    # --- eigene Aktionen ---
    async def async_taste(self, taste: str) -> None:
        await self.hub.command("taste", taste=taste)

    async def async_seite(self, seite: str) -> None:
        await self.hub.command("seite", seite=seite)

    async def async_hinweis(self, text: str) -> None:
        await self.hub.command("hinweis", text=text)

    async def async_claude(self, frage: str) -> None:
        await self.hub.command("claude.fragen", frage=frage)

    async def async_weiterschauen(self) -> None:
        await self.hub.command("weiterschauen")

    async def async_jellyfin(self, suche: str | None = None, item_id: str | None = None, von_vorn: bool = False) -> None:
        if not item_id:
            hits = await self.hub.command("jellyfin.suchen", q=suche or "", limit=1)
            if not hits:
                raise HomeAssistantError(f"Jellyfin: nichts gefunden für „{suche}“")
            item_id = hits[0]["id"]
        await self.hub.command("jellyfin.abspielen", id=item_id, von_vorn=von_vorn)

    async def async_youtube(self, suche: str | None = None, url: str | None = None) -> None:
        titel = ""
        if not url:
            hits = await self.hub.command("youtube.suchen", q=suche or "", limit=1)
            if not hits:
                raise HomeAssistantError(f"YouTube: nichts gefunden für „{suche}“")
            url, titel = hits[0].get("url", ""), hits[0].get("title", "")
        await self.hub.command("youtube.abspielen", url=url, titel=titel)
