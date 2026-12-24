# Wpisy do plików wspólnych: swiat.leze-wyrmow v03

## Zmiany v03 (właściciel ocenił v02 na 100; to szlif bez nowej oceny) i wejście do gry
- **Ściany od drogi**: wspólne warstwy skały wystające 1,5–4 st. ze śniegiem i soplami (72 półki), 110 odłupanych płyt, 19 pęknięć. Reguła w `broken_walls()`; nic nie stoi na przejściach.
- **Gniazda**: zamiast grubych klinów trzy piętra cienkich, wygiętych gałęzi, jaśniejsze pędy i kilka żeber.
- **Dwa pliki, jeden początek**: `v03_a.glb` = `world_wyrm_lair_01` (skała, śnieg, lód, jaskinie; 16 863 trójkąty), `v03_b.glb` = `world_wyrm_lair_bones_01` (szkielet, gniazda, taras; 18 761). Razem 35 624.
- `cull()` usuwa z plików ściany, których nie widać (w środku innej bryły, pod śniegiem). Kolizje czytane są z całego modelu (`build_model()`), nie z GLB.
- Ślady i tafle lodu podniesione do 0,16–0,34 nad grunt (w grze migotały ze śniegiem). Koła i przejścia bez zmian; tylko rozpadlina ma w skałach 25,6 zamiast 26,2.
- **W grze**: `Data/WorldModels` `wyrm_lair` + `wyrm_lair_bones`, kolizje `lair_collision` i `lair_bones_collision` w `tools/kit/world_models.py`, test `tests/world_wyrm_lair.spec`. Smocze pomioty stoją u stóp schodów tarasu
  (`camp.upper` z nowym polem `upperKind`), wyrmy na placu, elita przed jaskinią. Dalsze punkty tego pliku opisują stan sprzed wstawienia.

# Opis v02

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Model stoi od razu w końcowym rozmiarze
(`scale` niepotrzebne). Testów gry ani `world_audit` nie uruchamiałem: liczby niżej są z pomiaru na trójkątach modelu.

## Zmiany v02 (po ocenie v01: 76/100)
- **Wnętrze**: zamiast podobnych iglic trzy szerokie masywy o różnych wysokościach (północ 82, wschód 136, południe 106) z półkami i grubym śniegiem; za placem elity wielka jaskinia lęgu
  (27 szer., 26 wys., 17 głęb., światło lodu w środku); pod ścianami stare żebra, czaszka mniejszego wyrma i zrzucona skóra; na dnie tafle lodu ze szczelinami i niskie fale śniegu.
- **Czaszka**: półka schodzi stopniami, między szczękami jest powietrze, żuchwa leży na skośnym stopniu skały. Oczy to wąskie szczeliny z lodowym światłem pod łukami brwi.
- **Kręgosłup**: kręgi na całą długość kroku, w stawach ciemne krążki albo lód; kolce całe, złamane, brakujące, ośnieżone i oblodzone.
- **Lodospady**: płaskie płyty lodu zastąpiło sześć schodkowych lodospadów (4–5 nachodzących kolumn, sople na progach, rozlana stopa, świecące żyły). Płyta z wejścia nory usunięta.
- **Osadzenie**: `build.py --seated` sprawdza każdy z 1544 osobnych kawałków, czy przecina grunt albo inny osadzony kawałek. Zostaje 40 płaskich szczelin światła 0.04 st. nad taflami lodu (celowo).
- **Taras**: środkowy kamień sztandaru podniesiony do 46. Nowe ujęcia: 4 = schody tarasu z oczu gracza, 5 = gniazdo z ok. 15 st. Niebieskich brył (wyrmów) na renderach już nie ma.

## Co to jest
Leże Lodowych Wyrmów: siedziba potworów ostatniego łowiska (`frostpeak_wyrmspire`, 94–100: `frostWyrm`, `dragonspawn`). Czysty, stary szkielet
olbrzymiego wyrma leży zwinięty wokół zagłębionej śnieżnej niecki między turniami. Rodzeństwo `iglica-wyrmow` v02: ta sama kość, ciepła szara skała,
śnieg, świecący lód, latarnie, ten sam wymyślony znak „oko wyrma”.
- **Brama z żeber** (zachód): sześć par żeber nad Kościanym Szlakiem, w świetle ok. 34 szer., ok. 36 wys.
- **Czaszka** z rogami i otwartą paszczą na półce skalnej (87 st.), rogi do 156 st., oczy świecą lodem; patrzy na drogę, widać ją nad bramą z oczu gracza.
  Szyja idzie z bramy nad północnym przejściem na półkę, ogon po południowych turniach aż na śnieg.
