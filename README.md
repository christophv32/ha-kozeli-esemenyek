# Közeli események – Home Assistant integráció

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![Validate](https://github.com/christophv32/ha-kozeli-esemenyek/actions/workflows/validate.yml/badge.svg)](https://github.com/christophv32/ha-kozeli-esemenyek/actions/workflows/validate.yml)

Mutatja a közeledben lévő **közúti baleseteket és forgalmi akadályokat** az [Útinform](https://www.utinform.hu/) alapján, és a **katasztrófavédelmi eseményeket** (tűzeset, műszaki mentés stb.) a [katasztrófavédelem eseménytérképéről](https://www.katasztrofavedelem.hu/modules/vesz/esemenyterkep). Kapsz hozzá egy dashboard-kártyát külön telepítés nélkül, és egy eseményt, amire értesítést tudsz kötni, ha új baleset történik a közelben.

<p>
  <img src="images/card.png" alt="Alap stílus" width="44%">
  <img src="images/card-glass.png" alt="style: glass" width="49%">
</p>

Üveghatású, áttetsző változatban is kérheted: `style: glass` ([részletek](#üveg-stílus)).

> ⚠️ **Nem hivatalos integráció.** Sem az Útinformhoz (Magyar Közút), sem a katasztrófavédelemhez nem kötődik. A nyilvános weboldalak adatait használja, amelyek bármikor megváltozhatnak. Legfeljebb 5 percenként frissít. Ha bármelyik üzemeltető kéri, a projektet leveszem.

## Adatvédelem

- **A helyed nem megy ki sehova.** Az integráció az országos eseménylistát tölti le, és a szűrést a saját Home Assistantedben végzi. Az Útinform és a katasztrófavédelem nem kapja meg, hol laksz.
- Alapból a Home Assistantben beállított **otthoni helyet** használja, és ilyenkor koordinátát sem tárol. Ha máshol szeretnéd figyelni (pl. munkahely, nyaraló), a beállításoknál térképen választhatsz pontot.
- A kártya és az eseményadatok csak távolságot mutatnak tőled, a saját helyedet nem.

## Tudnivalók

- **Útinform:** a balesetek mellett a hirtelen akadályokat is mutatja (akadályozó jármű, hatósági intézkedés, lezárás stb.). Az útépítéseket, karbantartásokat, rendezvényeket és a 3 napnál régebbi korlátozásokat nem, mert azok nem hírek. A beállításoknál kérheted, hogy csak a balesetek jelenjenek meg.
- **Összevonás:** ugyanazon az úton, egymástól legfeljebb 0,5 km-re lévő bejegyzéseket egy eseményként mutatja. Így egy baleset és a helyszínelése egy kártyán jelenik meg (pl. „1. sz. út 10,5–10,6 km”), a részletek pedig közös listába kerülnek.
- **Elfelejtett bejegyzések:** ha egy baleset 3 órája nem frissült, és nincs megadott vége, vagy egy esemény várható vége több mint fél órája elmúlt, nem mutatja.
- **Katasztrófavédelem:** a leírásból kiszűri a kivonuló egységekről szóló mondatokat, és a helyszínre vonatkozó részt hagyja meg.

## Telepítés

### HACS-szal (ajánlott)

1. HACS → jobb felső ⋮ menü → **Custom repositories**
2. Repository: `https://github.com/christophv32/ha-kozeli-esemenyek`, Type: **Integration**
3. Keresd meg a **Közeli események**-t, és telepítsd.
4. Indítsd újra a Home Assistantet.

### Kézzel

Másold a `custom_components/kozeli_esemenyek` mappát a Home Assistant `config/custom_components/` mappájába, majd indítsd újra.

## Beállítás

**Settings → Devices & services → Add integration → Közeli események**

| Mező | Leírás |
| --- | --- |
| Az otthon helyét használja | Alapból bekapcsolva: a Home Assistant otthoni helyét figyeli, és nem tárol koordinátát |
| Másik hely | Térképen választható pont, ha az előző kapcsoló ki van kapcsolva |
| Források | Útinform és/vagy Katasztrófavédelem |
| Közúti események sugara | Km-ben, alapérték 15 |
| Katasztrófavédelmi események sugara | Km-ben, alapérték 7 |
| Nem baleseti akadályok is | Ha kikapcsolod, az Útinformról csak a balesetek jönnek |
| Frissítés gyakorisága | 5–60 perc, alapérték 5 |

Több helyet is figyelhetsz: add hozzá az integrációt többször, más-más ponttal. A beállítások utólag is módosíthatók a **Configure** gombbal.

## Entitások

| Entitás | Állapot | Attribútumok |
| --- | --- | --- |
| `sensor.kozeli_esemenyek_kozuti_esemenyek` | Közeli közúti események száma | `items` (lista), `ids`, `balesetek`, `frissitve`, `ok`, `hiba` |
| `sensor.kozeli_esemenyek_katasztrofavedelmi_esemenyek` | Közeli katasztrófavédelmi események száma | `items`, `ids`, `frissitve`, `ok`, `hiba` |
| `binary_sensor.kozeli_esemenyek_baleset_a_kozelben` | `on`, ha van baleset a sugáron belül | `darab`, `legkozelebbi`, `tav_km` |

Angol nyelvű Home Assistantben az entitásnevek angolul jönnek létre (pl. `sensor.kozeli_esemenyek_road_events`).

Egy közúti esemény az `items` listában:

```yaml
id: "a1b2…"
tipus: Baleset
baleset: true
ut: M1 autópálya /Budapest - Győr/
hely: 1. sz. út 10,5–10,6 km
reszletek: [baleset-helyszínelés, 1 sáv lezárva (3 sávból), várható vége 22:30]
leiras: baleset-helyszínelés · 1 sáv lezárva (3 sávból) · várható vége 22:30
tav_km: 6.8
kezdet: 01.15. 20:40
terkep: https://www.google.com/maps/search/?api=1&query=…
link: https://www.utinform.hu/hu/map?…
```

## Kártya

A kártya automatikusan betöltődik, nem kell külön erőforrásként felvenni. A kártyaválasztóban **Közeli események** néven találod, vagy YAML-ban:

```yaml
type: custom:kozeli-esemenyek-card
entity: sensor.kozeli_esemenyek_kozuti_esemenyek
katved_entity: sensor.kozeli_esemenyek_katasztrofavedelmi_esemenyek
```

| Opció | Alapérték | Leírás |
| --- | --- | --- |
| `entity` | – | Közúti események szenzor |
| `katved_entity` | – | Katasztrófavédelmi szenzor (opcionális) |
| `title` | `Közeli események` | Fejléc |
| `max_items` | `5` | Ennyi eseményt mutat, a többit „+N további” sorral jelzi |
| `show_links` | `true` | Térkép / Útinform / Katasztrófavédelem gombok |
| `hide_when_empty` | `false` | Ha nincs esemény, a kártya eltűnik |
| `style` | `default` | `glass` = áttetsző, elmosott háttér |
| `glass_opacity` | `0.1` | Üveg stílusnál a kártya fehér rétegének átlátszósága (0–1) |
| `glass_blur` | `18` | Üveg stílusnál a háttér elmosása pixelben |

### Üveg stílus

Áttetsző kártya, amin átlátszik és elmosódik a dashboard háttérképe. Háttérképes nézetben mutat a legjobban.

```yaml
type: custom:kozeli-esemenyek-card
entity: sensor.kozeli_esemenyek_kozuti_esemenyek
katved_entity: sensor.kozeli_esemenyek_katasztrofavedelmi_esemenyek
style: glass
glass_opacity: 0.12
glass_blur: 20
```

A szöveg üveg stílusnál fehér, ezért világos, egyszínű háttér előtt kevésbé olvasható.

## Értesítés új balesetről

Minden új eseménynél az integráció kibocsát egy `kozeli_esemenyek_uj_esemeny` eseményt (induláskor a már meglévőkre nem). Az adatai között ott van a `forras` (`utinform` / `katved`), a `baleset` (true/false) és az esemény összes mezője.

```yaml
alias: Baleset a közelben – értesítés
triggers:
  - trigger: event
    event_type: kozeli_esemenyek_uj_esemeny
    event_data:
      baleset: true
actions:
  - action: notify.mobile_app_telefonod
    data:
      title: "💥 Baleset – {{ trigger.event.data.hely or trigger.event.data.cim }}"
      message: >-
        {{ trigger.event.data.ut or trigger.event.data.tipus }}
        {{ '– ' ~ trigger.event.data.leiras if trigger.event.data.leiras }}
        ({{ trigger.event.data.tav_km | string | replace('.', ',') }} km)
      data:
        url: "{{ trigger.event.data.link }}"
mode: queued
```

## Fejlesztés

```bash
pip install pytest-homeassistant-custom-component home-assistant-frontend
python -m pytest tests
```

## Licenc

MIT
