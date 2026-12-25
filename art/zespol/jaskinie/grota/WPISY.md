# jaskinie.grota v2: wpisy do integracji

## Pliki
- `field.py` (bryły jako pole odległości: lód, skała i śnieg zlewają się w jedną siatkę) + `build.py` (bpy) → GLB `cave_grotto_*`; `place.py <view.json>` → `place.json`;
  `ground.py <view.json>` → `ground.json` (linie brzegów i droga do tronu, z terenu); `light.json`; `montage.py <katalog renderów> <stopka>` → karta.
- Początek modelu = podłoga; `icicles_*` = strop (nasada siedzi 4 st. w skale); `shaft` = brzeg dziury w stropie (`y` w `place.json`).
- `ground_lake`, `ground_brook`, `ground_pond`, `ground_path` są w układzie mapy: stoją w (0, 0, 0) bez obrotu, wysokości wierzchołków z terenu.
- `"lod": "fine"`: `icicles_*`, `floe_01/03`, `shards`, `tracks`, `bones`, `furbed`, `bankdrift`, `ground_*`.
- Po zmianie terenu: eksport (`caveview.luau`) → `ground.py` → `build.py ground_lake,ground_brook,ground_pond,ground_path` → `place.py` → `cavespots.py --check`.
- **Normalne**: modele z `field.py` mają własne normalne w GLB (gładkie przejście przez granicę dwóch kolorów). Przy imporcie ich nie przeliczać.
- **Poprawki po ocenie (v02)**: `needles`: liny wchodzą prosto na haki (bez zwojów), prawa ma ok. 2 st. zwisu i drugi hak pod gniazdem, wolne końce postrzępione;
  sople trójkami tylko pod wałkami śniegu na krawędziach czap (`eaves` w `build.py`); jaja w dwóch wyższych gniazdach o 1,3 i 1,1 st. wyżej, nic nie przebija wieńca.
  `mammoth`: nasada bliższego ciosu ok. 2 st. w głowie, zakryta 4 kosmykami. Stan: 449 siatek, 59 883 unikalne trójkąty, `cavespots.py --check` 0 złych.

## Lód w grze (materiał, kolor, przezroczystość)
Cały lód jest **nieprzezroczysty** (Transparency 0): nic nie kosztuje dodatkowo.
| Część | Materiał | Kolor | |
|---|---|---|---|
| `abyss` / `ice_d` / `ice` / `ice_l` | Ice | #0E2A45 / #1D4C70 / #2C6F90 / #76B4CE | szczeliny, cień, ciało, sople i cienkie żebra; Reflectance 0,05 |
| `glow_h`, `glow`, `glow_m`, `glow_d`, `glow_n` | Neon | #4FE0E6, #19AFC6, #1A8CA6, #125F80, #0E3D5C | od dna szczeliny do jej brzegu; tło mamuta w 5 stopniach (#19AFC6 to 17%) |
| `sky`, `sky_d` | Neon | #A9CDEC, #5C8DBD | niebo nad szybem i w rozpadlinie `rift`; jeśli gryzie się z prawdziwym niebem, przyciemnić razem |
| `hole` | SmoothPlastic | #0C1119 | głąb nor |
| `rock`, `rock_d`, `snow` | Slate, Basalt, Snow | #343D52, #1D2433, #BCCBDC | |
| teren `Glacier`, `Ice`, `Snow` | teren | z `light.json` `colors` | ciemniejszy niż w v1 |

## Teren: `CaveShapes.byMap.frostpeak_grotto` (bez zmian od v1)
- podłoga Snow (była Glacier), ściany bez pasów łupka; wyższe sale 2 (32 → 42), 3 (36 → 40), 4 (32 → 36), 5 (18 → 23).
- dwa duże lodospady przesunięte naprzeciw wejścia, trzeci (największy, z przeręblem) dopisany; mały przy starym przeręblu zostaje w niszy.
- mała dziura w stropie zostaje w (20, 80), promień 4,5, bez modelu; wielka (67, 79), promień 11, w niszy o wys. 52, za półką z iglicami.
- nowe nisze: wielki lodospad, prawy lodospad, szyb, ściana z mamutem, nora watahy; okno mamuta przeniesione do (168, 26); malowane pasy lodu.
- **Odświeżyć `tests/fixtures/caveShapes.luau`**: `lune run tools/maps/fixture_caveshapes.luau`; do tego czasu pada jeden test („matches the frozen shapes”).

## Inne pliki do poprawy przy wstawianiu
- `Data/Maps`: światło i kolory terenu mapy z `light.json` (jasność ambient 0,13, outdoorAmbient 0,07: w granicach testu).
- `Data/Ambience` (punkty w układzie `CaveShapes`): UNDER_ICE (−90, −42) → (−61, −28); RAPTOR (50, 80) → (67, 76); LANTERN_SWAY (−160, 20) → (−167, −19).
- **`Data/Cutscenes`, scena `grottoTrappers` (ok. linii 716)** stoi przy starym oknie (129, −52): przenieść do nowej ściany mamuta. W układzie
  `CaveShapes`: punkt (165, 23), trzej traperzy o 4 st. od siebie wzdłuż ściany, `yaw` w stronę środka sali (129, −12), latarnia między nimi.