- **Niecka**: plac główny stada, za nim pod turniami niecka lęgu (miejsce elity). Trzy gniazda ze świecącymi jajami, zrzucone łuski, trzy skały zryte pazurami,
  jaskinia lęgu (nisza 17 st., można wejść) i trzy nory (ciemne, zamknięte nisze o głębokości ok. 7 st.).
- **Taras smoczych** (południe): płyty z ciosanego kamienia, trzy stopnie, obelisk dokładnie w miejscu dzisiejszego, cztery misy zimnego ognia, trzy kamienne płyty
  z granatowo-złotymi sztandarami (bez drzewc i poprzeczek), dwa słupy z kamiennymi głowami wyrmów.
- **Trzy wejścia**: zachód (brama), północ (do Kręgu Obrzędu), południowy wschód (rozpadlina).

## Kit / import
- Plik `v02.glb` (Y w górę, 1 j. = 1 stud), **35 349 trójkątów** (limit 36 000, największa siatka 3 887), 30 obiektów `WyrmLair_<element>` + sześcian 1 stud
  `world_wyrm_lair_01__ref` w początku sceny (znacznik, nie renderować). Każdy obiekt ma własne sloty materiałów (kolor + chropowatość, bez tekstur), początek obiektu =
  środek dołu. Razem 21 materiałów; spis obiektów i trójkątów w `stats.txt`.
- Rozmiar (Blender): x −138.8…126.2, y −120.8…136.6, z −16…156.3 = **265 × 257 st.**; stopy turni wkopane (południowe do −16, bo stoją na krawędzi płaskowyżu).
- Początek = środek placu głównego na poziomie **płaskowyżu**; dno niecki jest na −3.6.
- Budowa: `/tmp/bpyenv/bin/python build.py` (GLB, pomiar, 5 renderów; `--no-render`, `--normals`, `--seated`), potem `python3 montage.py`. `teren_v01.csv` = wysokości z gry (RegionTerrain, siatka 8 st.),
  tylko do renderów i do posadowienia skał. Postacie, kamienie Kręgu Obrzędu i teren na renderach **nie są w GLB**.

## Pomiar wolnego miejsca (`measure()` w `build.py`, wszystko od 1 do 16 st. nad podłożem liczy się jako przeszkoda)
| miejsce | środek (Blender) | wolny promień | cel |
|---|---|---|---|
| plac główny (stado) | (−5, 7) | **38.6** | 30 |
| plac elity | (7, 73) | **26.6** (najwięcej 31.4 w (9, 63)) | 22 |
| miejsce zadania `wyrmBones` (560, −522) | (−38, −90) | **14.5** (najwięcej 18.7 w (−39, −96)) | 14 |
| taras za obeliskiem | (70, 2) | 12.0 | – |

| przejście | najwęziej |
|---|---|
| Kościany Szlak → brama → plac | 34.0 |
| plac → Krąg Obrzędu | 26.9 |
| rozpadlina południowo-wschodnia → plac | 26.2 |
| plac → plac elity | 48.9 |
| plac → stopnie tarasu | 29.0 |

Wszystkie mają co najmniej 16 st. wysokości. Koła placów (38.6 i 26.6) są rozłączne (środki 67 st. od siebie). Krąg Obrzędu zostaje wolny do 21.5 st. od środka (potrzebuje 14).
Najbardziej strome miejsce na przejściach ma 20.5°, stopnie tarasu po ok. 1.1 st. Dołów bez wyjścia nie ma: niecka ma łagodny brzeg dookoła.

## Miejsce
- **`at = { x = 650, z = -484 }`, `rot = 90`**, grunt y = 67.6. Gra: x = 650 + by, z = −484 + bx (brama −Y na zachód). Obrys w grze x 528…787, z −623…−356.
- Płaskowyż jest tu równy (y 67–68) na x 496…800, z −600…−390. Środek jest 342 st. od brzegu kwadratu mapy (±992), obrys 205 (wymagane 200); obrys krawędzi mapy (`rim`) przy x 852.
  Tył półki z czaszką wchodzi w stopę rogu Iglicy (celowo), południowe turnie stoją na skraju spadku ku świątyni.
