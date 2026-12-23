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
    .hd.wk ha-icon { color: var(--warning-color, #ff9f0a); }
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
      const only = config.works === "only";
      this._config = {
        title: only ? "Útmunkák" : "Közeli események",
        max_items: 5, max_works: 5, show_links: true, hide_when_empty: false, style: "default", works: "same",
        ...config,
      };
      this._found = null;
      this._key = null;
      if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    }

    /* Az integráció szenzorai: amit a beállítás nem ad meg, azt ugyanannál a helynél (eszköznél) keressük meg. */
    _entities(hass) {
      if (this._found && this._registry === hass.entities) return this._found;
      this._registry = hass.entities;
      const c = this._config;
      const all = Object.values(hass.entities || {}).filter((e) => e.platform === "kozeli_esemenyek");
      const given = [c.entity, c.katved_entity, c.segment_entity, c.works_entity].filter(Boolean);
      const known = all.find((e) => given.includes(e.entity_id));
      // ha megadtak szenzort, de nem ismerjük fel, nem találgatunk
      const device = known ? known.device_id : given.length ? null : (all[0] || {}).device_id;
      const auto = (key) => (all.find((e) => device && e.device_id === device && e.translation_key === key) || {}).entity_id;
      const only = c.works === "only";
      this._found = {
        road: only ? null : c.entity || (given.length ? null : auto("road_events")),
        kat: only ? null : c.katved_entity || (given.length ? null : auto("katved_events")),
        seg: only ? null : c.segment_entity || auto("segment_events"),
        wrk: c.works === "separate" ? null : c.works_entity || auto("road_works"),
      };
      return this._found;
    }

    set hass(hass) {
      this._hass = hass;
      const ids = this._entities(hass);
      const states = [ids.road, ids.kat, ids.seg, ids.wrk].map((id) => (id && hass.states[id]) || null);
      const key = states.map((x) => x && x.last_updated).join("|");
      if (key === this._key) return;
      this._key = key;
      this._render(...states);
    }

    _render(road, kat, seg, wrk) {
      const c = this._config;
      const only = c.works === "only";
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
      const icon = all.length ? "mdi:car-emergency" : only && works.length ? "mdi:excavator" : "mdi:check-circle-outline";
      html += `<div class="hd ${all.length ? "" : only && works.length ? "wk" : "ok"}"><ha-icon icon="${icon}"></ha-icon><b>${esc(c.title)}</b>${updated ? `<small>${esc(updated)}</small>` : ""}</div>`;
      if (only) {
        if (!works.length) html += `<div class="empty">${wrk ? "Nincs útmunka a figyelt útszakaszokon." : "Az útmunkák nincsenek bekapcsolva az integráció beállításainál."}</div>`;
      } else if (!all.length) html += `<div class="empty">Nincs esemény${seg ? "" : " a közelben"}.</div>`;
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
        if (!only) html += `<div class="sec"><ha-icon icon="mdi:excavator"></ha-icon>Útmunkák</div>`;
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

    static getStubConfig() {
      return { works: "same" };
    }

    /* A kártya vizuális szerkesztője */
    static getConfigForm() {
      const opts = (o) => ({ select: { mode: "dropdown", options: Object.entries(o).map(([value, label]) => ({ value, label })) } });
      const sensor = { entity: { filter: { integration: "kozeli_esemenyek", domain: "sensor" } } };
      const num = { number: { min: 1, max: 15, mode: "box" } };
      const labels = {
        works: "Útmunkák",
        title: "Cím",
        entity: "Közúti események szenzor",
        katved_entity: "Katasztrófavédelmi szenzor",
        max_items: "Ennyi eseményt mutat",
        max_works: "Ennyi útmunkát mutat",
        show_links: "Térkép és Útinform gombok",
        hide_when_empty: "Eltűnik, ha nincs mit mutatni",
        style: "Stílus",
      };
      const helpers = {
        works: "Alapból ezen a kártyán vannak. Külön kártyához: itt válaszd a „Külön kártyán” lehetőséget, majd adj hozzá egy második kártyát „Csak útmunkák” beállítással.",
        entity: "Üresen hagyva magától megtalálja. Több figyelt helynél itt választhatsz.",
      };
      return {
        schema: [
          {
            name: "works",
            default: "same",
            selector: opts({
              same: "Ezen a kártyán, az események alatt",
              separate: "Külön kártyán (itt nem látszanak)",
              only: "Csak útmunkák (ez a külön kártya)",
            }),
          },
          { name: "title", selector: { text: {} } },
          { name: "entity", selector: sensor },
          { name: "katved_entity", selector: sensor },
          { name: "max_items", selector: num },
          { name: "max_works", selector: num },
          { name: "show_links", default: true, selector: { boolean: {} } },
          { name: "hide_when_empty", selector: { boolean: {} } },
          { name: "style", default: "default", selector: opts({ default: "Alap", glass: "Üveg" }) },
        ],
        computeLabel: (s) => labels[s.name] || s.name,
        computeHelper: (s) => helpers[s.name],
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