- **Sekret W24** (trzej traperzy zamarznięci obok mamuta, latarnia u ich stóp) jest w modelu `mammoth`: części `cloak`, `cloak_l`, latarnia `lamp`.
- `tests/PerfBudgets`: siatek bez `fine` ok. 300, limit trzeba podnieść jak przy innych jaskiniach.

## Co zastępuje które buildy (`CaveDress/Grotto`)
| Nowe | Zamiast |
|---|---|
| fall_great / left / right, icehole, floe, arch, ground_lake | Icefall_* (wszystkie), YetiIceHole |
| needles, rift, crag, bivouac, shaft, stone | HarpyChimney, HarpyNests |
| throne, mammoth, furbed, bones, ground_pond, ground_path | MountainThrone, MammothWindow, KingDen_1–3, RoomTorch |
| packden, burrow_02, hump, ground_brook | WolfBurrows |
| camp, fangs, tracks, bankdrift | TrappersCamp, IcicleFangs, SnowTracks |

Zostają: OreVeins, życie (`Kit.life`); płatki śniegu z HarpyChimney przenieść do dziury (90,5, 106,7) w studiach. Haki z tuszami z KingDen znikają i nie wracają.

## Kolizje
- Pełne (Hull / Box na model): `serac_*`, `hump`, `stone`, `curtain`, `column` (walec r 4), `crag`, `bivouac` (tylko skały do 12 st.), `burrow_02`, `fall_*` (Box głębokości 10 st.).
- `packden`: Box całego wału o głębokości od y = −4 w tył, nory zamknięte (posłania w nich to tylko widok). `throne`: walec r 9 wys. 2,5 i r 7 wys. 7 oraz Box 34 × 5 × 18 za siedziskiem, kły bez kolizji.
- `needles`: trzy walce (r 8, 6, 6); stoją na półce 12 st., na którą nie da się wejść. `rift`, `shaft`: bez kolizji. `mammoth`: Box 60 × 6 × 30.
- `arch`: tylko stopy (dwa Boxy 12 × 12 × 14 przy x = ±60), łuk i sople bez kolizji, wolne nad głową 25+ st. `door`: dwa Boxy przy |x| 16–26, środek wolny 26 × 18.
- `fangs`: Boxy przy |x| > 14; wolne wyjście 27 × 15. `camp`: namiot, sanie, skrzynie; ogień z tagiem ognia. `icehole`: bez kolizji poza blokami lodu.
- Bez kolizji: `icicles_*`, `floe_*`, `ground_*`, `bankdrift`, `shards`, `tracks`, `bones`, `furbed`, wszystkie sople, futra, liny, drabinka, gniazda.

## Ryzyka
- Rzeczy płaskie na śniegu (`ground_*`, `tracks`) leżą 0,05–0,3 st. nad wokselami; po wstawieniu sprawdzić, czy teren w grze ich miejscami nie przykrywa, i podnieść o 0,1.
- Strop z wokseli w grze jest grubszy: górne 1–2 st. lodospadów, kolumn i nasad sopli schowa się w skale, tak ma być.

