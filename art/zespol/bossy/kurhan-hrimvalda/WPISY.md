# Wpisy do plików wspólnych: bossy.kurhan-hrimvalda v5

Nic w `src/` nie zmieniałem. Właściciel o v3 (0): „Znacznie wieksze, bo to duzy boss”. Dane gry z gałęzi `wt/gra` (2026-12-23).

## Model
- `v5.glb`: Y w górę, 1 j. = 1 stud, **44 897 trójkątów** z kopiami (unikalnych 21 205), **205 części**, **19 siatek**, największa 3 523. Bez tekstur.
  Obrys w grze x 408…992, z 62…549 (na wschodzie ostatnie 150 st. to głazy na wzgórzu za kurhanem), wys. 392.
- Nazwa: `world_hrimvald_barrow_01`, `role = "landmark"`. Nie ma w nim gruntu, bossa, graczy ani sąsiadów z renderów.
- Budowa: `lune run teren.luau > teren.csv` (w kopii najnowszej gry), `python3 build.py`, `python3 build.py --old v3 --ver v5_v3 --shots 7`, `python3 montage.py`.

- v5 względem v4: rozmiar, położenie i teren bez zmian. Tron króla, brama i siedziska z ciosanych bloków z reliefem, 20 zamiast 35 `kry`, bez kryształów przy głównym wejściu,
  ściany niewidoczne z żadnej strony usunięte. **Importować v5: pliki v1–v4 nie miały zapisanych kolorów kamienia, śniegu i lodu** (w GLB były białe).

| | v3 | v4 i v5 |
|---|---|---|
| plac (płaski i pusty) | promień 78 | **promień 135, średnica 270** |
| tron króla / pozostałe | 216 / 93–136 | **392** / 128–240 |
| liczba tronów | 7 | 9 (król, 8 w kręgu, w tym jeden pęknięty) |
| brama w świetle | 76 × 66 | **108 × 120**; między lodowymi zębami 104 wys., próg z lodu 13 (Hrimvald 68 × ok. 50 przechodzi) |
| wejście główne / boczne w świetle | 40 / 25 | **62** / 52 (południe), 50 (północ) |
| hołdownicy (klęcząc) | 14–18 | 38 i 31 przy głównym, 27 przy bocznych |

## Rozmieszczenie
- **`at = { x = 680, z = 304 }`, `rot = 112`**, podłoga `ground.y = 32`. Gra x = 680 + 0,375 bx + 0,927 by, z = 304 + 0,927 bx − 0,375 by.
- Główne wejście patrzy na zakręt drogi znad jeziora (400, 462). Kurhan stoi w stopie wschodnich gór na brzegu mapy.
- Trony (gra x, z; szczyt): przy wejściu (564, 426), (512, 297) 128; (622, 467), (526, 227) 170; (704, 477) 210, pęknięty (577, 163);
  obok króla (837, 381), (740, 140) 240; król (862, 231) 392.

### Czy się mieści (±800)
Plac: x 545…815, więc wystaje 15 st. za kwadrat ±800, ale nie za ląd: brzeg gór (`rim.outline`) biegnie tu po x 790–852. Trony i kurhan stoją w górach.
Bliżej zachodu się nie da bez ruszania sąsiadów: przy (490, 360) krąg wchodzi w Twierdzę (jej mur do x 424) i na drogę znad jeziora,
a przy x < 660 północny krąg nachodzi na Ołtarze Ofiarne (618, 104) i południowy na mur Lodowej Strażnicy (z 518).

| Sąsiad | Od środka | Najbliższa bryła kurhanu | Co zrobić |
|---|---|---|---|
| Smocza Świątynia, model (614, −136) | 381 | > 150 | nic |
| Ołtarze Ofiarne (618, 104) | 209 | 13 (misa) od środka | zostają: stoją na skraju północnego wejścia; tarasy Świątyni od z 164 ścięte pod plac |
| kryjówka `buriedcamp` (546, 50) | 287 | 35 | nic |
| odrodzenie (690, 44) / (437, 44) | 260 / 356 | 18 / > 100 | nic |
| Lodowa Strażnica, mur (616, 518) | 224 | **15** | budynek zostaje; patrz droga patrolowa |
| Twierdza Lodowych Olbrzymów, mur (424, 200) | 274 | 41 (skała przy (407, 279): 16) | nic |
| Grań Południowa | – | – | odchudzić koniec (niżej); szczyt 116 za Twierdzą zostaje |
| droga znad jeziora | 281 | 21 od osi | nic |
| **droga patrolowa, odcinek z 476** | 172 | wchodził pod trony | usunąć północny bok (niżej) |
| przyjścia (454, 494), (405, 465) | 295 / 319 | 23 / > 50 | nic |
| portale na zachodzie | > 1500 | – | nic |
| jaskinia Serce Lodowca (745, 0) | 311 | > 100 | nic |

