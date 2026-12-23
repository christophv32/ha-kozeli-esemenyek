/* Közeli események kártya – a kozeli_esemenyek integrációhoz */
(() => {
  const esc = (s) =>
    String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const km = (v) => (v == null ? "" : String(Math.round(v * 10) / 10).replace(".", ",") + " km-re");

  // melyik oldal: → jobb (növekvő km), ← bal, ↔ mindkettő
  const side = (i) =>
    i.irany ? `<br>${/jobb/.test(i.irany) ? "➡️" : /bal/.test(i.irany) ? "⬅️" : "↔️"} <b>${esc(i.irany)}</b>` : "";

  const CSS = `
    ha-card { padding: 16px; }
    .hd { display: flex; align-items: center; gap: 10px; margin-bottom: 12px; }
    .hd ha-icon { color: var(--kz-accent, var(--error-color, #db4437)); }
    .hd.ok ha-icon { color: var(--success-color, #43a047); }
    .hd b { font-size: 18px; flex: 1; }
    .hd small { opacity: .6; font-size: 12.5px; }
    .it { background: var(--secondary-background-color, rgba(127,127,127,.08)); border-radius: 14px;
          padding: 12px 14px; margin-top: 10px; border-left: 4px solid var(--c); }
    .t { font-weight: 700; font-size: 15.5px; display: flex; gap: 8px; align-items: baseline; }
    .t small { margin-left: auto; font-weight: 600; opacity: .7; font-size: 13px; white-space: nowrap; }
    .m { font-size: 14px; opacity: .85; margin-top: 4px; line-height: 1.4; }
    ul { margin: 6px 0 0 18px; padding: 0; font-size: 14px; line-height: 1.45; }
    .ln { display: flex; gap: 8px; margin-top: 10px; flex-wrap: wrap; }
    .ln a { color: inherit; text-decoration: none; background: rgba(127,127,127,.16); border-radius: 999px;
            padding: 5px 12px; font-size: 13px; font-weight: 600; }
    .sec { font-weight: 700; font-size: 15px; margin-top: 16px; display: flex; gap: 8px; align-items: center; opacity: .9; }
    .sec ha-icon { --mdc-icon-size: 20px; color: var(--warning-color, #ff9f0a); }
    .empty { opacity: .7; font-size: 14px; }
    .err { color: var(--error-color, #db4437); font-size: 13px; margin-top: 8px; }
  `;

  /* style: glass – áttetsző, elmosott háttér (a dashboard háttérképe átlátszik) */
  const GLASS = `
    ha-card {
      --ha-card-background: rgba(255,255,255,var(--kz-glass-alpha,.10));
      background: rgba(255,255,255,var(--kz-glass-alpha,.10)) !important;
      -webkit-backdrop-filter: blur(var(--kz-glass-blur,18px)) saturate(150%);
      backdrop-filter: blur(var(--kz-glass-blur,18px)) saturate(150%);
      border: 1px solid rgba(255,255,255,.22) !important;
      border-radius: 22px !important;
      box-shadow: 0 8px 32px rgba(0,0,0,.25), inset 0 1px 0 rgba(255,255,255,.25) !important;
      color: #fff;
    }
    .it { background: rgba(255,255,255,.08); box-shadow: inset 0 0 0 1px rgba(255,255,255,.12); border-radius: 16px; }
    .m, .hd small, .empty { opacity: .82; }
    .ln a { background: rgba(255,255,255,.16); box-shadow: inset 0 0 0 1px rgba(255,255,255,.14); }
    .ln a:hover { background: rgba(255,255,255,.26); }
  `;

  class KozeliEsemenyekCard extends HTMLElement {
    setConfig(config) {
      this._config = { title: "Közeli események", max_items: 5, max_works: 5, show_links: true, hide_when_empty: false, style: "default", ...config };
      if (!this._config.entity && !this._config.katved_entity && !this._config.segment_entity && !this._config.works_entity) {
        throw new Error("Adj meg legalább egy entitást (entity, katved_entity, segment_entity vagy works_entity).");
      }
      if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    }

    set hass(hass) {
      this._hass = hass;
      const c = this._config;
      const road = c.entity ? hass.states[c.entity] : null;
      const kat = c.katved_entity ? hass.states[c.katved_entity] : null;
      const seg = c.segment_entity ? hass.states[c.segment_entity] : null;
      const wrk = c.works_entity ? hass.states[c.works_entity] : null;
      const key = [road, kat, seg, wrk].map((s) => s && s.last_updated).join("|");
      if (key === this._key) return;
      this._key = key;
      this._render(road, kat, seg, wrk);
    }

    _render(road, kat, seg, wrk) {
      const c = this._config;
      const ri = ((road && road.attributes.items) || []).map((i) => ({ ...i, _src: "road" }));
      const ki = ((kat && kat.attributes.items) || []).map((i) => ({ ...i, _src: "kat" }));
      // közeli és figyelt szakaszon is lévő esemény csak egyszer
      const shown = new Set(ri.flatMap((i) => i.ids || [i.id]));
      const si = ((seg && seg.attributes.items) || [])
        .filter((i) => !(i.ids || [i.id]).some((id) => shown.has(id)))
        .map((i) => ({ ...i, _src: "road" }));
      const all = [...ri, ...si, ...ki].sort(
        (a, b) => (b.baleset ? 1 : 0) - (a.baleset ? 1 : 0) || (a.tav_km ?? 99) - (b.tav_km ?? 99)
      );
      const works = (wrk && wrk.attributes.items) || [];
      const first = road || kat || seg || wrk;
      const updated = first && first.attributes.frissitve;
      const errs = [...new Set([road, kat, seg, wrk].filter((s) => s && s.attributes.ok === false).map((s) => s.attributes.hiba))];

      if (!all.length && !works.length && c.hide_when_empty) {
        this.style.display = "none";
        this.shadowRoot.innerHTML = "";
        return;
      }
      this.style.display = "";
      const glass = c.style === "glass";
      const vars = glass
        ? `--kz-glass-alpha:${c.glass_opacity ?? 0.1};--kz-glass-blur:${c.glass_blur ?? 18}px`
        : "";
      let html = `<style>${CSS}${glass ? GLASS : ""}</style><ha-card style="${vars}">`;
      html += `<div class="hd ${all.length ? "" : "ok"}"><ha-icon icon="${all.length ? "mdi:car-emergency" : "mdi:check-circle-outline"}"></ha-icon><b>${esc(c.title)}</b>${updated ? `<small>${esc(updated)}</small>` : ""}</div>`;
      if (!all.length && (road || kat || seg || !works.length)) html += `<div class="empty">Nincs esemény${seg ? "" : " a közelben"}.</div>`;
      for (const i of all.slice(0, c.max_items)) {
        const isKat = i._src === "kat";
        const color = i.baleset || isKat ? "var(--error-color, #ff453a)" : "var(--warning-color, #ff9f0a)";
        const lines = isKat
          ? [i.helyszin || i.leiras].filter(Boolean)
          : (i.reszletek && i.reszletek.length ? i.reszletek : []);
        html += `<div class="it" style="--c:${color}"><div class="t">${esc(isKat ? i.cim || i.tipus : i.tipus)}<small>${esc(km(i.tav_km))}</small></div>`;
        html += `<div class="m">${isKat ? esc(i.tipus) + (i.hely ? "<br>" + esc(i.hely) : "") : esc(i.ut) + (i.hely ? "<br>" + esc(i.hely) : "") + side(i)}${(i.szakaszok || []).length ? "<br>🛣️ " + esc(i.szakaszok.join(", ")) : ""}${i.kezdet ? "<br>Kezdete: " + esc(i.kezdet) : ""}</div>`;
        if (lines.length) html += `<ul>${lines.map((l) => `<li>${esc(l)}</li>`).join("")}</ul>`;
        if (c.show_links) {
          html += `<div class="ln">${i.terkep ? `<a href="${esc(i.terkep)}" target="_blank" rel="noopener">📍 Térkép</a>` : ""}${i.link ? `<a href="${esc(i.link)}" target="_blank" rel="noopener">${isKat ? "🚒 Katasztrófavédelem" : "🚧 Útinform"}</a>` : ""}</div>`;
        }
        html += `</div>`;
      }
      if (all.length > c.max_items) html += `<div class="m" style="margin-top:8px">+${all.length - c.max_items} további esemény</div>`;
      if (works.length) {
        html += `<div class="sec"><ha-icon icon="mdi:excavator"></ha-icon>Útmunkák</div>`;
        for (const i of works.slice(0, c.max_works)) {
          const when = !i.tervezett ? "folyamatban" : i.napok_mulva === 0 ? "ma kezdődik" : i.napok_mulva === 1 ? "holnap kezdődik" : `${i.napok_mulva} nap múlva`;
          html += `<div class="it" style="--c:${i.tervezett ? "var(--info-color, #039be5)" : "var(--warning-color, #ff9f0a)"}"><div class="t">${esc(i.tipus + (i.munka ? ` (${i.munka})` : ""))}<small>${esc(when)}</small></div>`;
          html += `<div class="m">${esc(i.ut)}<br>${esc(i.hely)}${side(i)}${(i.szakaszok || []).length ? "<br>🛣️ " + esc(i.szakaszok.join(", ")) : ""}<br>📅 ${esc(i.kezdet)} – ${esc(i.vege || "?")}${i.hossz ? ` · <b>${esc(i.hossz)}</b>` : ""}</div>`;
          if ((i.reszletek || []).length) html += `<ul>${i.reszletek.map((l) => `<li>${esc(l)}</li>`).join("")}</ul>`;
          if (c.show_links) html += `<div class="ln"><a href="${esc(i.terkep)}" target="_blank" rel="noopener">📍 Térkép</a><a href="${esc(i.link)}" target="_blank" rel="noopener">🚧 Útinform</a></div>`;
          html += `</div>`;
        }
        const total = Number(wrk.state) || works.length;
        if (total > c.max_works) html += `<div class="m" style="margin-top:8px">+${total - Math.min(c.max_works, works.length)} további útmunka</div>`;
      }
      for (const e of errs) html += `<div class="err">Forrás nem elérhető: ${esc(e)}</div>`;
      html += `</ha-card>`;
      this.shadowRoot.innerHTML = html;
    }

    getCardSize() {
      return 3;
    }

    static getStubConfig(hass) {
      const ids = Object.keys(hass.states);
      const segment = ids.find((e) => e.startsWith("sensor.kozeli_esemenyek") && /utszakasz_esemenyek|road_segment_events/.test(e));
      const works = ids.find((e) => e.startsWith("sensor.kozeli_esemenyek") && /utmunkak|road_works/.test(e));
      return {
        entity: ids.find((e) => e.startsWith("sensor.kozeli_esemenyek") && /kozuti_esemenyek|road_events/.test(e)) || "",
        katved_entity: ids.find((e) => e.startsWith("sensor.kozeli_esemenyek") && /katasztrofavedelmi|disaster_management/.test(e)) || "",
        ...(works ? { works_entity: works } : {}),
        ...(segment ? { segment_entity: segment } : {}),
      };
    }
  }

  /* A Home Assistant indulás közben lecseréli a window.customElements-et. Ha ez a fájl
     előbb fut le, a regisztráció elveszne, ezért a felület betöltése után újra ellenőrizzük. */
  const TAG = "kozeli-esemenyek-card";
  const register = () => {
    if (!customElements.get(TAG)) customElements.define(TAG, class extends KozeliEsemenyekCard {});
  };
  register();
  customElements.whenDefined("home-assistant").then(register);

  window.customCards = window.customCards || [];
  if (!window.customCards.some((c) => c.type === TAG)) {
    window.customCards.push({
      type: TAG,
      name: "Közeli események",
      description: "Balesetek, forgalmi akadályok és katasztrófavédelmi események a közelben",
    });
  }
})();
