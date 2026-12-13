// Vise TV – Dashboard-Karte für Home Assistant (custom:visetv-card)
// Zeigt was läuft, Steuerung, Lautstärke, Seiten und die Fernbedienung als Zeichnung.
// Farben kommen vom Fernseher (Attribut "thema" – auch ein Firmen-Thema); Schriften liegen bei der Integration.
import { REMOTE_SVG } from "./remote-svg.js";

const BASE = new URL(".", import.meta.url).href;
const VERSION = "0.6.0";
const APPS = [["home", "Start"], ["jellyfin", "Jellyfin"], ["youtube", "YouTube"], ["files", "Dateien"], ["apps", "Apps"]];
const DEFAULT_THEME = { bg: "#16181a", surface: "#1f2225", surface2: "#262b30", line: "#313941", text: "#e4e8ec",
  muted: "#9aa5b0", accent: "#f08a4b", onAccent: "#16181a" };

(function fonts() {
  if (document.getElementById("visetv-fonts")) return;
  const st = document.createElement("style");
  st.id = "visetv-fonts";
  const f = (fam, file, w) => `@font-face{font-family:"${fam}";src:url("${BASE}fonts/${file}") format("truetype");font-weight:${w};font-display:swap}`;
  st.textContent = f("Chakra Petch", "ChakraPetch-SemiBold.ttf", 600) + f("Chakra Petch", "ChakraPetch-Bold.ttf", 700)
    + f("IBM Plex Sans", "IBMPlexSans-Regular.ttf", 400) + f("IBM Plex Sans", "IBMPlexSans-Medium.ttf", 500)
    + f("IBM Plex Mono", "IBMPlexMono-Medium.ttf", 500);
  document.head.appendChild(st);
})();

const CSS = `
:host{display:block}
*{box-sizing:border-box;min-width:0}
.card{--c:22px;background:var(--sf);color:var(--ink);font:15px/1.5 "IBM Plex Sans",sans-serif;padding:22px;position:relative;
  clip-path:polygon(0 0,calc(100% - var(--c)) 0,100% var(--c),100% 100%,var(--c) 100%,0 calc(100% - var(--c)));
  display:grid;grid-template-columns:minmax(0,1fr) 150px;gap:22px}
.card.big{grid-template-columns:minmax(0,1fr) 300px;gap:32px}
.card.narrow{grid-template-columns:1fr}
.card.narrow .rc{max-width:150px;margin:auto}
.card.big.narrow .rc{max-width:260px}
.bev{clip-path:polygon(0 0,calc(100% - var(--b,10px)) 0,100% var(--b,10px),100% 100%,var(--b,10px) 100%,0 calc(100% - var(--b,10px)))}
.top{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap}
.dev{display:flex;align-items:center;gap:10px}
.dot{width:10px;height:10px;border-radius:50%;background:var(--mu)}
.on .dot{background:var(--ac);box-shadow:0 0 10px var(--ac)}
.dev b{font:700 19px "Chakra Petch",sans-serif;display:block;line-height:1.1}.dev span{color:var(--mu);font-size:13px}
button{font:600 15px "Chakra Petch",sans-serif;color:var(--ink);background:var(--sf2);border:0;cursor:pointer;min-height:44px;padding:0 14px}
button:focus-visible,input:focus-visible{outline:2px solid var(--ac);outline-offset:2px}
button.main{background:var(--ac);color:var(--on);min-width:84px}
button:disabled{opacity:.45;cursor:default}
.now{display:grid;grid-template-columns:110px minmax(0,1fr);gap:16px;margin-top:16px;align-items:end}
.art{--b:12px;aspect-ratio:2/3;background:linear-gradient(160deg,color-mix(in srgb,var(--ac) 35%,var(--sf2)),var(--sf2) 60%,var(--bg));
  display:flex;align-items:flex-end;padding:10px;font:700 14px/1.1 "Chakra Petch",sans-serif;color:var(--ink);text-transform:uppercase;overflow:hidden}
.src{font:500 12px "IBM Plex Mono",monospace;color:var(--ac);text-transform:uppercase}
.ttl{font:700 24px/1.1 "Chakra Petch",sans-serif;margin:4px 0 2px;overflow-wrap:anywhere}
.mu{color:var(--mu);font-size:13px}
.prog{height:5px;background:var(--sf2);margin:12px 0 4px;position:relative}.prog i{position:absolute;left:0;top:0;bottom:0;background:var(--ac);width:0}
.tm{display:flex;justify-content:space-between;font:500 12px "IBM Plex Mono",monospace;color:var(--mu)}
.ctl{display:flex;gap:8px;margin-top:12px;flex-wrap:wrap}
.vol{display:flex;align-items:center;gap:10px;margin-top:14px;font-size:13px;color:var(--mu)}
input[type=range]{flex:1;accent-color:var(--ac);height:28px}
.apps{display:flex;gap:8px;flex-wrap:wrap;margin-top:16px;padding-top:14px;border-top:1px solid var(--ln)}
.ask{display:flex;gap:8px;margin-top:10px}
.ask input{flex:1;font:15px "IBM Plex Sans",sans-serif;background:var(--bg);color:var(--ink);border:1px solid var(--ln);padding:0 12px;min-height:44px}
.log{font:500 12px "IBM Plex Mono",monospace;color:var(--mu);min-height:18px;margin-top:10px}
.off .now,.off .apps,.off .ask{opacity:.5}
.na{position:absolute;inset:0;background:color-mix(in srgb,var(--bg) 70%,transparent);display:none;place-content:center;font:700 18px "Chakra Petch",sans-serif}
.unavail .na{display:grid}
.rc svg{width:100%;height:auto;display:block}
.rc .body{fill:var(--bg);stroke:var(--ln);stroke-width:2}
.rc .disp-bg{fill:#050607;stroke:var(--ln)}.rc .disp{fill:var(--mu);font-size:20px}
.rc .wheel{fill:var(--sf);stroke:var(--ln);stroke-width:1.5}.rc .wheel-l{stroke:var(--ln);stroke-width:3}
.rc .pad{fill:var(--sf);stroke:var(--ln)}
.rc g path:first-of-type{fill:var(--sf2);stroke:var(--ln);stroke-width:1.5}
.rc .i{fill:none;stroke:var(--ink);stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.rc .if{fill:var(--ink)}.rc .t{fill:var(--ink);font:600 19px "IBM Plex Sans",sans-serif;text-anchor:middle}
.rc g{cursor:pointer}.rc g:hover path:first-of-type{stroke:var(--ac)}
.rc g.hit path:first-of-type{fill:var(--ac);stroke:var(--ac)}.rc g.hit .i{stroke:var(--on)}.rc g.hit .if,.rc g.hit .t{fill:var(--on)}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
`;

