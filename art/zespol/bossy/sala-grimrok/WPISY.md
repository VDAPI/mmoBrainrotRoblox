# Wpisy: bossy.sala-grimrok v1

Nic poza tym folderem nie zostało zmienione. Poniżej wszystko, czego potrzebuje wstawienie do gry.

## Co to jest
Komnata Grimroka, Wodza Goblinów (poziom 20, pierwszy boss). Podpis: **Tron-Bestia**, przyczajony potwór złożony ze
złupionych karawan. Tułów to wozy kupieckie postawione na sztorc, łapy to taran i pęki dyszli z pazurami z kłów, lewy bark
(z oczu gracza) to wielkie koło, prawy to skradziony miejski dzwon, żebra obejmują siedzisko, a głową jest olbrzymia
czaszka niedźwiedzia z żarem w oczach i paszczy. Grzywa to wachlarz zdobycznych włóczni w chłodnym świetle komina. Za
tronem palisada z tarczami straży i sztandarami, przy ścianach pomosty i wieże z drabinami (piętra +12 i +24), na wschodzie
i zachodzie galerie bębnów w ramie z kłów mamuta.

Sekrety: szroniasto-błękitny sztandar z białym szczytem (drugi od prawej, gra ok. (39, -119)) i pusty stojak na topór na kamieniu z
krasnoludzką runą (gra (29, 4, -100), na podeście na prawo od tronu).

## Układ i pliki
- Początek = środek walki, gra (0, 0, -10). Blender (x, y, z) → gra (x, z, -10 - y). Obrót: ten sam kąt wokół osi pionowej.
- `v1.glb`: 24 siatki, każda raz, w swoim pierwszym miejscu. `uklad.json`: wszystkie wstawienia (x, y, z gry i `yaw`) oraz
  światła. Przód każdego powtarzalnego elementu patrzy w grze na +Z (południe) przy `yaw` 0.
- `build.py` (całość), `stats.txt` (trójkąty, materiały, wynik kontroli kontraktu), `montage.py` (karta).

| Obiekt `grimrok_…` | Trójkąty | Sztuk | Miejsce w grze (x, z) |
|---|---|---|---|
| `tron_wozy`, `tron_lapy`, `tron_zebra` | 1552, 856, 750 | 1 | (0, -116), y 4 |
| `tron_czaszka`, `tron_grzywa` | 1978, 654 | 1 | jak wyżej; czubki włóczni ok. y 63 |
| `tron_ozdoby` (koła, dzwon, tarcze), `tron_siedzisko` | 1726, 781 | 1 | jak wyżej; siedzisko y ok. 12 |
| `podest` (palisada tarasu, schody, podłoga) | 952 | 1 | (0, -116), schody do z ok. -89 |
| `sciana_e`, `sciana_w` (palisada z tarczami) | 2594, 2421 | 1 | łuk r 42 wokół (0, -102) |
| `sztandary` (6, w tym błękitny) | 880 | 1 | na palisadzie, góra y 41 |
| `galeria` (oblicowanie półki, deski, kły) | 836 | 2 | (±84,5, -10) |
| `beben` | 470 | 6 | (±92,5, -10), (±98, -24,4), (±98, 4,4), y 12 |
| `pomost` (+12) | 645 | 8 | promień 85,5 |
| `wieza` (+12, +24, dach) | 1133 | 4 | promień 85,5, kąty ±35° i ±145° |
| `totem` | 638 | 10 | promień 56, żaden na osi wejścia |
| `kosz_ognia` | 444 | 8 | (±31, -88), 4 przy wieżach, 2 na galeriach |
| `proporce`, `liny_lupow` | 98, 304 | 8, 1 | przy ścianach y 22; od wież do tronu y 30–48 |
| `lup_skrzynie`, `lup_woz` | 812, 931 | 4, 4 | pod pomostami, promień 82–85 |
| `stojak`, `kly_wejscia`, `posadzka` | 164, 460, 238 | 1 | (29, -100); (0, 66); posadzka ≤ 0,1 |

