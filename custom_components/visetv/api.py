"""Client für die Vise-TV-Schnittstelle (visetv-api auf dem Fernseher, Port 8787).

Ohne Home-Assistant-Abhängigkeit: braucht nur aiohttp. HTTPS mit selbstsigniertem Zertifikat des Fernsehers,
dessen SHA-256-Fingerabdruck beim Koppeln gemerkt und danach bei jeder Verbindung geprüft wird."""

from __future__ import annotations

import asyncio
import hashlib
import itertools
import json
import logging
import ssl
from collections.abc import Awaitable, Callable
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)
DEFAULT_PORT = 8787


class VisetvError(Exception):
    """Fernseher nicht erreichbar oder Befehl abgelehnt."""


class VisetvAuthError(VisetvError):
    """Schlüssel ungültig (am Fernseher entfernt) oder Home Assistant dort abgeschaltet."""


class VisetvPairError(VisetvError):
    """Kopplung fehlgeschlagen: falscher Code, abgelaufen oder gesperrt."""


async def fetch_fingerprint(host: str, port: int = DEFAULT_PORT, timeout: float = 10) -> str:
    """SHA-256 des Zertifikats, das der Fernseher vorzeigt (für die Kopplung)."""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)  # ohne Zertifikatsspeicher laden (blockiert sonst die Ereignisschleife)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        _reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port, ssl=ctx), timeout)
    except (OSError, asyncio.TimeoutError) as err:
        raise VisetvError(f"{host}:{port} nicht erreichbar: {err}") from err
    der = writer.get_extra_info("ssl_object").getpeercert(binary_form=True)
    writer.close()
    try:
        await writer.wait_closed()
    except (OSError, ssl.SSLError):
        pass
    return hashlib.sha256(der).hexdigest()


class VisetvClient:
    def __init__(self, session: aiohttp.ClientSession, host: str, port: int = DEFAULT_PORT,
                 token: str | None = None, fingerprint: str | None = None, tls: bool = True) -> None:
        self._session = session
        self.host, self.port, self.token, self.fingerprint, self.tls = host, port, token, fingerprint, tls
        self._ids = itertools.count(1)

    @property
    def base(self) -> str:
        host = f"[{self.host}]" if ":" in self.host else self.host
        return f"{'https' if self.tls else 'http'}://{host}:{self.port}"

    def _ssl(self):
        if not self.tls:
            return None
        if self.fingerprint:
            return aiohttp.Fingerprint(bytes.fromhex(self.fingerprint))
        return False  # nur vor der Kopplung: Zertifikat wird danach festgehalten

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}

    async def _request(self, method: str, path: str, body: dict | None = None) -> Any:
        try:
            async with self._session.request(method, self.base + path, json=body, headers=self._headers(),
                                             ssl=self._ssl(), timeout=aiohttp.ClientTimeout(total=30)) as resp:
                try:
                    data = await resp.json(content_type=None)
                except (ValueError, aiohttp.ContentTypeError):
                    data = {}
                if resp.status >= 400:
                    err = (data or {}).get("error", f"HTTP {resp.status}")
                    if path.startswith("/api/pair/") and resp.status not in (401, 403):
                        raise VisetvPairError(err)
                    if resp.status in (401, 403):
                        raise VisetvAuthError(err)
                    raise VisetvError(err)
                return data
        except aiohttp.ServerFingerprintMismatch as err:
            raise VisetvAuthError("Zertifikat des Fernsehers hat sich geändert – bitte neu koppeln") from err
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise VisetvError(f"{self.host} nicht erreichbar: {err}") from err

    async def info(self) -> dict:
        return await self._request("GET", "/api/info")

    async def pair_start(self) -> dict:
        return await self._request("POST", "/api/pair/start", {})

    async def pair_finish(self, code: str, name: str) -> dict:
        data = await self._request("POST", "/api/pair/finish", {"code": code, "name": name})
        self.token = data["token"]
        return data

    async def unpair(self) -> None:
        await self._request("DELETE", "/api/pair")

    async def state(self) -> dict:
        return await self._request("GET", "/api/state")

    async def command(self, cmd: str, **args: Any) -> Any:
        data = await self._request("POST", "/api/command", dict(args, cmd=cmd))
        return (data or {}).get("data")

    async def listen(self, on_state: Callable[[dict], Awaitable[None] | None],
                     on_connect: Callable[[bool], None] | None = None) -> None:
        """Zustand per WebSocket empfangen, bis die Verbindung abbricht (dann VisetvError)."""
        try:
            async with self._session.ws_connect(self.base + "/api/ws", headers=self._headers(), ssl=self._ssl(),
                                                heartbeat=30) as ws:
                if on_connect:
                    on_connect(True)
                async for msg in ws:
                    if msg.type != aiohttp.WSMsgType.TEXT:
                        continue
                    try:
                        data = json.loads(msg.data)
                    except ValueError:
                        continue
                    if data.get("event") == "zustand":
                        r = on_state(data["data"])
                        if asyncio.iscoroutine(r):
                            await r
        except aiohttp.WSServerHandshakeError as err:
            if err.status in (401, 403):
                raise VisetvAuthError("nicht berechtigt") from err
            raise VisetvError(str(err)) from err
        except aiohttp.ServerFingerprintMismatch as err:
            raise VisetvAuthError("Zertifikat des Fernsehers hat sich geändert") from err
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise VisetvError(str(err)) from err
        finally:
            if on_connect:
                on_connect(False)
        raise VisetvError("Verbindung beendet")
