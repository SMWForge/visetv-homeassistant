// Vise TV – Fernbedienung für jedes Dashboard:
//   custom:visetv-remote-card     eigene Karte (kompakt, nur Steuerkreuz oder ganze Zeichnung), Editor per Klick
//   custom:visetv-remote-feature  Steuerkreuz als Zusatz („Funktion“) für die normale Kachel-Karte des Fernsehers
// Jeder Druck geht per visetv.taste an den Fernseher; Pfeile und Lautstärke wiederholen beim Gedrückthalten.
import { REMOTE_SVG } from "./remote-svg.js";

const I = {  // Symbole (24er-Raster, Linien)
  up: "M6 15l6-6 6 6", down: "M6 9l6 6 6-6", left: "M15 6l-6 6 6 6", right: "M9 6l6 6-6 6",
  back: "M9 14L4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3", home: "M4 11l8-7 8 7v9h-5v-6H9v6H4z",
  menu: "M4 7h16M4 12h16M4 17h16", power: "M12 3v9M6.3 6.3a8 8 0 1 0 11.4 0", info: "M12 11v6M12 7.5v.5M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z",
  volup: "M4 9v6h4l5 4V5L8 9zM17 9v6M14 12h6", voldown: "M4 9v6h4l5 4V5L8 9zM15 12h6", mute: "M4 9v6h4l5 4V5L8 9zM16 9l5 6M21 9l-5 6",
  rewind: "M11 6L4 12l7 6zM20 6l-7 6 7 6z", forward: "M13 6l7 6-7 6zM4 6l7 6-7 6z", play: "M7 5l12 7-12 7z",
  pause: "M8 5v14M16 5v14", stop: "M6 6h12v12H6z",
};
const REPEAT = new Set(["up", "down", "left", "right", "volup", "voldown"]);
const LABEL = { up: "Hoch", down: "Runter", left: "Links", right: "Rechts", ok: "OK", back: "Zurück", home: "Home", menu: "Menü",
  power: "Ein/Aus", info: "Info", volup: "Lauter", voldown: "Leiser", mute: "Stumm", rewind: "Zurückspulen", forward: "Vorspulen",
  play: "Wiedergabe", pause: "Pause", stop: "Stopp", red: "Rot", green: "Grün", yellow: "Gelb", blue: "Blau" };
const svg = (k) => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${I[k]}"/></svg>`;
const btn = (k, cls = "") => `<button class="k ${cls}" data-k="${k}" aria-label="${LABEL[k] || k}" title="${LABEL[k] || k}">${I[k] ? svg(k) : LABEL[k]}</button>`;

const findTv = (hass) => Object.keys(hass.states).find((k) => k.startsWith("media_player.") && hass.states[k].attributes.geraet);

// Tasten senden; gedrückt halten wiederholt (Pfeile, Lautstärke)
function wire(root, getHass, getEntity) {
  let timer = null, first = null;
  const send = (k) => {
    const hass = getHass(), entity = getEntity();
    if (!hass || !entity) return;
    (entity.startsWith("remote.")
      ? hass.callService("remote", "send_command", { command: k }, { entity_id: entity })
      : hass.callService("visetv", "taste", { taste: k }, { entity_id: entity })).catch(() => {});
    root.dispatchEvent(new CustomEvent("haptic", { detail: "light", bubbles: true, composed: true }));
  };
  const stop = () => { clearTimeout(first); clearInterval(timer); timer = first = null; };
  root.addEventListener("pointerdown", (e) => {
    const b = e.target.closest("[data-k]");
    if (!b || e.button > 0) return;
    e.preventDefault();
    const k = b.dataset.k;
    b.classList.add("hit");
    send(k);
    if (REPEAT.has(k)) first = setTimeout(() => (timer = setInterval(() => send(k), 220)), 450);
  });
  for (const ev of ["pointerup", "pointerleave", "pointercancel"])
    root.addEventListener(ev, (e) => { stop(); root.querySelectorAll(".hit").forEach((b) => b.classList.remove("hit")); });
  root.addEventListener("keydown", (e) => {  // Tastatur: Enter/Leertaste auf einem Knopf
    const b = e.target.closest && e.target.closest("[data-k]");
    if (b && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); send(b.dataset.k); }
  });
}

