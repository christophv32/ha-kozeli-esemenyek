# Közeli események – Home Assistant integráció

[In English](#in-english)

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

- **Útinform:** a balesetek mellett a hirtelen akadályokat is mutatja (akadályozó jármű, hatósági intézkedés, lezárás stb.). Az útépítéseket, karbantartásokat, rendezvényeket és a 3 napnál régebbi korlátozásokat nem, mert azok nem hírek. Az útépítések és karbantartások a figyelt útszakaszokra [külön bekapcsolhatók](#útépítések-és-karbantartások). A beállításoknál kérheted, hogy csak a balesetek jelenjenek meg.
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
| Figyelt útszakaszok | Nem kötelező. Bármelyik út bármelyik szakasza, akárhol az országban ([részletek](#útszakaszok-figyelése)) |
| Útépítések és karbantartások is | Alapból kikapcsolva. A figyelt útszakaszok folyamatban lévő és tervezett munkái ([részletek](#útépítések-és-karbantartások)) |
| Az útmunka legalább ennyi napig tartson | Alapérték 2, a rövidebb munkákat nem mutatja. 0 = mindet |
| Nem baleseti akadályok is | Ha kikapcsolod, az Útinformról csak a balesetek jönnek |
| Frissítés gyakorisága | 5–60 perc, alapérték 5 |

Több helyet is figyelhetsz: add hozzá az integrációt többször, más-más ponttal. A beállítások utólag is módosíthatók a **Configure** gombbal.

## Útszakaszok figyelése

A környékeden kívül **bármelyik magyar autópályát, autóutat és számozott utat** is figyelheted, akárhol az országban: a teljes utat vagy csak egy szakaszát. Hasznos, ha rendszeresen ingázol valahol, vagy utazás előtt állsz.

### Hol kell beállítani?

1. **Beállítások → Eszközök és szolgáltatások → Közeli események → Konfigurálás** (fogaskerék). Új telepítésnél ugyanez a mező már a hozzáadáskor megjelenik.
2. A **Források** között legyen bejelölve az Útinform.
3. Nyomd meg a **Figyelt útszakaszok hozzáadása** gombot, és írd be az első utat a megjelenő sorba. A gombbal újabb sorokat nyithatsz. **Egy sorba egy út kerül**, a sorok száma nincs korlátozva.
4. Nyomd meg a **Mehet** gombot. Megjelenik az **Útszakasz események** szenzor.

<img src="images/utszakasz-beallitas.png" alt="Figyelt útszakaszok megadása a beállításoknál" width="480">

### Mit írj a mezőbe?

A formátum: `Név: út kezdő_km-záró_km`. A név és a kilométer elhagyható.

| Ezt írd be | Ezt figyeli |
| --- | --- |
| `M7` | A teljes M7-est |
| `M7 0-110` | Az M7-est a 0. és a 110. km között |
| `Siófok–Budapest: M7 0-110` | Ugyanazt, saját névvel |
| `M1 15-60` | Az M1-est a 15. és a 60. km között |
| `2 20-60` | A 2-es főutat a 20. és a 60. km között |
| `8` | A teljes 8-as főutat |

Az autópályák és autóutak elé kell az **M** betű: az `M7` az autópálya, a `7` a 7-es főút.

A számok **kilométerszelvények**, nem távolságok. Az út menti kilométertáblákon találod őket, vagy az Útinform térképén, ha egy eseményre kattintasz. A sorrend mindegy, a `110-0` ugyanaz, mint a `0-110`.

### Autópályák és autóutak

Bármelyik megadható, például:

| Út | Hol van |
| --- | --- |
| `M0` | Budapest körgyűrű |
| `M1` | Budapest – Győr – Hegyeshalom |
| `M15` | Levél – Rajka |
| `M19` | Győr |
| `M2` | Budapest – Vác |
| `M25` | Füzesabony – Eger |
| `M3` | Budapest – Nyíregyháza – Vásárosnamény |
| `M30` | M3 – Miskolc – Tornyosnémeti |
| `M31` | M0 – Gödöllő (M3) |
| `M35` | Görbeháza – Debrecen – Berettyóújfalu |
| `M4` | Budapest – Kisújszállás, Berettyóújfalu – Nagykereki |
| `M43` | Szeged – Nagylak |
| `M44` | Kecskemét – Békéscsaba |
| `M5` | Budapest – Kecskemét – Szeged – Röszke |
| `M6` | Budapest – Dunaújváros – Szekszárd – Bóly – országhatár |
| `M60` | Bóly – Pécs |
| `M7` | Budapest – Székesfehérvár – Siófok – Letenye |
| `M70` | Letenye – Tornyiszentmiklós |
| `M76` | M7 Hollád – Fenékpuszta |
| `M85` | Győr – Csorna – Sopron |
| `M86` | Szombathely – Csorna – Mosonmagyaróvár |

A lista nem teljes. Ami nincs benne (pl. `M8`, `M9`, `M51`), az is működik, mert az integráció az Útinformtól kapott útszámot figyeli.

Ha az összes nagy autópálya érdekel, vedd fel őket külön sorokban:

```text
M0
M1
M3
M5
M6
M7
```

### Tudnivalók

- A szakaszokra a beállított sugár nem vonatkozik, és mindkét menetirányt figyeli. Az eseményeknél látszik, melyik oldalon vannak.
- Az útépítések és karbantartások alapból itt sem jelennek meg, de [bekapcsolhatók](#útépítések-és-karbantartások).
- A csomópontok fel- és lehajtóinak, valamint a pihenőhelyeknek saját útszámuk van az Útinformnál, ezért ezek eseményei nem tartoznak az autópályához.
- A találatok külön szenzorba kerülnek, így a „Baleset a közelben” továbbra is csak a környékedről szól.
- A kártyán maguktól megjelennek:

<img src="images/utszakasz-kartya.png" alt="Útszakasz események a kártyán" width="480">

## Útépítések és karbantartások

Ha előre tudni szeretnéd, hol fogják feltúrni az utadat: a figyelt útszakaszokon a **folyamatban lévő** és az **előre bejelentett** munkákat is mutatja, kezdéssel, véggel és időtartammal.

1. Adj meg legalább egy [figyelt útszakaszt](#útszakaszok-figyelése).
2. Ugyanitt kapcsold be az **Útépítések és karbantartások is a figyelt útszakaszokon** kapcsolót.
3. Állítsd be, legalább hány napos munkák érdekelnek. Alapból 2, így az egynapos kátyúzások kimaradnak. Ha csak a nagy felújításokra vagy kíváncsi, írj be például 14-et.
4. Nyomd meg a **Mehet** gombot.

<img src="images/utmunkak-beallitas.png" alt="Útépítések és karbantartások bekapcsolása a beállításoknál" width="480">

Az útmunkák maguktól megjelennek a kártyán, a balesetek és akadályok alatt. Ha [külön kártyán](#útmunkák-külön-kártyán) szeretnéd őket, azt is lehet.

<img src="images/utmunkak-kartya.png" alt="Balesetek és útmunkák egy kártyán" width="480">

- Elöl vannak a tervezett munkák, a leghamarabb kezdődővel, utána a folyamatban lévők, a legfrissebbel.
- Azt mutatja, amit az Útinform közzétesz. Egy részüket hetekkel előre kiírják, sokat viszont csak a kezdés napján.
- Kiírja, **melyik oldalon** dolgoznak, a célvárossal együtt, pl. „Hegyeshalom felé (jobb oldal)”. A jobb oldal az, amerre a kilométerszámok nőnek. Ha az Útinform mindkét oldalt megadja, „mindkét irány” szerepel.
- Ha ugyanazt a munkát ugyanarra az oldalra többször is felvették, egynek mutatja.
- A balesetekről szóló értesítésbe nem szól bele, saját eseménye van ([példa](#értesítés-új-útmunkáról)).

## Entitások

| Entitás | Állapot | Attribútumok |
| --- | --- | --- |
| `sensor.kozeli_esemenyek_kozuti_esemenyek` | Közeli közúti események száma | `items` (lista), `ids`, `balesetek`, `frissitve`, `ok`, `hiba` |
| `sensor.kozeli_esemenyek_utszakasz_esemenyek` | Események száma a figyelt útszakaszokon (csak ha adtál meg szakaszt) | mint az előző, plusz `szakaszok` (darabszám szakaszonként) |
| `sensor.kozeli_esemenyek_utmunkak` | Útmunkák száma a figyelt útszakaszokon (csak ha bekapcsoltad) | `items`, `ids`, `tervezett`, `folyamatban`, `szakaszok`, `frissitve`, `ok`, `hiba` |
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
irany: Hegyeshalom felé (jobb oldal)   # vagy „mindkét irány”
reszletek: [baleset-helyszínelés, 1 sáv lezárva (3 sávból), várható vége 22:30]
leiras: baleset-helyszínelés · 1 sáv lezárva (3 sávból) · várható vége 22:30
szakaszok: []   # a figyelt útszakaszok, amelyekre esik
tav_km: 6.8
kezdet: 01.15. 20:40
terkep: https://www.google.com/maps/search/?api=1&query=…
link: https://www.utinform.hu/hu/map?…
```

## Kártya

> **Nem látod a kártyát?** Előbb az integrációt kell hozzáadni a **Beállítások → Eszközök és szolgáltatások** alatt, a HACS csak letölti. Utána frissítsd az oldalt, telefonon zárd be és nyisd meg az alkalmazást. A kártya magától bekerül a **Beállítások → Irányítópultok → ⋮ → Erőforrások** közé. Ha az erőforrásaidat YAML-ban vezeted, neked kell felvenned: `/kozeli_esemenyek/kozeli-esemenyek-card.js`, típusa `module`.

A kártyaválasztóban **Közeli események** néven találod, és a szerkesztőjében minden fontos beállítás kattintással megadható. YAML-ban ennyi elég:

```yaml
type: custom:kozeli-esemenyek-card
```

Alapból **minden egy kártyán van**: a közeli események, a figyelt útszakaszok és az útmunkák. A szenzorokat magától megtalálja, és csak azt mutatja, amit az integrációnál bekapcsoltál.

### Útmunkák külön kártyán

A kártya szerkesztőjében az **Útmunkák** választóval állítható:

<img src="images/kartya-szerkeszto.png" alt="Az Útmunkák választó a kártya szerkesztőjében" width="640">

1. A meglévő kártyán válaszd a **Külön kártyán** lehetőséget.
2. Adj hozzá egy második **Közeli események** kártyát, és ott válaszd a **Csak útmunkák** lehetőséget.

YAML-ban:

```yaml
type: custom:kozeli-esemenyek-card
works: separate   # ezen nem látszanak az útmunkák
```

```yaml
type: custom:kozeli-esemenyek-card
works: only       # ezen csak az útmunkák látszanak
```

### A kártya beállításai

| Opció | Alapérték | Leírás |
| --- | --- | --- |
| `works` | `same` | Útmunkák: `same` = ezen a kártyán, `separate` = itt nem látszanak, `only` = csak az útmunkák |
| `entity` | automatikus | Közúti események szenzor. Több figyelt helynél add meg, melyiket mutassa |
| `katved_entity` | automatikus | Katasztrófavédelmi szenzor. Ha az `entity` meg van adva, ezt is add meg |
| `segment_entity` | automatikus | Útszakasz szenzor |
| `works_entity` | automatikus | Útmunkák szenzor |
| `title` | `Közeli események` / `Útmunkák` | Fejléc |
| `max_items` | `5` | Ennyi eseményt mutat, a többit „+N további” sorral jelzi |
| `max_works` | `5` | Ennyi útmunkát mutat |
| `show_links` | `true` | Térkép / Útinform / Katasztrófavédelem gombok |
| `show_original` | `true` | Csak nem magyar felületen: a források magyar szövege is látszik, „Original report” felirattal |
| `hide_when_empty` | `false` | Ha nincs esemény, a kártya eltűnik |
| `style` | `default` | `glass` = áttetsző, elmosott háttér |
| `glass_opacity` | `0.1` | Üveg stílusnál a kártya fehér rétegének átlátszósága (0–1) |
| `glass_blur` | `18` | Üveg stílusnál a háttér elmosása pixelben |

### Nyelv

A kártya a Home Assistant-profilod nyelvét követi: magyar felületen magyar, minden más nyelven angol. A szenzorok attribútumai és az események adatai mindig magyarok, így az automatizmusaid nem változnak.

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

Minden új eseménynél az integráció kibocsát egy `kozeli_esemenyek_uj_esemeny` eseményt (induláskor a már meglévőkre nem). Az adatai között ott van a `forras` (`utinform` / `szakasz` / `katved`), a `baleset` (true/false) és az esemény összes mezője. Ha egy esemény a közeledben és figyelt szakaszon is van, csak egyszer jön, `utinform` forrással; a `szakaszok` mező ilyenkor is ki van töltve. Ha csak a szakaszokról kérsz értesítést, add az `event_data` alá: `forras: szakasz`.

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

## Értesítés új útmunkáról

Ha egy figyelt szakaszra új munkát írnak ki, az integráció `kozeli_esemenyek_uj_utmunka` eseményt bocsát ki (induláskor a már meglévőkre nem).

```yaml
alias: Új útmunka – értesítés
triggers:
  - trigger: event
    event_type: kozeli_esemenyek_uj_utmunka
actions:
  - action: notify.mobile_app_telefonod
    data:
      title: "🚧 {{ trigger.event.data.tipus }} – {{ trigger.event.data.hely }}"
      message: >-
        {{ trigger.event.data.irany ~ ', ' if trigger.event.data.irany }}{{ trigger.event.data.kezdet }} – {{ trigger.event.data.vege or '?' }}
        {{ '(' ~ trigger.event.data.hossz ~ ')' if trigger.event.data.hossz }}
      data:
        url: "{{ trigger.event.data.link }}"
mode: queued
```

## In English

This integration shows **road accidents and obstructions** in Hungary near you, from [Útinform](https://www.utinform.hu/), and **disaster-management events** (fires, technical rescues) from the [disaster management's event map](https://www.katasztrofavedelem.hu/modules/vesz/esemenyterkep). It can also watch any motorway or numbered road in the country, including its road works. It is not an official integration.

1. HACS → ⋮ → **Custom repositories** → `https://github.com/christophv32/ha-kozeli-esemenyek`, type **Integration**. Download it, and restart Home Assistant.
2. **Settings → Devices & services → Add integration → Közeli események**
3. Add the **Nearby events (Hungary)** card to a dashboard.

The settings and the card follow the language of your Home Assistant profile: Hungarian, or English for every other language. The sources publish their reports only in Hungarian: the card shows these as "Original report", and `show_original: false` hides them. The attributes of the sensors and the data of the events are always in Hungarian.

The English translation of the card was made by [@bricktopm](https://github.com/bricktopm). Thank you!

## Fejlesztés

```bash
pip install pytest-homeassistant-custom-component home-assistant-frontend
python -m pytest tests
```

## Licenc

MIT