**W obrys (r 225) wpadają i znikają:** grupy `temple_2` (734, 299), `icewatch_1` (659, 372), `icewatch_3` (703, 509), `icewatch_4` (602, 385), brzegiem `temple_6` (535, 145);
żyły adamantytu (682, 97), (601, 278), (659, 431); obóz kultu `CultCamp_4` (700, 100); `PatrolTorch_1/4`, 2 tyczki, sztandary i stojaki koło (590–640, 300–460),
4 przęsła `PilgrimTrail` (470–529, 252–425), 12 skał, 2 drzewa. Sprawdzone generatorem z niżej podanym `avoid`: Świątynia ma 4 grupy na 622–676 i 465–468, Strażnica
5 grup w (595, 696), (759, 673), (443, 553), (498, 685), (461, 625), żadna w kurhanie.

## Zmiany danych
- `Data/WorldBoss.spots[1]`: **x 680, z 304, r 135, free 0** (cały plac jest pusty).
- `Data/Areas/frostpeak`:
  - `avoid`: + `{ x = 680, z = 304, r = 225 }`, + `{ x = 880, z = 223, r = 130 }` (kurhan).
  - droga patrolowa: `{ 548, 476, 732, 476, 732, 664, 548, 664, 548, 476 }` → `{ 548, 570, 548, 664, 732, 664, 732, 540, 836, 574, 798, 472 }` (prowadzi do południowego wejścia).
  - nowe: `{ 400, 462, 437, 402 }` szer. 10 Cobblestone (główne wejście); `{ 652, 7, 646, 44, 651, 101 }` szer. 8 Salt (droga procesyjna → północne).
- `Data/Terrain/frostpeak`:
  - Grań Południowa: `{210,312,84,86}` → `{210,310,84,66}`, `{266,322,116,96}` → `{262,314,116,64}`, `{322,318,76,92}` → `{316,306,60,48}`,
    `{372,288,34,60}` → `{352,292,20,40}`, `{404,268,10,46}` → `{378,282,6,36}`. Po tym z drogi od ok. 515 st. widać całą koronę oprócz pękniętego tronu za murem Twierdzy;
    bez tego grań zakrywa lewe trony aż do ok. 400 st.
  - `flats` + `{ x = 680, z = 304, r = 150, blend = 62, y = 32 }`, z podłogą **31,6** w r 135 (posadzka modelu ma spód −0,15).
  - brzeg gór między (790, −310) a (850, 420) odsunąć spod tronów: ok. 40 st. na wschód przy z 150–400, `calm` + `{ 800, 255, 150, 6 }`.
  - Dokładny kształt: `teren_v5.csv` (siatka 5 st., Blender x −280…280, y −340…360), funkcja `ground` w `build.py`. Kurhan: wzgórze do 100 st. za frontem, środek (908, 212), półosie 122 × 100.
    W komorze (|bx| < 64, by < 224) terenu nie ma. Materiał Snow, na stokach Rock, pod posadzką Slate.
- `Data/Ambience`: chór (490, 360, promień 90) → (680, 304, promień 170). Karta mapy, wiki i minimapa czytają punkt z `WorldBoss`.
- `WorldBossArena.build`: bez dzisiejszych klocków. `clear`: (0, 0, 225) i (0, −245, 85) w układzie modelu.
- Testy: `worldboss.spec`: `r` 70 → 135; granica `size/2 − 20` (815 > 780) → sprawdzać ląd (`RegionTerrain.inside`); wymaganie „obszar do 100”: punkt leży teraz w `frostpeak_temple` (85–95),
  a nie w Strażnicy (88–100), więc dopuścić 95 albo pokazywać obszar Strażnicy. `frostpeak.spec` S149b: liczby skał, żył i klocków areny.