- Miejsca, które **zostają tam, gdzie są**: `wyrmBones` (560, −522) tuż przed bramą, `wyrmBonesEdge` (532, −528), `wyrmspire` (652, −425) i kotwica `wyrm_obelisk` (651.7, −425.3) na tarasie za
  obeliskiem, `summitRite` (628, −574) z kotwicami `summit_rite` i `summit_thorn` w północnym przejściu. Kamera scen Obrzędu stoi 22 st. przed kręgiem, w wolnym przejściu; warto ją obejrzeć w grze,
  bo szyja przechodzi ok. 60 st. nad ziemią. Przybycie (516, −526) jest 44 st. przed miejscem zadania, poza modelem. Nory `wyrmBurrows` (596, −700) i `fp_brood_*` są poza modelem.
- **Droga** (Kościany Szlak): ostatni punkt (624, −500) zmienić na (612, −503), wtedy kończy się pod żebrami. Model ma ją wpuścić (`throughRoad`).
- **Zastępuje** z `Logic/FrostpeakGen/Wyrm.luau`: `wyrmBones` i `wyrmObelisk`. `wyrmBurrows`, `WyrmBurrow_1`, `WyrmBurrow_2`, `summitRite` zostają.
- Muszą ustąpić (stoją w obrysie): `Home_wyrmNest_frostpeak_wyrmspire_1`, `_2`, `Home_clawGouge_…_3`, `_4`, `Home_shedScales_…_7`, `Home_sigilStone_…_10` (gniazda z `Homes.luau` przejmuje model: z motywu
  `frostpeak_wyrmspire` usunąć `wyrmNest`, reszta może zostać poza obrysem), `Rocks_wyrmpeak_1`, `_4`, `_5`, `_6`, `_7`, `Trees_4_-4`, `Trees_4_-5`, `Trees_5_-4`, `Trees_5_-5`, `SnowPoles_41`.
- `Data/Areas/frostpeak.luau`: krąg `at("wyrmBones", 34)` i `at("wyrmObelisk", 14)` zastąpić przez `{ x = 650, z = -484, r = 140 }`. Grupy `frostpeak_wyrmspire_1`, `_2`, `_4` stoją dziś w modelu,
  więc przeliczą się; `_3` (743, −375) jest tuż za południową turnią. W prostokącie łowiska zostaje na nie mało miejsca (głównie x 500…610, z −780…−610 oraz pas na wschodzie), dlatego
  dwie grupy powinny stać w środku: stado na placu i smocze na tarasie albo przed stopniami. Kryjówek (`lairs`) tu nie ma.

```lua
{
	id = "wyrm_lair",
	model = "world_wyrm_lair_01",
	map = "frostpeak",
	role = "camp",
	at = { x = 650, z = -484 },
	rot = 90,
	ground = { y = 67.6 },
	pads = {},
	throughRoad = 9, -- Kościany Szlak w `roads` (dziewiąty wpis)
	clear = 140,
	persistent = false,
	replacesBuilds = { "wyrmBones", "wyrmObelisk" },
	sites = { "wyrmBones", "wyrmObelisk" },
	camp = {
		area = "frostpeak_wyrmspire",
		kind = "frostWyrm",
		plaza = { { -5, 7, 32 } },
		gate = { -36, -60 },
		door = { -40, -112 },
		elite = { x = 7, y = 73, r = 26, variant = "elite" },
	},
}
```

## Teren (`Data/Terrain/frostpeak.luau`, `flats`)
- Niecka to dwa płaskie koła w terenie, nie w modelu: `{ x = 657, z = -489, r = 37, blend = 18, y = 64 }` i `{ x = 723, z = -477, r = 27, blend = 14, y = 64 }`. Dziur nie trzeba.
- Równy grunt pod tarasem: `{ x = 652, z = -422, r = 30, blend = 14, y = 67.6 }`, wpisany **przed** kołami niecki. Zostają `site("wyrmBones", 20, 14)` i `site("wyrmObelisk", 8, 10)`.
- Po wpisaniu sprawdzić `FLOATS`: skały i zaspy posadzono na terenie liczonym tym samym wzorem, ale z siatki co 8 st.