const fmt = (s) => {
  if (s == null || isNaN(s)) return "–";
  s = Math.max(0, Math.floor(s));
  const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60;
  return (h ? h + ":" + String(m).padStart(2, "0") : m) + ":" + String(x).padStart(2, "0");
};

class VisetvCard extends HTMLElement {
  setConfig(config) {
    if (!config || !config.entity || !config.entity.startsWith("media_player."))
      throw new Error("entity: media_player des Vise TV angeben, z. B. media_player.vise_tv_wohnzimmer");
    this._cfg = config;
  }

  static getStubConfig(hass) {
    const e = Object.keys(hass.states).find((k) => k.startsWith("media_player.") && hass.states[k].attributes.geraet);
    return { entity: e || "media_player.vise_tv" };
  }

  getCardSize() { return 9; }
  getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }

  set hass(hass) {
    this._hass = hass;
    if (!this._root) this._build();
    this._update();
  }

  connectedCallback() {
    this._timer = setInterval(() => this._tick(), 1000);
    this._ro = new ResizeObserver(() => this._root && this._root.querySelector(".card").classList.toggle("narrow", this.clientWidth < 460));
    this._ro.observe(this);
  }

  disconnectedCallback() { clearInterval(this._timer); this._ro && this._ro.disconnect(); }

  _call(domain, service, data = {}) {
    return this._hass.callService(domain, service, data, { entity_id: this._cfg.entity })
      .catch((e) => this._log("Fehler: " + (e.message || e)));
  }

  _log(text) { const l = this._root.querySelector(".log"); l.textContent = text; clearTimeout(this._lt); this._lt = setTimeout(() => (l.textContent = ""), 4000); }

  _build() {
    this._root = this.attachShadow({ mode: "open" });
    this._root.innerHTML = `<style>${CSS}</style>
      <div class="card"><div>
        <div class="top"><div class="dev"><i class="dot"></i><div><b class="name"></b><span class="ver"></span></div></div>
          <button class="bev scr">Bildschirm aus</button></div>
        <div class="now"><div class="art bev"></div><div>
          <div class="src"></div><div class="ttl"></div><div class="mu sub"></div>
          <div class="prog"><i></i></div><div class="tm"><span class="pos"></span><span class="dur"></span></div>
          <div class="ctl"><button class="bev" data-t="rewind" aria-label="Zurückspulen">−30</button><button class="bev main pp">Pause</button>
            <button class="bev" data-t="forward" aria-label="Vorspulen">+30</button><button class="bev" data-t="next">Nächste</button><button class="bev stop">Stopp</button></div>
          <label class="vol"><span>Ton</span><input type="range" min="0" max="100" step="1" aria-label="Lautstärke"><span class="vv"></span></label>
        </div></div>
        <div class="apps">${APPS.map(([k, n]) => `<button class="bev" data-s="${k}">${n}</button>`).join("")}</div>
        <form class="ask"><input placeholder="Claude fragen …" aria-label="Frage an Claude"><button class="bev">Fragen</button></form>
        <div class="log" aria-live="polite"></div>
      </div><div class="rc">${REMOTE_SVG}</div><div class="na">Fernseher nicht erreichbar</div></div>`;
    const r = this._root;
    if (this._cfg.big) r.querySelector(".card").classList.add("big");  // Seitenleiste „Vise TV“: große Fernbedienung
    r.querySelectorAll("[data-t]").forEach((b) => b.addEventListener("click", () => { this._call("visetv", "taste", { taste: b.dataset.t }); this._log(b.textContent); }));
    r.querySelectorAll("[data-s]").forEach((b) => b.addEventListener("click", () => { this._call("visetv", "seite", { seite: b.dataset.s }); this._log("Öffne " + b.textContent); }));
    r.querySelector(".pp").addEventListener("click", () => this._call("media_player", "media_play_pause"));
    r.querySelector(".stop").addEventListener("click", () => this._call("media_player", "media_stop"));
    r.querySelector(".scr").addEventListener("click", () => this._call("visetv", "taste", { taste: "power" }));
    const vol = r.querySelector("input[type=range]");
    vol.addEventListener("input", () => (r.querySelector(".vv").textContent = vol.value + " %"));
    vol.addEventListener("change", () => this._call("media_player", "volume_set", { volume_level: vol.value / 100 }));
    r.querySelector(".ask").addEventListener("submit", (e) => {
      e.preventDefault();
      const i = r.querySelector(".ask input");
      if (!i.value.trim()) return;
      this._call("visetv", "claude_fragen", { frage: i.value.trim() }).then(() => this._log("Gefragt – Antwort kommt am Fernseher"));
      i.value = "";
    });
    r.querySelector(".rc svg").addEventListener("click", (e) => {
      const g = e.target.closest("g[id^=key-]");
      if (!g) return;
      const key = g.id.slice(4), t = g.querySelector("title");
      g.classList.add("hit"); setTimeout(() => g.classList.remove("hit"), 300);
      this._call("visetv", "taste", { taste: key });
      this._log("Taste: " + (t ? t.textContent : key));
    });
  }

  _update() {
    const st = this._hass.states[this._cfg.entity], r = this._root, card = r.querySelector(".card");
    if (!st) { card.classList.add("unavail"); r.querySelector(".na").textContent = "Entität nicht gefunden: " + this._cfg.entity; return; }
    const a = st.attributes, on = st.state !== "off" && st.state !== "unavailable";
    card.classList.toggle("unavail", st.state === "unavailable");
    card.classList.toggle("on", on); card.classList.toggle("off", !on);
    const th = Object.assign({}, DEFAULT_THEME, a.thema || {});
    const v = { "--bg": th.bg, "--sf": th.surface, "--sf2": th.surface2, "--ln": th.line, "--ink": th.text, "--mu": th.muted, "--ac": th.accent, "--on": th.onAccent };
    for (const k in v) card.style.setProperty(k, v[k]);
    r.querySelector(".name").textContent = this._cfg.name || a.friendly_name || "Vise TV";
    r.querySelector(".ver").textContent = "Vise TV " + (a.version || "");
    r.querySelector(".scr").textContent = on ? "Bildschirm aus" : "Bildschirm an";
    const playing = st.state === "playing" || st.state === "paused";
    r.querySelector(".src").textContent = playing ? (a.app_name || a.source || "Wiedergabe") : (on ? "Bereit" : "Bildschirm aus");
    r.querySelector(".ttl").textContent = playing ? (a.media_title || "") : "Nichts läuft";
    r.querySelector(".art").textContent = playing ? (a.app_name || "") : "Vise TV";
    r.querySelector(".pp").textContent = st.state === "playing" ? "Pause" : "Weiter";
    r.querySelector(".pp").disabled = !playing;
    r.querySelector(".stop").disabled = !playing;
    const vol = r.querySelector("input[type=range]");
    if (a.volume_level != null && this._root.activeElement !== vol) { vol.value = Math.round(a.volume_level * 100); r.querySelector(".vv").textContent = vol.value + " %"; }
    this._tick();
  }

  _tick() {
    if (!this._root || !this._hass) return;
    const st = this._hass.states[this._cfg.entity];
    if (!st) return;
    const a = st.attributes, r = this._root;
    let pos = a.media_position, dur = a.media_duration;
    if (pos != null && st.state === "playing" && a.media_position_updated_at)
      pos += (Date.now() - new Date(a.media_position_updated_at).getTime()) / 1000;
    const has = pos != null && dur;
    r.querySelector(".prog i").style.width = has ? Math.min(100, pos / dur * 100) + "%" : "0";
    r.querySelector(".pos").textContent = has ? fmt(pos) : "";
    r.querySelector(".dur").textContent = has ? fmt(dur) : "";
    r.querySelector(".sub").textContent = has && st.state === "playing"
      ? "endet um " + new Date(Date.now() + (dur - pos) * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "";
  }
}

// Wird evtl. zweimal geladen (Dashboard und Seitenleiste „Vise TV“, verschiedene Adressen): nur einmal anmelden
if (!customElements.get("visetv-card")) {
  customElements.define("visetv-card", VisetvCard);
  window.customCards = window.customCards || [];
  window.customCards.push({ type: "visetv-card", name: "Vise TV", description: "Wiedergabe, Fernbedienung und Apps des Vise TV", preview: true });
}
console.info("%c VISE TV CARD %c " + VERSION, "background:#f08a4b;color:#16181a;font-weight:700", "color:#f08a4b");