const KEY_CSS = `
.k{all:unset;box-sizing:border-box;display:grid;place-items:center;cursor:pointer;min-width:44px;min-height:44px;border-radius:12px;
  background:color-mix(in srgb,var(--vt-ac) 12%,transparent);color:var(--primary-text-color);font:600 15px var(--paper-font-body1_-_font-family,sans-serif);
  -webkit-tap-highlight-color:transparent;touch-action:manipulation;user-select:none;transition:background .12s,transform .08s}
.k:hover{background:color-mix(in srgb,var(--vt-ac) 22%,transparent)}
.k:focus-visible{outline:2px solid var(--vt-ac);outline-offset:2px}
.k.hit{background:var(--vt-ac);color:var(--text-primary-color,#fff);transform:scale(.96)}
.k svg{width:24px;height:24px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.k.c{border-radius:6px;min-height:28px}
`;

// ---------------- Karte ----------------
const CARD_CSS = `
:host{display:block;--vt-ac:var(--primary-color)}
ha-card{padding:16px;box-sizing:border-box;height:100%;display:flex;flex-direction:column;gap:12px}
.hd{display:flex;align-items:center;gap:10px;min-height:24px}
.dot{width:10px;height:10px;border-radius:50%;background:var(--disabled-text-color)}
.on .dot{background:var(--vt-ac)}
.hd b{font:500 16px var(--paper-font-body1_-_font-family,sans-serif);flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.hd span{color:var(--secondary-text-color);font-size:13px}
.na{color:var(--secondary-text-color);font-size:14px}
.row{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
.pad{position:relative;width:min(100%,240px);aspect-ratio:1;margin:0 auto;border-radius:50%;
  background:color-mix(in srgb,var(--vt-ac) 8%,transparent)}
.pad .k{position:absolute;width:33%;height:33%;border-radius:50%;background:none}
.pad .k:hover{background:color-mix(in srgb,var(--vt-ac) 18%,transparent)}
.pad .k.hit{background:var(--vt-ac)}
.pad [data-k=up]{left:33.5%;top:0}.pad [data-k=down]{left:33.5%;bottom:0}.pad [data-k=left]{left:0;top:33.5%}.pad [data-k=right]{right:0;top:33.5%}
.pad [data-k=ok]{left:28%;top:28%;width:44%;height:44%;background:color-mix(in srgb,var(--vt-ac) 22%,transparent);font-size:18px;font-weight:700}
.colors .k{min-height:30px}
.colors [data-k=red]{background:#d94a4a}.colors [data-k=green]{background:#3fa35a}.colors [data-k=yellow]{background:#e0b83c}.colors [data-k=blue]{background:#3b7fd6}
.colors .k{color:transparent}
.full{display:flex;justify-content:center}
.full svg{width:100%;max-width:var(--vt-w,220px);height:auto}
.full .body{fill:var(--secondary-background-color,#222);stroke:var(--divider-color);stroke-width:2}
.full .disp-bg{fill:#050607;stroke:var(--divider-color)}.full .disp{fill:var(--secondary-text-color);font-size:20px}
.full .wheel{fill:var(--card-background-color);stroke:var(--divider-color);stroke-width:1.5}.full .wheel-l{stroke:var(--divider-color);stroke-width:3}
.full .pad{fill:var(--card-background-color);stroke:var(--divider-color)}
.full g path:first-of-type{fill:color-mix(in srgb,var(--vt-ac) 10%,var(--card-background-color));stroke:var(--divider-color);stroke-width:1.5}
.full .i{fill:none;stroke:var(--primary-text-color);stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.full .if{fill:var(--primary-text-color)}.full .t{fill:var(--primary-text-color);font:600 19px sans-serif;text-anchor:middle}
.full g{cursor:pointer}.full g:hover path:first-of-type{stroke:var(--vt-ac)}
.full g.hit path:first-of-type{fill:var(--vt-ac);stroke:var(--vt-ac)}
` + KEY_CSS;

class VisetvRemoteCard extends HTMLElement {
  static getConfigElement() { return document.createElement("visetv-remote-card-editor"); }
  static getStubConfig(hass) { return { entity: findTv(hass) || "", layout: "kompakt" }; }