## R05 (po zrzutach z gry): sale 3, 4, 5, drobiazgi w 2
- `mammoth`: tło bez neonu: warstwy lodu w schodkach (`ice` / `ice_d` / `deep` #163753 / `abyss`), jasne spoiny (`ice_l`) i cienkie pęknięcia (`glow_d`, jedyny Neon poza latarnią);
  futro w czterech brązach (`mam_d` #33221B, `mam` #5A3B26, `mam_l` #7E5533, `mam_h` #A67A4C), ok. 180 kosmyków rzędami; światło z przodu (#FFE0BC, zasięg 40), tylne turkusowe zdjęte.
- `mammoth_pane` (Glass, Transparency 0,93, wpis w `CLEAR`): tafla przed zwierzęciem z nierówną krawędzią i dwoma pęknięciami; traperzy stoją poza nią. **Po imporcie ustawić ręcznie, bez cienia i bez kolizji.**
- `icicles_01/02`: nasada rozszerza się ku stropowi (30 i 20 st. szerokości, płaty jak korzenie), w kolorze skały (`ice_d`), jasne tylko sople; `ice()` w `place.py` liczy wysokość z całego
  obrysu nasady: szczyt siatki jest 1,2–3,4 st. w skale nawet przy najwyższym punkcie stropu pod obrysem. W sali 4 jedna bryła przesunięta, bo zasłaniała mamuta.
- `burrow_02` (nowe): nora pod przewróconą płytą ciemnej skały. Sala 5: dwie nory lodowe (różne skale i obrót), dwie skalne, zamiast dwóch `hump` jeden `stone` i jeden `serac_02`.
- Śnieg: teren #93A7BD → #6C84A2, `snow` #BCCBDC → #9AAFC7, ślady i droga ciemniejsze o tyle samo (cała jaskinia). `CaveShapes`: pięć plam w sali 5 (3 × Slate, Ice, Glacier); fixture odświeżony.
- Sala 2: światła lodospadów nie sięgały łuku (49 st. przy zasięgu 40), dodane dwa pod łukiem na wys. 25–27 st. (zasięg 40, strop 49).
- Kadry `vgra_2..5.jpg` (`vgra_4b`: mamut z bliska): kamera z progu jak na zrzutach (pion 70°), podgląd z przygaszonym ambientem i światłem wypełniającym gry. Ostre „ząbki” plam to siatka podglądu 2 st., połysk na stropie to też podgląd.
- 449 siatek, bez `fine` 292, unikalne trójkąty 59 978 (`fall_great` i `packden` lekko uproszczone), 25 świateł. Do gry: ponowny import `cave_pack_grotto_01.glb` razem z kodem.

## R05, druga poprawka sali 5 (Wilcze Legowisko)
- `packden` od nowa: 81 × 41 st. (było 66 × 36, a widać było ok. 24 st. wysokości), jedna nora 30 × 17 st. z kopcem skór w środku, po bokach poroża i kości, światło latarni w norze; obok lodospad,
  na prawo półka z wyjącym wilkiem z lodu (`howler`, ok. 17 st.) przed ciemną wnęką. Kolizja: ściana i półka. Dwóch górnych małych nor już nie ma.
- `burrow_01` usunięty: boczne nory to teraz trzy niskie `burrow_02` z ciemnej skały (cztery nory zamiast pięciu); w miejscu nory obok głównej stoi niski `hump`.
- `CaveShapes`: nisza watahy (22, −103), r 23, h 44; wysokość sali zostaje 23, bo jej zmiana przestawia żyły rudy w innych salach. Trzy bryły sopli w sali 5 przesunięte, żeby nie zasłaniały nory.
- 445 siatek, bez `fine` 288, unikalne trójkąty 59 714, 25 świateł. Do gry: ponowny import `cave_pack_grotto_01.glb` razem z kodem.

## Druga strona sal (R09, sale 3 i 4, bryła lodu we wszystkich)
- **Sala 4, naprzeciw tronu (`boatden`)**: łódź rzeczna, którą przyniósł lodowiec, rufą wciąż w lodzie ze światłem w szczelinach; król wyrwał w burcie wejście, w środku skóry i latarnia,
  dach ze starego żagla, przy dziobie wiosła i śnieżne kule. Mieszkają w niej młode yeti: prowadzą do niej małe ślady (`tracks` 0,6). Zamiast kolumny i jednej bryły sopli.
- **Sala 3, naprzeciw komina (`roost`)**: sosna, którą wrzuciła lawina, oparta o skałę: dwa gniazda z jajami, a na gałęziach łup harpii (płachta namiotu, lina, latarnia). Zamiast `curtain`, kolumny i jednej bryły sopli.
  `CaveShapes`: nowa nisza (3, 14), r 7,5, h 46, ostatnia na liście; żyły rudy i potwory stoją tam, gdzie stały; do Lodospadów zostaje 5 st. skały. Fixture i suma w `terrainprint` odświeżone.
- **`curtain` od nowa, bez dziur**: `curtain_01` (jedna ściana z dwoma progami) i `curtain_02` (trzy schody, wysoka z lewej); 4 + 5 sztuk na przemian.
- **Światła bez zmiany liczby (25)**: lampa łodzi zamiast niebieskiej `DEEP` nad mamutem (ledwie widoczna; gdyby jej brakowało: `((14, -9, 27), DEEP, 34, 1.1)` w `place.py`), lampa drzewa zamiast lampy `stone` 294.
- **`seen.py`**: `build.py --seen view.json` wyrzuca ściany, których nie widać z żadnego miejsca w salach przy obecnym `place.json`. Po przestawieniu modelu: `build.py <model>`, `place.py`, `build.py --seen`.
  Dwa eksporty: `place.py` z krokiem 2 (z krokiem 1 modele się przesuwają), `--seen` z krokiem 1. `icicles_02` straciło przy tym całą schowaną siatkę `ice` (17 siatek mniej).
- **Paczkę `cave_pack_grotto_01.glb` trzeba zaimportować od nowa razem z kodem** (nowe siatki, środki i rozmiary siatek; `sort_imports.luau` bez zmian).
- Liczby: 434 siatki, bez `fine` 298, 59 978 unikalnych trójkątów, 25 świateł, zasięg ≤ 40.
