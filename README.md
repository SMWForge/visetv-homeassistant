# Vise TV für Home Assistant

Steuert [Vise TV](https://visetv.smwforge.de) – das Streaming-Linux für den Raspberry Pi 4 – aus Home Assistant:
Wiedergabe, Fernbedienung, Seiten, Lautstärke, Profil, Bildschirm (HDMI-CEC) und Updates. Dazu eine eigene
Dashboard-Karte im Vise-TV-Look mit der Fernbedienung als Zeichnung.

![Vise-TV-Karte in Home Assistant](docs/karte.png)

**Voraussetzung:** Vise TV 0.4 oder neuer. Am Fernseher unter Einstellungen › System muss „Home Assistant“ an sein
(Standard).

## Installieren über HACS

1. In Home Assistant **HACS** öffnen → oben rechts **⋮** → **Benutzerdefinierte Repositories**.
2. Repository `https://github.com/SMWForge/visetv-homeassistant`, Typ **Integration**, hinzufügen.
3. „Vise TV“ suchen, **Herunterladen**, danach Home Assistant **neu starten**.

Oder direkt: [![In HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=SMWForge&repository=visetv-homeassistant&category=integration)

Ohne HACS: den Ordner `custom_components/visetv` nach `config/custom_components/` kopieren und neu starten.

## Einrichten

Home Assistant findet den Fernseher im Netz von selbst (Zeroconf) und zeigt ihn unter
**Einstellungen › Geräte & Dienste › Entdeckt**. Sonst: **Integration hinzufügen › Vise TV** und die Adresse des
Fernsehers eingeben (Vise TV › Einstellungen › Netzwerk).

Beim Koppeln zeigt der Fernseher groß einen **vierstelligen Code** (2 Minuten gültig) – den in Home Assistant
eingeben. Danach hat dieser Home-Assistant-Server einen eigenen Schlüssel. Entfernen lässt er sich am Fernseher
(Einstellungen › System › Home Assistant, Menü-Taste) oder indem man das Gerät in Home Assistant löscht.

Die Verbindung läuft verschlüsselt (HTTPS/WebSocket, Port 8787); das Zertifikat des Fernsehers wird beim Koppeln
festgehalten und danach jedes Mal geprüft.

### Wird nicht gefunden?

Home Assistant sucht den Fernseher auf drei Wegen (Zeroconf, DHCP-Name `visetv`, UPnP). Erscheint er trotzdem nicht:

1. **Version am Fernseher:** Einstellungen › System › Vise TV muss **0.4.0 oder neuer** zeigen (Updates: Einstellungen › System › Updates).
2. **Schalter:** Einstellungen › System › Home Assistant muss an sein.
3. **Gleiches Netz:** Home Assistant und Fernseher im selben Netz/VLAN. Läuft Home Assistant in Docker, braucht der
   Container `network_mode: host`, sonst sieht er keine Geräte im Netz.
4. **Von Hand:** Integration hinzufügen › Vise TV, Adresse `visetv.local` oder die IP aus Einstellungen › Netzwerk.

Findet Home Assistant den Fernseher, aber die Schnittstelle antwortet nicht, steht das beim Bestätigen dabei.

## Was es gibt

| Entität | Was sie kann |
|---|---|
| Mediaplayer | was läuft, Abspielen/Pause/Stopp/nächste Folge, Lautstärke, Seite als Quelle, Ein/Aus per CEC |
| Fernbedienung | `remote.send_command` mit jeder Taste |
| Profil | aktives Profil umschalten |
| Bildschirm | Fernseher per CEC an/aus, Wiedergabe bleibt |
| Update | angebotene Version, Was ist neu, Installieren (A/B mit Rücksprung) |
| Knöpfe | Oberfläche/Gerät neu starten, nach Updates suchen |
| Temperatur, Verbunden, Signage aktiv | Diagnose |

**Tasten** für `remote.send_command` und `visetv.taste`: `ok`, `back`, `home`, `menu`, `up`, `down`, `left`,
`right`, `play`, `pause`, `playpause`, `stop`, `rewind`, `forward`, `next`, `youtube`, `jellyfin`, `files`,
`apps`, `settings`, `voice` – oder eine Taste der Fernbedienungs-Zeichnung (`red`, `green`, `yellow`, `blue`,
`n0`–`n9`, `power`, `volup` …). Dann gilt ihre Belegung aus Vise TV (Einstellungen › Fernbedienung).

### Aktionen

| Aktion | Felder |
|---|---|
| `visetv.taste` | `taste` |
| `visetv.seite` | `seite`: home, jellyfin, youtube, files, apps, settings |
| `visetv.hinweis` | `text` – kurz über dem Bild |
| `visetv.claude_fragen` | `frage` – Antwort erscheint am Fernseher |
| `visetv.jellyfin_abspielen` | `suche` oder `item_id`, `von_vorn` |
| `visetv.youtube_abspielen` | `suche` oder `url` |
| `visetv.weiterschauen` | – |

`media_player.play_media` nimmt eine YouTube-Adresse, `jellyfin:<id>` oder `youtube:<suche>`.

```yaml
# Beispiel: Klingel unterbricht den Film
- alias: Klingel auf dem Fernseher
  triggers:
    - trigger: state
      entity_id: binary_sensor.tuerklingel
      to: "on"
  actions:
    - action: media_player.media_pause
      target: { entity_id: media_player.vise_tv_wohnzimmer }
    - action: visetv.hinweis
      target: { entity_id: media_player.vise_tv_wohnzimmer }
      data: { text: "Es hat geklingelt" }
```

## Fernbedienung in der Seitenleiste

Nach dem Einrichten steht links in der Seitenleiste **Vise TV**: alle Fernseher mit großer Fernbedienung zum
Anklicken, Wiedergabe, Lautstärke und Apps – ohne Dashboard einzurichten. Auch „Besuchen“ auf der Geräteseite
öffnet sie. Jede Taste geht sofort an den Fernseher, wie auf der echten Fernbedienung.

## Fernbedienung als Karte oder Kachel – in jedes Dashboard

**Eigene Karte:** Dashboard bearbeiten › *Karte hinzufügen* › „Vise TV Fernbedienung“. Im Editor wählst du Fernseher, Größe und Farbe:

| Größe | Inhalt |
|---|---|
| Kompakt (Standard) | Ein/Aus, Home, Menü, Info, Steuerkreuz, Lautstärke, Wiedergabe, Farbtasten |
| Klein | nur Steuerkreuz mit Zurück, Home, Menü, Ein/Aus |
| Ganz | die komplette Fernbedienung als Zeichnung |

```yaml
type: custom:visetv-remote-card
entity: media_player.vise_tv_wohnzimmer
layout: kompakt        # kompakt | steuerkreuz | voll
farbe: ha              # ha (Thema von Home Assistant) | fernseher (Akzentfarbe vom Fernseher)
```

**Als Zusatz zur normalen Kachel:** Kachel-Karte des Fernsehers (Media-Player oder „… Remote“) bearbeiten › *Funktionen* › *Funktion hinzufügen* › „Vise TV Steuerkreuz“. Die Kachel bekommt dann eine Tastenreihe ◀ ▲ OK ▼ ▶ (bei breiter Kachel auch Zurück und Home).

```yaml
type: tile
entity: media_player.vise_tv_wohnzimmer
features:
  - type: custom:visetv-remote-feature
```

Pfeile und Lautstärke wiederholen, solange man den Knopf gedrückt hält.

## Dashboard-Karte

Die Karte wird mit der Integration geladen. Im Dashboard **Karte hinzufügen › Vise TV** oder per YAML:

```yaml
type: custom:visetv-card
entity: media_player.vise_tv_wohnzimmer
```

Sie übernimmt die Farben vom Fernseher – auch ein Firmen-Thema. Ein Druck auf eine Taste der Zeichnung wirkt wie
auf der echten Fernbedienung.

## Schriften

Chakra Petch und IBM Plex liegen unter der SIL Open Font License bei (`frontend/fonts`).

## Lizenz

© 2026 SMW FORGE, alle Rechte vorbehalten. Installieren und Benutzen in der eigenen Home-Assistant-Installation ist
erlaubt; Verändern, Weiterentwickeln, Kopieren oder Weitergeben nicht. Einzelheiten in [LICENSE](LICENSE).
Ausgenommen sind die Schriften (SIL Open Font License).