  setConfig(config) {
    if (!config) throw new Error("Konfiguration fehlt");
    const old = this._cfg;
    this._cfg = Object.assign({ layout: "kompakt" }, config);
    if (this._root && (!old || old.layout !== this._cfg.layout || old.farbe !== this._cfg.farbe)) this._build();
  }

  getCardSize() { return { steuerkreuz: 4, kompakt: 7, voll: 12 }[this._cfg.layout] || 7; }
  getGridOptions() {
    return { steuerkreuz: { columns: 6, rows: 4, min_columns: 4, min_rows: 4 }, kompakt: { columns: 6, rows: 7, min_columns: 4, min_rows: 6 },
             voll: { columns: 6, rows: 12, min_columns: 4, min_rows: 8 } }[this._cfg.layout] || { columns: 6, rows: 7 };
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._root) { this._root = this.attachShadow({ mode: "open" }); this._build(); }
    this._update();
  }

  _entity() { return this._cfg.entity || (this._hass && findTv(this._hass)); }

  _build() {
    const L = this._cfg.layout;
    let body;
    if (L === "voll") body = `<div class="full">${REMOTE_SVG}</div>`;
    else {
      const pad = `<div class="pad">${btn("up")}${btn("left")}${btn("ok")}${btn("right")}${btn("down")}</div>`;
      body = L === "steuerkreuz"
        ? `<div class="row">${btn("back")}${btn("home")}${btn("menu")}${btn("power")}</div>${pad}`
        : `<div class="row">${btn("power")}${btn("home")}${btn("menu")}${btn("info")}</div>${pad}
           <div class="row">${btn("back")}${btn("voldown")}${btn("mute")}${btn("volup")}</div>
           <div class="row">${btn("rewind")}${btn("play")}${btn("pause")}${btn("forward")}</div>
           <div class="row colors">${btn("red", "c")}${btn("green", "c")}${btn("yellow", "c")}${btn("blue", "c")}</div>`;
    }
    this._root.innerHTML = `<style>${CARD_CSS}</style><ha-card><div class="hd"><i class="dot"></i><b class="nm"></b><span class="st"></span></div>
      <div class="na" hidden></div>${body}</ha-card>`;
    const card = this._root.querySelector("ha-card");
    if (L === "voll") {  // Tasten der Zeichnung: g#key-… → data-k
      card.querySelectorAll("g[id^=key-]").forEach((g) => {
        g.dataset.k = g.id.slice(4);
        g.setAttribute("tabindex", "0"); g.setAttribute("role", "button");
        const t = g.querySelector("title"); if (t) g.setAttribute("aria-label", t.textContent);
      });
      if (this._cfg.breite) card.style.setProperty("--vt-w", this._cfg.breite + "px");
    }
    wire(card, () => this._hass, () => this._entity());
  }

  _update() {
    const r = this._root, e = this._entity(), st = e && this._hass.states[e];
    const card = r.querySelector("ha-card"), na = r.querySelector(".na");
    const th = st && st.attributes.thema;
    // Farbe: Standard = Home-Assistant-Thema; „farbe: fernseher“ nimmt die Akzentfarbe vom Fernseher
    card.style.setProperty("--vt-ac", this._cfg.farbe === "fernseher" && th && th.accent ? th.accent : "var(--primary-color)");
    r.querySelector(".nm").textContent = this._cfg.name || (st && st.attributes.friendly_name) || "Vise TV";
    const on = st && st.state !== "off" && st.state !== "unavailable";
    card.classList.toggle("on", !!on);
    r.querySelector(".st").textContent = !st ? "" : st.state === "unavailable" ? "nicht erreichbar"
      : st.state === "playing" ? (st.attributes.media_title || "spielt") : on ? "bereit" : "aus";
    na.hidden = !!st;
    na.textContent = e ? "Entität nicht gefunden: " + e : "Noch kein Vise TV eingerichtet.";
  }
}