## Walka: co zależy od promienia areny (liczby balansu z wpisem w `balance_reasons`)
| Rzecz | Dziś | Propozycja |
|---|---|---|
| smycz (`monster.leashRange = spot.r`) | 70 | 135 (samo z `r`) |
| krąg walki i bez PvP (`r + fighterReach` 30) | 100 | 165 (zostaje 30) |
| pasek bossa (`+ barReach` 60) | 160 | `barReach` 80 → 245, czyli od początku alei |
| krąg grup potworów (`r + LAIR_CLEARANCE`) | 100 | 165; trony osłania `avoid` 225 |
| `antechamber` | d 20, r 16, wzdłuż −Z | d 25, r 26, środek **(532, 364)**: potrzebny kierunek (−0,927, 0,375); też `WorldBoss.inAntechamber`, `DuelSpot`, `WorldBossService` 1496 |
| `BossTuning.arenaRadius.world` (odbijanie pocisków) | 64 | 125 |
| `hv_glacierWalls` | 140 × 124, back 62, speed 11, gap 14 | width 270, length 250, back 125, speed 16, gap 20 (przejście 15,6 s; co 34 s) |
| `hv_shardRain`, rozrzut | 50, 10 odłamków | scatter 100, count 20 |
| `hv_iceVolley` | range 70, speed 32, life 2,6 | range 120, speed 40, life 3,2 |
| `moveSpeed` bossa | 13 | 16, bo dystans rośnie dwa razy |
| pięść 16, tupnięcie 16/34, oddech 34, lawina 9, piętna 10, kolce 50 | – | bez zmian (skala ciała, nie placu) |

Pomocnicy faz 2–3 i czas walki (`tests/Balance` S149) do ponownego przeliczenia: na większym placu ciosy obszarowe trafiają rzadziej.

## Kolizje
- Pudełka albo wypukłe bryły: trony (podnóżek, siedzisko, oparcie), `fronton`, `tron_krola`, `oparcie`, `strazniczy`, `wieko_l`, `wieko_p`, `misa` (walec r 8–11), `holdownik_*` (pudełko 8 × 9 × 10 × skala), `glazy`, `kry`.
- Brama: jedna niewidzialna ściana 116 × 4 × 122 w (0, 165, 60) Blender, tylko dla graczy; `komora` i `zator` bez kolizji. Boss może wyjść z komory w scenie przebudzenia.
- Szpary między tronami (±118°, ±144°) zatykają `kry`: po jednej pełnej ścianie 14 × 20 × 40.
- Bez kolizji: `korona`, `posadzka`, `pekniecia`, śnieg, sople, płomienie.
- Zmierzone na siatkach: w r 135 nic ponad 0,11.

## Kolory i materiały
Jak w v3, nowe trzy: `lod_pc` #274E64 (Glacier: pęknięcia w promieniu 60, o 30% ciemniejsze), `plyta_j` #66758B (Slate: dwa jasne kręgi i znaki królów w posadzce), `lod_p` #38708F (Glacier, matowe pęknięcia).
`kam` #66728A, `kam_c` #434D62, `kam_j` #8290A8, `kam_k` #A9B8CE, `wneka` #10151F (Slate); `lod` #8CC4DE, `lod_c` #3E83AD (Ice); `snieg` #DCE5F0 (Snow); `zbroja` #72869F (Metal), `zbroja_c` #50617F (Slate);
`zloto` #D9A441, `zloto_c` #8A6428 (Metal); `plyta` #303A49, `plyta_b` #3B4758, `fuga` #1B222D (Slate); `zelazo` #1E1E22 (CorrodedMetal); Neon: `blask` #5CCBFF, `blask_c` #2C8FD6, `ogien` #FF7A18, `ogien_j` #FFC22E.
Posadzka: osiem kręgów płyt, trzeci i szósty jasne; gwiazda pęknięć od środka i pęknięcia od bramy; przed każdym tronem znak króla. Wszystko płaskie, bez Neonu, żeby kręgi ciosów były najjaśniejsze.

## Lampy (10, PointLight)
| Gra (x, y, z) | Co | Kolor | Zasięg | Jasność |
|---|---|---|---|---|
| (474, 64, 343), (504, 64, 419) | misy głównego wejścia | #FFA04A | 60 | 2,6 |
| (680, 24 nad gruntem, 87), (617, 24 nad gruntem, 126) | wejście północne | #FFA04A | 56 | 2,4 |
| (775, 24 nad gruntem, 499), (831, 24 nad gruntem, 460) | wejście południowe | #FFA04A | 56 | 2,4 |
| (871, 78, 227) | komora | #58C8FF | 60 | 3,6 |
| (794, 66, 202), (833, 66, 298) | po bokach bramy | #58C8FF | 60 | 2,8 |
| (856, 332, 233) | kamień na szczycie | #7FD6FF | 60 | 2,0 |

Zasięg lampy w Roblox kończy się na 60, więc środek placu oświetla niebo mapy. Pierwsza do wycięcia: szczyt.

## docs (PROGRESS / SESJE)
- 2026-12-23 bossy: Kurhan Hrimvalda v5 (plac 270 st., tron króla 392 st., 44 897 trójkątów, 205 części), propozycja przeniesienia bossa świata na (680, 304), jeszcze nie w grze.