## Kolizje
- Z siatki (PreciseConvexDecomposition): `turnie_*`, `polka_czaszki`, `polki_scian`, `lodospady`, `taras`, `nory`, `drapane`, `glazy`, `obelisk`. Uwaga na `nory`: domyślne spłaszczenie zamknie otwory; małym norom to nie szkodzi, ale jaskinia lęgu (środek (8, 107), wejście od −Y, szer. 27) ma zostać otwarta:
  dwie ściany i tył jako pudełka albo osobna siatka.
- **Brama musi zostać otwarta**: `zebra` jako osobne walce r ok. 2.2 wzdłuż każdego żebra (12 sztuk) + leżący koniec złamanego żebra; nigdy jedna bryła.
- Taras chodzony: pudełko x 40.5…88, y −27…31, wierzch 0.7; stopnie x 38.1…40.9, 35.6…38.4, 33.1…35.9 na wysokości −0.4, −1.5, −2.5 (albo jedna rampa).
- Proste kształty: `gniazda` (walec r 9.6 / 8.4 / 8.6, wys. 2.3; można wejść), latarnie, misy, płyty sztandarów, słupy z głowami, kamień drogowy.
- `stare_kosci`: walce r ok. 1 na żebro i pudełko na czaszkę; `zrzucona_skora`: pudełka wzdłuż rękawa (wys. do 9).
- Bez kolizji: `slady`, `lodowe_plyty`, `fale_sniegu`, `sople_bramy`, `luski`, `zaspy` (niskie), `szyja`, `klatka`, `ogon` powyżej 16 st. (niski koniec ogona x 64…90, y 40…60 jako dwa pudełka), `czaszka`, sople, `krysztaly` (albo walce r 2).

## Światła i kolory
- PointLight zimne #66CCFF: oczy czaszki zasięg 16, jaskinia lęgu 40 w (8, 115.5, 8.7) i 30 w (8, 104, 4.7), lodospady 40 w (34, 92, 22), (−50, 88, 20), (−40, 22, 22), (80, −12, 22), (8, 92, 34), gniazda 24, misy tarasu 32 w (46.5, −21, 9.7), (46.5, 25, 9.7), (80.5, −9, 9.7), (80.5, 13, 9.7), kryształy 18, obelisk 20. Ciepłe #FFA857 zasięg 24: osiem latarni
  (−19, −101), (−61, −84), (−60, −30), (−47, 4), (27, −25), (27, 31), (64, 62), (57, 102). Dokładne punkty wypisuje `build.py` (`LIGHTS`). Przy oszczędzaniu najpierw wyłączyć kryształy.
- Neon: `lod_blask` #9FE6FF, `lampa` #FFC977. Oczy: `oko` #5CC8F5 (Neon). Lekko świecące: `jajo` #BFE4F2, `lod_skalny` #7FB9D6 i `lod_jasny` #A9D6E8 (Ice).
- `skala` #7B726A, `skala_ciemna` #6A625B (Slate/Rock), `snieg` #E2E8F0, `udeptany` #A3B4CB (Snow), `kosc` #D8CBAA, `kosc_ciemna` #A39374 (SmoothPlastic), `kamien` #968D81, `bruk` #6F675F (Slate/Cobblestone), `luska` #4D7C93 (Metal, odbicie
  0.1), `gniazdo` #5A4330 (Wood), `plotno` #1E2A44 (Fabric), `zloto` #C9A24A i `zelazo` #2A292B (Metal), `mrok` #14161C, `skorka` #9FB6BE (SmoothPlastic).
- Bez krwi, krzyży, szubienic i prawdziwych symboli religijnych. Dopisać do `MAT` w `tools/kit/world_models.py`: `lod_skalny` i `lod_jasny` Ice, `oko` Neon, `skorka` SmoothPlastic, `mrok` SmoothPlastic, `udeptany` Snow.

## docs (PROGRESS / SESJE)
- 2026-12-24 swiat: Leże Lodowych Wyrmów v01 (Blender, 34 927 trójkątów, 23 obiekty, 267 × 258 st., wys. 156), plac r 33, elita r 26, trzy wejścia; montaż `art/zespol/swiat/leze-wyrmow/v01_montaz.png`.
- 2026-12-24 swiat: Leże Lodowych Wyrmów v02 (35 349 trójkątów, 30 obiektów, 265 × 257 st., wys. 156), plac r 38.6, elita r 26.6; masywy, jaskinia lęgu, lodospady, stare kości; montaż `v02_montaz.png`.