// Editor (Karte bearbeiten): Fernseher, Größe, Name, Farbe
class VisetvRemoteCardEditor extends HTMLElement {
  setConfig(config) { this._cfg = config; this._render(); }
  set hass(hass) { this._hass = hass; this._render(); }
  _render() {
    if (!this._hass || !this._cfg) return;
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.schema = [
        { name: "entity", required: true, selector: { entity: { filter: { integration: "visetv", domain: "media_player" } } } },
        { name: "layout", selector: { select: { mode: "list", options: [
          { value: "kompakt", label: "Kompakt – Steuerkreuz, Lautstärke, Wiedergabe, Farbtasten" },
          { value: "steuerkreuz", label: "Klein – nur Steuerkreuz mit Zurück, Home, Menü" },
          { value: "voll", label: "Ganze Fernbedienung als Zeichnung" }] } } },
        { name: "name", selector: { text: {} } },
        { name: "farbe", selector: { select: { mode: "dropdown", options: [
          { value: "ha", label: "Wie Home Assistant" }, { value: "fernseher", label: "Akzentfarbe vom Fernseher" }] } } },
      ];
      this._form.computeLabel = (s) => ({ entity: "Fernseher", layout: "Größe", name: "Name (leer = vom Fernseher)", farbe: "Farbe" }[s.name] || s.name);
      this._form.addEventListener("value-changed", (ev) => {
        const v = Object.assign({}, ev.detail.value);
        for (const k of Object.keys(v)) if (v[k] === "" || v[k] == null) delete v[k];
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: Object.assign({ type: this._cfg.type }, v) }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.data = Object.assign({ layout: "kompakt", farbe: "ha" }, this._cfg);
  }
}

// ---------------- Kachel-Funktion ----------------
const FEAT_CSS = `
:host{display:block;--vt-ac:var(--feature-color,var(--primary-color))}
.wrap{container-type:inline-size}
.row{display:flex;gap:6px;height:var(--feature-height,42px);padding:0 12px 12px;box-sizing:content-box}
` + KEY_CSS + `
.row .k{flex:1 1 0;min-width:0;min-height:var(--feature-height,42px);border-radius:var(--feature-border-radius,12px)}
.row .k.ok{flex-grow:1.4;font-weight:700}
@container (max-width:300px){.row [data-k=back],.row [data-k=home]{display:none}}
`;

class VisetvRemoteFeature extends HTMLElement {
  static getStubConfig() { return { type: "custom:visetv-remote-feature" }; }
  setConfig(config) { if (!config) throw new Error("Konfiguration fehlt"); this._cfg = config; }
  set hass(h) { this._hass = h; this._build(); }
  set stateObj(s) { this._st = s; }
  set context(c) { this._ctx = c; }  // neuere HA-Versionen: { entity_id }
  _entity() { return (this._ctx && this._ctx.entity_id) || (this._st && this._st.entity_id); }
  _build() {
    if (this._root) return;
    this._root = this.attachShadow({ mode: "open" });
    this._root.innerHTML = `<style>${FEAT_CSS}</style><div class="wrap"><div class="row">${btn("back")}${btn("left")}${btn("up")}${btn("ok", "ok")}${btn("down")}${btn("right")}${btn("home")}</div></div>`;
    wire(this._root.querySelector(".row"), () => this._hass, () => this._entity());
  }
}

const define = (n, c) => { if (!customElements.get(n)) customElements.define(n, c); };
define("visetv-remote-card", VisetvRemoteCard);
define("visetv-remote-card-editor", VisetvRemoteCardEditor);
define("visetv-remote-feature", VisetvRemoteFeature);

window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "visetv-remote-card"))
  window.customCards.push({ type: "visetv-remote-card", name: "Vise TV Fernbedienung",
    description: "Fernbedienung des Vise TV als eigene Karte – kompakt, nur Steuerkreuz oder ganz", preview: true });
window.customCardFeatures = window.customCardFeatures || [];
if (!window.customCardFeatures.some((c) => c.type === "visetv-remote-feature"))
  window.customCardFeatures.push({ type: "visetv-remote-feature", name: "Vise TV Steuerkreuz", configurable: false,
    // ältere HA: supported(stateObj), neuere: supported(hass, context)
    supported: (a, b) => {
      const s = b && b.entity_id ? a && a.states && a.states[b.entity_id] : a;
      if (!s || !s.entity_id) return false;
      if (s.entity_id.startsWith("media_player.")) return !!s.attributes.geraet;
      return s.entity_id.startsWith("remote.") && /vise_tv/.test(s.entity_id);
    } });
