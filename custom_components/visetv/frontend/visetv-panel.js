// Vise TV – eigener Eintrag in der Seitenleiste von Home Assistant: alle Fernseher mit großer Fernbedienung.
// Nutzt die Dashboard-Karte (visetv-card.js); Tasten gehen per visetv.taste an den Fernseher.
import "./visetv-card.js";

const CSS = `
:host{display:block;min-height:100vh;background:var(--primary-background-color);color:var(--primary-text-color)}
header{display:flex;align-items:center;gap:8px;height:56px;padding:0 12px;background:var(--app-header-background-color,var(--primary-background-color));
  color:var(--app-header-text-color,var(--primary-text-color));border-bottom:1px solid var(--divider-color);font:500 20px var(--paper-font-body1_-_font-family,sans-serif)}
header button{width:44px;height:44px;border:0;background:none;color:inherit;cursor:pointer;display:none;align-items:center;justify-content:center}
header button:focus-visible{outline:2px solid var(--primary-color)}
:host([narrow]) header button{display:flex}
main{max-width:1100px;margin:0 auto;padding:24px 16px;display:flex;flex-direction:column;gap:24px}
.empty{color:var(--secondary-text-color);font-size:16px;line-height:1.5}
`;

class VisetvPanel extends HTMLElement {
  set narrow(v) { this.toggleAttribute("narrow", !!v); }
  set panel(p) { this._panel = p; }

  set hass(hass) {
    this._hass = hass;
    if (!this._root) {
      this._root = this.attachShadow({ mode: "open" });
      this._root.innerHTML = `<style>${CSS}</style>
        <header><button aria-label="Menü"><svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M3 6h18v2H3zm0 5h18v2H3zm0 5h18v2H3z"/></svg></button>
        <span>Vise TV</span></header><main></main>`;
      this._root.querySelector("header button").addEventListener("click", () =>
        this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true })));
    }
    // Fernseher = media_player mit Attribut „geraet“ (setzt die Integration)
    const tvs = Object.keys(hass.states).filter((k) => k.startsWith("media_player.") && hass.states[k].attributes.geraet).sort();
    const main = this._root.querySelector("main");
    if (tvs.join() !== this._tvs) {
      this._tvs = tvs.join();
      main.textContent = "";
      if (!tvs.length) {
        main.innerHTML = '<p class="empty">Noch kein Vise TV eingerichtet. Einstellungen › Geräte & Dienste › Vise TV hinzufügen.</p>';
      }
      for (const e of tvs) {
        const c = document.createElement("visetv-card");
        c.setConfig({ entity: e, big: true });
        main.appendChild(c);
      }
    }
    main.querySelectorAll("visetv-card").forEach((c) => (c.hass = hass));
  }
}

if (!customElements.get("visetv-panel")) customElements.define("visetv-panel", VisetvPanel);