Razem 22 317 trójkątów w 24 siatkach (limit 35 000 / 24, największa 2594). **Po wstawieniu wszystkich powtórzeń w kadrze
jest do 48 182.** Gdyby na telefonie było za dużo: zdjąć 4 południowe `pomost` i 2 południowe `wieza` (ok. 4 800 mniej).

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
| rdza | #74492F | CorrodedMetal | stal | #6F7780 | Metal |
| braz | #A67C3C | Metal | patyna | #5F7A6C | CorrodedMetal |
| zloto | #C9A050 | Metal | lina | #93794F | Fabric |
| futro | #4B382B | Fabric | futro2 | #6B5644 | Fabric |
| skora | #C0A37C | Fabric | plotno | #8D8069 | Fabric |
| rudy | #80402A | Fabric | ochra | #9A7434 | Fabric |
| zielen | #46543A | Fabric | granat | #2C3D5E | Fabric |
| szron | #9FC8E0 | Fabric | szron2 | #DCEBF4 | Fabric |
| kamien | #565A60 | Slate | kamien2 | #44484F | Slate |
| popiol | #5A5148 | Ground | | | |

**Neon:** `zar` #FF6A1E (oczy, paszcza, kosze), `ogien` #FF9A3C, `plomien` #FFC26A, `runa` #6FB8FF. Żaden nie leży w promieniu 60.
**Światła (10 PointLight, w `uklad.json`):** 8 koszy ognia (dwa przy tronie zasięg 60, reszta 44), paszcza czaszki
(zasięg 30), chłodne światło komina za tronem (115, 166, 255 w przybliżeniu, zasięg 60). Kosze mogą migotać.

## Kolizja
- `totem`: tylko słup (walec r 1,3, wys. 14). Poroża i czaszki bez kolizji.
- Pudełka: `podest` (taras z terenu, schody jako rampa), łapy i tułów tronu, `galeria` (ściana do y 14), nogi `kosz_ognia`,
  słupy `wieza` i `pomost`, `lup_*`, `stojak`, podstawy `kly_wejscia`.
- Bez kolizji: czaszka, grzywa, żebra, sztandary, proporce, liny, płomienie, posadzka, drabiny (gracz nie wchodzi na piętra).
- Kontrola w `build.py`: w promieniu 50 nic powyżej 0,1, pas wejścia |x| < 14 wolny do wysokości 28, a między totemami a promieniem 74 pusto. Wynik: ok.

## Co zastępuje w `Logic/CaveDress/GoblinThrone.luau`
- `totems` → `totem`, **bez ognia na szczycie** (neon w promieniu 60 przeszkadzał telegrafom); dwie pary przy osi
  odsunięte o 6°, żeby poroża nie wchodziły w pas wejścia i nie zasłaniały łap tronu.
- `throne` → wszystkie `tron_*`, `podest`, `sztandary`, `sciana_*`, `stojak` (sekrety przeniesione tutaj); slot
  `landmark:grimrokThrone` znika.
- `galleries` → `galeria` + `beben`; `walls` → `lup_*`, `pomost`, `wieza`.
- Zostaje: krople z sufitu (`Kit.life drips`), dźwięk bębnów, punkty zeskoku goblinów.

## Kontrola treści
Bez krwi. Brak krzyży: stężenia rusztowań idą w jedną stronę, tarcze mają pas, ślad pazurów albo umbo, sztandary łapę
niedźwiedzia. Nic nie zwisa z ramienia słupa: dzwon leży na barku, kosze stoją na trzech nogach.

## Rendery
Kamera 1 stoi w (0, 14, 62), ale ma poziome pole widzenia ok. 74° (w grze jest szersze, więc tron zajmie mniej kadru).
Rendery mają dodane ziarno materiałów i lekką mgłę (w grze robią to materiały Roblox i Atmosphere); w GLB są czyste kolory.
Postacie, boss, gobliny i skała to tło (`TLO`), nie ma ich w GLB.
