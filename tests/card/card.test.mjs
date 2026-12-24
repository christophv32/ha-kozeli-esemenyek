// The card in a made-up browser: node --test tests/card/card.test.mjs (it needs the jsdom package)
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { beforeEach, test } from "node:test";
import { JSDOM } from "jsdom";

const SOURCE = readFileSync(new URL("../../custom_components/kozeli_esemenyek/frontend/kozeli-esemenyek-card.js", import.meta.url), "utf8");
let window;

beforeEach(() => {
  ({ window } = new JSDOM("<body></body>", { runScripts: "outside-only" }));
  window.eval(SOURCE);
});

const ROAD = {
  id: "1", tipus: "Baleset", baleset: true, ut: "M1 autópálya", hely: "M1 10,5–10,6 km", irany: "Hegyeshalom felé (jobb oldal)", tav_km: 3.2,
  reszletek: ["1 sáv lezárva (2 sávból)", "várható vége 12.24. 18:30", "Az árokba hajtott."], szakaszok: ["8. sz. út 1–20 km"], kezdet: "12.24. 16:05",
};
const FIRE = { id: "2", tipus: "Tűzeset", cim: "Ég egy melléképület", helyszin: "A Fő utcában.", hely: "Vác", tav_km: 1, kezdet: "" };
const WORK = {
  id: "3", tipus: "Útépítés", munka: "híd", tervezett: true, napok_mulva: 1, ut: "2 elsőrendű főút", hely: "2. sz. út 30,0 km", irany: "mindkét irány",
  reszletek: ["40 km/h sebességkorlátozás"], szakaszok: [], kezdet: "2026.12.25.", vege: "2027.01.29.", hossz: "5 hét",
};

function hass(language, { road = [], kat = [], wrk = [] } = {}) {
  const states = {}, entities = {};
  for (const [key, items] of [["road_events", road], ["katved_events", kat], ["road_works", wrk]]) {
    const id = `sensor.${key}`;
    states[id] = { state: String(items.length), last_updated: "1", attributes: { items, ok: true, frissitve: "16:10" } };
    entities[id] = { entity_id: id, platform: "kozeli_esemenyek", translation_key: key, device_id: "d" };
  }
  return { states, entities, locale: { language } };
}

function card(config, data) {
  const element = window.document.createElement("kozeli-esemenyek-card");
  element.setConfig({ type: "custom:kozeli-esemenyek-card", ...config });
  element.hass = data;
  return element;
}

const lines = (element, selector) => [...element.shadowRoot.querySelectorAll(selector)].map((e) => e.textContent);
const ALL = { road: [ROAD], kat: [FIRE], wrk: [WORK] };

test("Hungarian texts are shown as they are", () => {
  const element = card({}, hass("hu", ALL));
  assert.deepEqual(lines(element, ".hd b"), ["Közeli események"]);
  assert.deepEqual(lines(element, ".t"), ["Baleset3,2 km-re", "Ég egy melléképület1 km-re", "Útépítés (híd)holnap kezdődik"]);
  assert.deepEqual(lines(element, "li"), [...ROAD.reszletek, FIRE.helyszin, ...WORK.reszletek]);
  assert.equal(lines(element, ".or").length, 0);
});

test("other languages get English", () => {
  const element = card({}, hass("de", ALL));
  assert.deepEqual(lines(element, ".hd b"), ["Nearby events"]);
  assert.deepEqual(lines(element, ".t"), ["Accident3.2 km away", "Fire1 km away", "Road construction (bridge)starts tomorrow"]);
  assert.deepEqual(lines(element, "li"), ["1 of 2 lanes closed", "Expected end: 24 Dec 18:30", "Speed limit 40 km/h"]);
  assert.deepEqual(lines(element, ".or"), ["Original reportAz árokba hajtott.", "Original reportÉg egy melléképületA Fő utcában."]);
  const [road, , work] = lines(element, ".m");
  assert.equal(road, "M1 motorwayM1 km 10.5–10.6➡️ towards Hegyeshalom (right side)🛣️ Road 8 km 1–20Started: 24 Dec 16:05");
  assert.equal(work, "2 main roadRoad 2 km 30.0↔️ both directions📅 25 Dec 2026 – 29 Jan 2027 · 5 weeks");
});

test("the original report can be hidden", () => {
  assert.equal(lines(card({ show_original: false }, hass("en", ALL)), ".or").length, 0);
});

test("the card follows a change of language", () => {
  const element = card({}, hass("hu", ALL));
  element.hass = hass("en", ALL);
  assert.deepEqual(lines(element, ".hd b"), ["Nearby events"]);
});

test("own title, and unknown words", () => {
  const odd = { ...ROAD, tipus: "constructor", reszletek: ['<img src=x onerror="alert(1)">'] };
  const element = card({ title: "Saját" }, hass("en", { road: [odd] }));
  assert.deepEqual(lines(element, ".hd b"), ["Saját"]);
  assert.deepEqual(lines(element, ".t"), ["constructor3.2 km away"]);
  assert.equal(element.shadowRoot.querySelectorAll("img").length, 0);
});

test("the editor and the card picker", () => {
  const Card = window.customElements.get("kozeli-esemenyek-card");
  const [picker] = window.customCards;
  for (const [language, name, label, fields] of [["hu", "Közeli események", "Cím", 9], ["en", "Nearby events (Hungary)", "Title", 10]]) {
    window.document.documentElement.lang = language;
    const form = Card.getConfigForm();
    assert.equal(form.computeLabel({ name: "title" }), label);
    assert.equal(form.schema.length, fields);
    assert.deepEqual([...form.schema].filter((s) => form.computeLabel(s) === s.name), []);
    assert.equal(picker.name, name);
  }
});
