/* Közeli események kártya – a kozeli_esemenyek integrációhoz */
(() => {
  const esc = (s) =>
    String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const km = (v, ui) => (v == null ? "" : ui.km(String(Math.round(v * 10) / 10)));

  /* A kártya szövegei. Az angol fordítás: @bricktopm (#1). */
  const UI = {
    hu: {
      name: "Közeli események", description: "Balesetek, forgalmi akadályok és katasztrófavédelmi események a közelben",
      title: "Közeli események", title_works: "Útmunkák", works: "Útmunkák",
      km: (v) => `${v.replace(".", ",")} km-re`, started: "Kezdete: ",
      empty: "Nincs esemény.", empty_near: "Nincs esemény a közelben.", empty_works: "Nincs útmunka a figyelt útszakaszokon.",
      works_off: "Az útmunkák nincsenek bekapcsolva az integráció beállításainál.",
      running: "folyamatban", today: "ma kezdődik", tomorrow: "holnap kezdődik", in_days: (n) => `${n} nap múlva`,
      more: (n) => `+${n} további esemény`, more_works: (n) => `+${n} további útmunka`,
      map: "📍 Térkép", katved: "🚒 Katasztrófavédelem", utinform: "🚧 Útinform", error: "Forrás nem elérhető: ",
    },
    en: {
      name: "Nearby events (Hungary)", description: "Nearby accidents, road obstructions and disaster-management events",
      title: "Nearby events", title_works: "Road works", works: "Road works",
      km: (v) => `${v} km away`, started: "Started: ",
      empty: "No events.", empty_near: "No events nearby.", empty_works: "No road works on the watched road segments.",
      works_off: "Road works are not enabled in the integration settings.",
      running: "in progress", today: "starts today", tomorrow: "starts tomorrow", in_days: (n) => `in ${n} days`,
      more: (n) => `+${n} more`, more_works: (n) => `+${n} more road works`,
      map: "📍 Map", katved: "🚒 Disaster management", utinform: "🚧 Útinform", error: "Source unavailable: ",
    },
  };
  // magyar felületen magyar, minden más nyelven angol; ha nem tudjuk, marad a magyar
  const langOf = (hass) => (/^hu\b/i.test(hass?.locale?.language || hass?.language || "hu") ? "hu" : "en");
  // ahol a Home Assistant nem adja át a hass-t (szerkesztő, kártyaválasztó)
  const pageLang = () => {
    const hass = document.querySelector("home-assistant")?.hass;
    return langOf(hass || { language: document.documentElement.lang });
  };

  /* Az integráció magyar szövegeket ad, mert automatizmusok épülhetnek rájuk. Az állandó kifejezéseket
     más nyelven itt fordítjuk; a források saját szövege magyarul marad, "Original report" felirattal.
     Ha a parser.py új kifejezést kap, ide is fel kell venni (a tests/test_translation.py figyeli). */
  const PHRASES = new Map(Object.entries({
    "baleset": "Accident",
    "akadályozó jármű": "Vehicle obstruction",
    "akadály az úton": "Obstruction on the road",
    "környezeti akadály": "Environmental obstruction",
    "útállapot": "Road condition",
    "időjárási útviszony": "Weather-related road condition",
    "hatósági intézkedés": "Authority operation",
    "forgalomkorlátozás": "Traffic restriction",
    "rendezvény": "Public event",
    "útépítés": "Road construction",
    "útkarbantartás": "Road maintenance",
    "rendkívüli forgalom": "Unusual traffic",
    "baleset-helyszínelés": "Accident investigation",
    "rendőrségi intézkedés": "Police operation",
    "rendőrségi ellenőrzés": "Police checkpoint",
    "járműellenőrzés": "Vehicle inspection",
    "tűzszerészek a helyszínen": "Bomb squad on site",
    "mentés folyik": "Rescue in progress",
    "úttest lezárva": "Carriageway closed",
    // disaster-management categories
    "közlekedési baleset": "Traffic accident",
    "közúti baleset": "Road accident",
    "vasúti baleset": "Railway accident",
    "tűzeset": "Fire",
    "tűz": "Fire",
    "lakástűz": "Home fire",
    "szabadtéri tűz": "Outdoor fire",
    "műszaki mentés": "Technical rescue",
    "viharkár": "Storm damage",
    "árvíz": "Flood",
    "gázszivárgás": "Gas leak",
    "szén-monoxid": "Carbon monoxide",
    "veszélyes anyag": "Hazardous material",
    "egyéb": "Other",
    // kinds of road works
    "híd": "bridge",
    "kábelfektetés": "cable laying",
    "közműépítés": "utility works",
    "gázvezeték": "gas main",
    "vízvezeték": "water main",
    "csomópont": "interchange",
    "kátyúzás": "pothole repair",
    "hézagkiöntés": "joint sealing",
    "burkolatjavítás": "surface repair",
    "szalagkorlát": "crash barrier",
    "út menti berendezések": "roadside equipment",
    "rézsű": "embankment",
    "árok és padka": "ditch and verge",
    "fakivágás": "tree cutting",
    "növényzet gondozása": "vegetation maintenance",
  }));
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const date = (v) => String(v || "").replace(/^(\d{2})\.(\d{2})\./, (m, mo, d) => (MON[+mo - 1] ? `${+d} ${MON[+mo - 1]}` : m));
  // English text, or null when it is not one of the known phrases
  const known = (v) => {
    const t = String(v || "").trim();
    if (PHRASES.has(t.toLowerCase())) return PHRASES.get(t.toLowerCase());
    let m;
    if ((m = /^(\d+) sáv lezárva \((\d+) sávból\)$/.exec(t))) return `${m[1]} of ${m[2]} lanes closed`;
    if ((m = /^(\d+) km\/h sebességkorlátozás$/.exec(t))) return `Speed limit ${m[1]} km/h`;
    if ((m = /^várható vége (.+)$/.exec(t))) return `Expected end: ${date(m[1])}`;
    return null;
  };
  const tr = (v) => known(v) ?? String(v || "");
  const roadName = (v) =>
    String(v || "")
      .replace(/\s*\/([^/]+)\/\s*$/, " ($1)")
      .replace(/autóút körgyűrű/g, "ring expressway").replace(/ között(?=\)|$)/, "")
      .replace(/(\d+)\.? sz\. főút/g, "main road $1")
      .replace(/autópálya/g, "motorway").replace(/autóút/g, "expressway")
      .replace(/(elsőrendű |másodrendű )?főút/g, "main road")
      .replace(/összekötő út/g, "connecting road").replace(/bekötő ?út/g, "access road");
  const place = (v) =>
    String(v || "")
      .replace(/^(\S+)\. sz\. út/, "Road $1")
      .replace(/(\d+(?:,\d+)?(?:–\d+(?:,\d+)?)?) km$/, (m, k) => `km ${k.replace(/,/g, ".")}`);

  // "2026.12.23." -> "23 Dec 2026"
  const fullDate = (v) =>
    String(v || "").replace(/^(\d{4})\.(\d{2})\.(\d{2})\.$/, (m, y, mo, d) => (MON[+mo - 1] ? `${+d} ${MON[+mo - 1]} ${y}` : m));
  const UNIT = { nap: "day", hét: "week", hónap: "month", év: "year" };
  const duration = (v) => {
    if (v === "1 napnál rövidebb") return "less than a day";
    const m = /^(\d+(?:,\d+)?) (nap|hét|hónap|év)$/.exec(v || "");
    return m ? `${m[1].replace(",", ".")} ${UNIT[m[2]]}${m[1] === "1" ? "" : "s"}` : String(v || "");
  };
  const direction = (v) =>
    String(v || "")
      .replace("mindkét irány", "both directions")
      .replace("növekvő km irány", "increasing km").replace("csökkenő km irány", "decreasing km")
      .replace(/^(.+) felé(?= \(|$)/, "towards $1")
      .replace(/(\d+)-[a-zöáéő]+ főút/, "main road $1")
      .replace("(jobb oldal)", "(right side)").replace("(bal oldal)", "(left side)");

  // a magyar szövegek úgy, ahogy az integráció adja, vagy angolul
  const same = (v) => String(v ?? "");
  const FORMAT = {
    hu: { tr: same, roadName: same, place: same, date: same, fullDate: same, duration: same, direction: same },
    en: { tr, roadName, place, date, fullDate, duration, direction },
  };

  // melyik oldal: → jobb (növekvő km), ← bal, ↔ mindkettő
  const side = (i, f) =>
    i.irany ? `<br>${/jobb/.test(i.irany) ? "➡️" : /bal/.test(i.irany) ? "⬅️" : "↔️"} <b>${esc(f.direction(i.irany))}</b>` : "";
  const segments = (i, f) => ((i.szakaszok || []).length ? "<br>🛣️ " + esc(i.szakaszok.map(f.place).join(", ")) : "");
  const list = (lines) => (lines.length ? `<ul>${lines.map((l) => `<li>${esc(l)}</li>`).join("")}</ul>` : "");
  // angolul külön: ami lefordítható, és ami csak magyarul van meg
  const details = (lines, lang, c) => {
    if (lang === "hu") return list(lines);
    const original = lines.filter((l) => known(l) === null);
    return list(lines.map(known).filter((l) => l !== null)) + (c.show_original !== false && original.length
      ? `<div class="or" lang="hu"><span lang="en">Original report</span>${original.map(esc).join("<br>")}</div>` : "");
  };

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
    .or { font-size: 13px; opacity: .7; margin-top: 6px; line-height: 1.4; }
    .or span { display: block; font-size: 11px; text-transform: uppercase; letter-spacing: .3px; }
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

  /* A kártya vizuális szerkesztőjének szövegei */
  const EDITOR = {
    hu: {
      labels: {
        works: "Útmunkák",
        title: "Cím",
        entity: "Közúti események szenzor",
        katved_entity: "Katasztrófavédelmi szenzor",
        max_items: "Ennyi eseményt mutat",
        max_works: "Ennyi útmunkát mutat",
        show_links: "Térkép és Útinform gombok",
        hide_when_empty: "Eltűnik, ha nincs mit mutatni",
        style: "Stílus",
      },
      helpers: {
        works: "Alapból ezen a kártyán vannak. Külön kártyához: itt válaszd a „Külön kártyán” lehetőséget, majd adj hozzá egy második kártyát „Csak útmunkák” beállítással.",
        entity: "Üresen hagyva magától megtalálja. Több figyelt helynél itt választhatsz.",
      },
      works: {
        same: "Ezen a kártyán, az események alatt",
        separate: "Külön kártyán (itt nem látszanak)",
        only: "Csak útmunkák (ez a külön kártya)",
      },
      style: { default: "Alap", glass: "Üveg" },
    },
    en: {
      labels: {
        works: "Road works",
        title: "Title",
        entity: "Road events sensor",
        katved_entity: "Disaster management sensor",
        max_items: "Maximum events shown",
        max_works: "Maximum road works shown",
        show_links: "Map and source buttons",
        show_original: "Show original Hungarian report",
        hide_when_empty: "Hide when there is nothing to show",
        style: "Style",
      },
      helpers: {
        works: "Shown on this card by default. For a separate card, choose “On a separate card” here, then add a second card set to “Road works only”.",
        entity: "Found automatically when left empty. Choose one here if you watch several locations.",
      },
      works: {
        same: "On this card, below the events",
        separate: "On a separate card (hidden here)",
        only: "Road works only (this is the separate card)",
      },
      style: { default: "Default", glass: "Glass" },
    },
  };

  class KozeliEsemenyekCard extends HTMLElement {
    setConfig(config) {
      this._config = {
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
      this._lang = langOf(hass);
      const key = [this._lang, ...states.map((x) => x && x.last_updated)].join("|");
      if (key === this._key) return;
      this._key = key;
      this._render(...states);
    }

    _render(road, kat, seg, wrk) {
      const c = this._config;
      const only = c.works === "only";
      const lang = this._lang, ui = UI[lang], f = FORMAT[lang];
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
      html += `<div class="hd ${all.length ? "" : only && works.length ? "wk" : "ok"}"><ha-icon icon="${icon}"></ha-icon><b>${esc(c.title ?? (only ? ui.title_works : ui.title))}</b>${updated ? `<small>${esc(updated)}</small>` : ""}</div>`;
      if (only) {
        if (!works.length) html += `<div class="empty">${wrk ? ui.empty_works : ui.works_off}</div>`;
      } else if (!all.length) html += `<div class="empty">${seg ? ui.empty : ui.empty_near}</div>`;
      for (const i of all.slice(0, c.max_items)) {
        const isKat = i._src === "kat";
        const color = i.baleset || isKat ? "var(--error-color, #ff453a)" : "var(--warning-color, #ff9f0a)";
        const report = i.helyszin || i.leiras;
        // angolul a típus a cím, mert az esemény saját címe csak magyarul van meg
        const title = !isKat ? f.tr(i.tipus) : lang === "hu" ? i.cim || i.tipus : f.tr(i.tipus) || "Event";
        const lines = !isKat ? i.reszletek || [] : lang === "hu" ? [report] : [i.cim, report];
        const where = [isKat ? (lang === "hu" ? i.tipus : "") : f.roadName(i.ut), f.place(i.hely)];
        // magyarul az első sor üresen is megmarad, ahogy eddig
        const head = (lang === "hu" ? where.filter((w, n) => !n || w) : where.filter(Boolean)).map(esc).join("<br>");
        html += `<div class="it" style="--c:${color}"><div class="t">${esc(title)}<small>${esc(km(i.tav_km, ui))}</small></div>`;
        html += `<div class="m">${head}${isKat ? "" : side(i, f)}${segments(i, f)}${i.kezdet ? "<br>" + ui.started + esc(f.date(i.kezdet)) : ""}</div>`;
        html += details(lines.filter(Boolean), lang, c);
        if (c.show_links) {
          html += `<div class="ln">${i.terkep ? `<a href="${esc(i.terkep)}" target="_blank" rel="noopener">${ui.map}</a>` : ""}${i.link ? `<a href="${esc(i.link)}" target="_blank" rel="noopener">${isKat ? ui.katved : ui.utinform}</a>` : ""}</div>`;
        }
        html += `</div>`;
      }
      if (all.length > c.max_items) html += `<div class="m" style="margin-top:8px">${ui.more(all.length - c.max_items)}</div>`;
      if (works.length) {
        if (!only) html += `<div class="sec"><ha-icon icon="mdi:excavator"></ha-icon>${ui.works}</div>`;
        for (const i of works.slice(0, c.max_works)) {
          const when = !i.tervezett ? ui.running : i.napok_mulva === 0 ? ui.today : i.napok_mulva === 1 ? ui.tomorrow : ui.in_days(i.napok_mulva);
          html += `<div class="it" style="--c:${i.tervezett ? "var(--info-color, #039be5)" : "var(--warning-color, #ff9f0a)"}"><div class="t">${esc(f.tr(i.tipus) + (i.munka ? ` (${f.tr(i.munka)})` : ""))}<small>${esc(when)}</small></div>`;
          html += `<div class="m">${esc(f.roadName(i.ut))}<br>${esc(f.place(i.hely))}${side(i, f)}${segments(i, f)}<br>📅 ${esc(f.fullDate(i.kezdet))} – ${esc(f.fullDate(i.vege) || "?")}${i.hossz ? ` · <b>${esc(f.duration(i.hossz))}</b>` : ""}</div>`;
          html += details(i.reszletek || [], lang, c);
          if (c.show_links) html += `<div class="ln"><a href="${esc(i.terkep)}" target="_blank" rel="noopener">${ui.map}</a><a href="${esc(i.link)}" target="_blank" rel="noopener">${ui.utinform}</a></div>`;
          html += `</div>`;
        }
        const total = Number(wrk.state) || works.length;
        if (total > c.max_works) html += `<div class="m" style="margin-top:8px">${ui.more_works(total - Math.min(c.max_works, works.length))}</div>`;
      }
      for (const e of errs) html += `<div class="err">${ui.error}${esc(e)}</div>`;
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
      const lang = pageLang();
      const text = EDITOR[lang];
      const opts = (o) => ({ select: { mode: "dropdown", options: Object.entries(o).map(([value, label]) => ({ value, label })) } });
      const sensor = { entity: { filter: { integration: "kozeli_esemenyek", domain: "sensor" } } };
      const num = { number: { min: 1, max: 15, mode: "box" } };
      return {
        schema: [
          {
            name: "works",
            default: "same",
            selector: opts(text.works),
          },
          { name: "title", selector: { text: {} } },
          { name: "entity", selector: sensor },
          { name: "katved_entity", selector: sensor },
          { name: "max_items", selector: num },
          { name: "max_works", selector: num },
          { name: "show_links", default: true, selector: { boolean: {} } },
          ...(lang === "hu" ? [] : [{ name: "show_original", default: true, selector: { boolean: {} } }]),
          { name: "hide_when_empty", selector: { boolean: {} } },
          { name: "style", default: "default", selector: opts(text.style) },
        ],
        computeLabel: (s) => text.labels[s.name] || s.name,
        computeHelper: (s) => text.helpers[s.name],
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
      // a kártyaválasztó megnyitásakor derül ki, milyen nyelven kell
      get name() { return UI[pageLang()].name; },
      get description() { return UI[pageLang()].description; },
    });
  }
})();
