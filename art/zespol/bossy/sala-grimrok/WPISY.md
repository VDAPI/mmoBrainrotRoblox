# Wpisy: bossy.sala-grimrok v2

Nic poza tym folderem nie zostało zmienione. Poniżej wszystko, czego potrzebuje wstawienie do gry.

## Co to jest
Komnata Grimroka, Wodza Goblinów (poziom 20, pierwszy boss). Podpis: **Tron-Bestia**, przyczajony potwór złożony ze
złupionych karawan. Tułów to wozy kupieckie postawione na sztorc, łapy to taran i pęki dyszli z pazurami z kłów, lewy bark
(z oczu gracza) to wielkie koło, prawy to skradziony miejski dzwon, żebra obejmują siedzisko, a głową jest olbrzymia
czaszka niedźwiedzia z żarem w oczach i paszczy. Grzywa to wachlarz zdobycznych włóczni w chłodnym świetle komina. Za
tronem palisada z brudnymi tarczami i postrzępionymi sztandarami, przy ścianach pomosty i cztery wieże: dwie całe, jedna
niższa o 8, jedna zawalona (po lewej od tronu). Na wschodzie i zachodzie galerie bębnów w ramie z kłów mamuta, pod stropem
trzy grube belki.

## Co zmieniła v2 (uwagi krytyka)
1. **Festyn zdjęty:** z 90 trójkątnych proporców zostało 7 podartych szmat na 2 linach przy tronie, plus szmaty na pomostach
   i wieżach. Dwie brudne barwy (#4D261A, #554D3F), o 40 % ciemniejsze niż w v1; granat i ochra o ok. 1/3.
2. **Czaszka:** nos to mały trójkąt (szerokość 2,9 → 1,75), wielkie skośne czarne oczodoły w kostnej oprawie, w każdym jeden
   mały żar, kły krótsze o ok. 25 %, żuchwa szersza o ok. 20 %, pysk krótszy.
3. **Łapa** tylko na 2 środkowych bębnach (`beben_lapa`). Sztandary i oparcie: ślady pazurów albo czaszka. Tarcze ciemne,
   co trzecia z drewna lub stali.
4. **Budżet:** patrz tabela; wieża 4 materiały, skrzynie 5, reszta powtarzanych ≤ 4.
5. **Symetria rozbita:** `wieza_ruina` na lewo od tronu, `wieza_niska` na południowym zachodzie, brak jednego pomostu przy ruinie,
   sztandary różnej długości, totemy obrócone o kilka stopni, 3 belki na y 43–50, końce w skale, nic z nich nie zwisa.

Sekrety: szroniasto-błękitny sztandar z białym szczytem (drugi od prawej, gra ok. (39, -119)) i pusty stojak na topór na kamieniu z
krasnoludzką runą (gra (29, 4, -100), na podeście na prawo od tronu).

## Układ i pliki
- Początek = środek walki, gra (0, 0, -10). Blender (x, y, z) → gra (x, z, -10 - y). Obrót: ten sam kąt wokół osi pionowej.
- `v2.glb`: 24 siatki, każda raz, w swoim pierwszym miejscu. `uklad.json`: wszystkie wstawienia (x, y, z gry i `yaw`) oraz
  światła. Przód każdego powtarzalnego elementu patrzy w grze na +Z (południe) przy `yaw` 0.
- `build.py` (całość), `stats.txt` (trójkąty, materiały, wynik kontroli kontraktu), `montage.py` (karta).

| Obiekt `grimrok_…` | Trójkąty | Materiały (= części) | Sztuk | Miejsce w grze (x, z) |
|---|---|---|---|---|
| `tron_cialo` | 2944 | 7 | 1 | (0, -116), y 4; tułów z wozów, łapy, żebra |
| `tron_czaszka` | 1456 | 4 | 1 | jak wyżej |
| `tron_grzywa` | 474 | 5 | 1 | jak wyżej; czubki włóczni ok. y 63 |
| `tron_ozdoby` | 1527 | 11 | 1 | jak wyżej; koła, dzwon, tarcze |
| `tron_siedzisko` | 631 | 7 | 1 | jak wyżej; siedzisko y ok. 12 |
| `podest` | 952 | 3 | 1 | (0, -116), schody do z ok. -89 |
| `sciana_e` | 2035 | 8 | 1 | łuk r 42 wokół (0, -102) |
| `sciana_w` | 2069 | 8 | 1 | jak wyżej |
| `sztandary` | 994 | 6 | 1 | 6 sztandarów na palisadzie, góra y 41, i 2 liny ze szmatami do grzywy (y > 30) |
| `galeria` | 748 | 4 | 2 | (±84,5, -10) |
| `beben` | 370 | 4 | 6 | (±92,5, -10), (±98, -24,4), (±98, 4,4), y 12 |
| `beben_lapa` | 22 | 1 | 2 | te same punkty co środkowe bębny (±92,5, -10) |
| `pomost` | 353 | 3 | 7 | promień 85,5 |
| `wieza` | 781 | 4 | 2 | promień 85,5, wschód, kąty ±35° |
| `wieza_niska` | 549 | 4 | 1 | promień 85,5, południowy zachód |
| `wieza_ruina` | 449 | 4 | 1 | promień 86, północny zachód |
| `totem` | 419 | 4 | 10 | promień 56, żaden na osi wejścia |
| `kosz_ognia` | 261 | 4 | 8 | (±31, -88), 4 przy wieżach, 2 na galeriach |
| `belki_stropu` | 360 | 3 | 1 | od ściany do ściany, y 43–50 |
| `lup_skrzynie` | 525 | 5 | 4 | pod pomostami, promień 82–85 |
| `lup_woz` | 799 | 4 | 4 | jak wyżej |
| `stojak` | 164 | 5 | 1 | (29, -100) |
| `kly_wejscia` | 460 | 4 | 1 | (0, 66) |
| `posadzka` | 238 | 3 | 1 | środek; ≤ 0,1 |

| Razem | Trójkąty | Części po rozbiciu na materiały |
|---|---|---|
| unikalne (do importu, 24 siatki) | 19 580 | 115 |
| w scenie (ze wszystkimi kopiami) | **34 669** (v1: 48 182) | **253** (v1: 560) |

Największa siatka 2944, cały tron 7 032.

## Teren (propozycja zmiany `Data/CaveShapes.dungeon_meadows`)
Dzisiejsza nisza (promień 20, wysokość 26) jest za mała na ten tron. Bez tej zmiany model się nie zmieści.
- arena (0, -10) r 86 → **90**, h 40 → **56**; nisza tronu → **(0, -102) r 46, h 54**;
- `chimney` nad tronem: ok. (0, -120) r 32, h do 72 (stąd chłodne światło za grzywą);
- taras tronu dy 4: dziś r 13 → owal ok. 36 × 25 wokół (0, -116) (np. trzy tarasy r 24: x -11, 0, 11);
- galerie: pokoje (±97, -10) r **29**, h 40; półki dy 12 jako dwa tarasy r 20 na stronę: (±107, -19) i (±107, -1).
- Arena r 74, pas wejścia, nisza wejścia, odrodzenie i stopy galerii (±80) bez zmian.
- Materiały terenu: ściany Rock #454C57 i Slate #3E4450, posadzka Ground #39322B (ciemna i spokojna pod telegrafy).

## Kolory i materiały
| Slot | Kolor | Materiał | Slot | Kolor | Materiał |
|---|---|---|---|---|---|
| drewno | #6A4E36 | Wood | drewno2 | #553D2B | Wood |
| drewno3 | #7D6146 | WoodPlanks | belki | #38291F | Wood |
| kosc | #CDBF9F | Limestone | kosc2 | #A39474 | Limestone |
| pustka | #17110E | SmoothPlastic | zelazo | #44454C | Metal |
| rdza | #74492F | CorrodedMetal | stal | #5A616A | Metal |
| braz | #8A6733 | Metal | patyna | #5F7A6C | CorrodedMetal |
| zloto | #C9A050 | Metal | lina | #93794F | Fabric |
| futro | #4B382B | Fabric | futro2 | #6B5644 | Fabric |
| skora | #9C8362 | Fabric | plotno | #554D3F | Fabric |
| rudy | #4D261A | Fabric | ochra | #66502C | Fabric |
| zielen | #343D2C | Fabric | granat | #222E46 | Fabric |
| szron | #7FA6BF | Fabric | szron2 | #B9CBD6 | Fabric |
| kamien | #565A60 | Slate | kamien2 | #44484F | Slate |
| popiol | #5A5148 | Ground | | | |

**Neon:** `zar` #FF6A1E (oczy, paszcza, kosze), `ogien` #FF9A3C, `plomien` #FFC26A, `runa` #6FB8FF. Żaden nie leży w promieniu 60.
**Światła (10 PointLight, w `uklad.json`):** 8 koszy ognia (dwa przy tronie zasięg 60, reszta 44), paszcza czaszki
(zasięg 30), chłodne światło komina za tronem (115, 166, 255 w przybliżeniu, zasięg 60). Kosze mogą migotać.

## Kolizja
- `totem`: tylko słup (walec r 1,3, wys. 14). Poroża i czaszki bez kolizji.
- Pudełka: `podest` (taras z terenu, schody jako rampa), łapy i tułów tronu, `galeria` (ściana do y 14), nogi `kosz_ognia`,
  słupy `wieza*` i `pomost` (ruina: jedno skośne pudełko), `lup_*`, `stojak`, podstawy `kly_wejscia`.
- Bez kolizji: czaszka, grzywa, żebra, sztandary, szmaty, belki stropu, płomienie, posadzka, drabiny (gracz nie wchodzi na piętra).
- Kontrola w `build.py`: w promieniu 50 nic między 0,1 a 35 (wyżej tylko belki stropu), pas wejścia |x| < 14 wolny do wysokości 28, a między totemami a promieniem 74 pusto. Wynik: ok.

## Co zastępuje w `Logic/CaveDress/GoblinThrone.luau`
- `totems` → `totem`, **bez ognia na szczycie** (neon w promieniu 60 przeszkadzał telegrafom); dwie pary przy osi
  odsunięte o 6°, żeby poroża nie wchodziły w pas wejścia i nie zasłaniały łap tronu.
- `throne` → wszystkie `tron_*`, `podest`, `sztandary`, `sciana_*`, `stojak` (sekrety przeniesione tutaj); slot
  `landmark:grimrokThrone` znika.
- `galleries` → `galeria` + `beben`; `walls` → `lup_*`, `pomost`, `wieza`, `wieza_niska`, `wieza_ruina`.
- Zostaje: krople z sufitu (`Kit.life drips`), dźwięk bębnów, punkty zeskoku goblinów.

## Kontrola treści
Bez krwi. Brak krzyży: stężenia rusztowań idą w jedną stronę, tarcze mają pas, ślad pazurów albo umbo, sztandary ślad pazurów
albo czaszkę zwierzęcia. Nic nie zwisa z ramienia słupa ani z belek stropu: dzwon leży na barku, kosze stoją na trzech nogach.

## Rendery
Kamera 1 stoi w (0, 14, 62), ale ma poziome pole widzenia ok. 74° (w grze jest szersze, więc tron zajmie mniej kadru).
Rendery mają dodane ziarno materiałów i lekką mgłę (w grze robią to materiały Roblox i Atmosphere); w GLB są czyste kolory.
W kadrze z góry zdjęte są sufit i belki stropu. Postacie, boss, gobliny i skała to tło (`TLO`), nie ma ich w GLB.

## v2a (R06, wersja w grze)
Uwagi krytyka: belka stropu y 43–50 stoi 20 bliżej wejścia (nie przecina włóczni), dwa północne totemy przy osi rozsunięte o kolejne 7°
(łapy tronu odsłonięte). Trójkąty i części bez zmian, kontrakt ok. `uklad.json` opisuje v2a. Do gry: `tools/kit/boss_halls.py`.
