# Wpisy do plików wspólnych: swiat.leze-wyrmow v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Model stoi od razu w końcowym rozmiarze
(`scale` niepotrzebne). Testów gry ani `world_audit` nie uruchamiałem: liczby niżej są z pomiaru na trójkątach modelu.

## Co to jest
Leże Lodowych Wyrmów: siedziba potworów ostatniego łowiska (`frostpeak_wyrmspire`, 94–100: `frostWyrm`, `dragonspawn`). Czysty, stary szkielet
olbrzymiego wyrma leży zwinięty wokół zagłębionej śnieżnej niecki między turniami. Rodzeństwo `iglica-wyrmow` v02: ta sama kość, ciepła szara skała,
śnieg, świecący lód, latarnie, ten sam wymyślony znak „oko wyrma”.
- **Brama z żeber** (zachód): sześć par żeber nad Kościanym Szlakiem, w świetle ok. 34 szer., ok. 36 wys.
- **Czaszka** z rogami i otwartą paszczą na półce skalnej (87 st.), rogi do 156 st., oczy świecą lodem; patrzy na drogę, widać ją nad bramą z oczu gracza.
  Szyja idzie z bramy nad północnym przejściem na półkę, ogon po południowych turniach aż na śnieg.
- **Niecka**: plac główny stada, za nim pod turniami niecka lęgu (miejsce elity). Trzy gniazda ze świecącymi jajami, zrzucone łuski, trzy skały zryte pazurami,
  cztery nory (ciemne, zamknięte nisze o głębokości ok. 7 st.; do żadnej się nie wchodzi dalej).
- **Taras smoczych** (południe): płyty z ciosanego kamienia, trzy stopnie, obelisk dokładnie w miejscu dzisiejszego, cztery misy zimnego ognia, trzy kamienne płyty
  z granatowo-złotymi sztandarami (bez drzewc i poprzeczek), dwa słupy z kamiennymi głowami wyrmów.
- **Trzy wejścia**: zachód (brama), północ (do Kręgu Obrzędu), południowy wschód (rozpadlina).

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **34 927 trójkątów** (limit 36 000, największa siatka 4 309), 23 obiekty `WyrmLair_<element>` + sześcian 1 stud
  `world_wyrm_lair_01__ref` w początku sceny (znacznik, nie renderować). Każdy obiekt ma własne sloty materiałów (kolor + chropowatość, bez tekstur), początek obiektu =
  środek dołu. Razem 18 materiałów; spis obiektów i trójkątów w `stats.txt`.
- Rozmiar (Blender): x −138.8…127.9, y −121.8…136.6, z −16…156.3 = **267 × 258 st.**; stopy turni wkopane (południowe do −16, bo stoją na krawędzi płaskowyżu).
- Początek = środek placu głównego na poziomie **płaskowyżu**; dno niecki jest na −3.6.
- Budowa: `/tmp/bpyenv/bin/python build.py` (GLB, pomiar, 4 rendery; `--no-render`, `--normals`), potem `python3 montage.py`. `teren_v01.csv` = wysokości z gry (RegionTerrain, siatka 8 st.),
  tylko do renderów i do posadowienia skał. Postacie, niebieskie wyrmy, kamienie Kręgu Obrzędu i teren na renderach **nie są w GLB**.

## Pomiar wolnego miejsca (`measure()` w `build.py`, wszystko od 1 do 16 st. nad podłożem liczy się jako przeszkoda)
| miejsce | środek (Blender) | wolny promień | cel |
|---|---|---|---|
| plac główny (stado) | (−5, 7) | **33.2** | 30 |
| plac elity | (7, 73) | **26.5** (najwięcej 33 w (7, 64)) | 22 |
| miejsce zadania `wyrmBones` (560, −522) | (−38, −90) | **15.0** | 14 |
| taras za obeliskiem | (70, 2) | 12.0 | – |

| przejście | najwęziej |
|---|---|
| Kościany Szlak → brama → plac | 34.0 |
| plac → Krąg Obrzędu | 26.9 |
| rozpadlina południowo-wschodnia → plac | 26.5 |
| plac → plac elity | 48.3 |
| plac → stopnie tarasu | 29.0 |

Wszystkie mają co najmniej 16 st. wysokości. Koła placów (33 i 26) są rozłączne (środki 67 st. od siebie). Krąg Obrzędu zostaje wolny do 21.5 st. od środka (potrzebuje 14).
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
- Z siatki (PreciseConvexDecomposition): `turnie_*`, `polka_czaszki`, `taras`, `nory`, `drapane`, `glazy`, `obelisk`. Uwaga na `nory`: domyślne spłaszczenie zamknie otwór, to jest w porządku.
- **Brama musi zostać otwarta**: `zebra` jako osobne walce r ok. 2.2 wzdłuż każdego żebra (12 sztuk) + leżący koniec złamanego żebra; nigdy jedna bryła.
- Taras chodzony: pudełko x 40.5…88, y −27…31, wierzch 0.7; stopnie x 38.1…40.9, 35.6…38.4, 33.1…35.9 na wysokości −0.4, −1.5, −2.5 (albo jedna rampa).
- Proste kształty: `gniazda` (walec r 9.6 / 8.4 / 8.6, wys. 2.3; można wejść), latarnie, misy, płyty sztandarów, słupy z głowami, kamień drogowy.
- Bez kolizji: `slady`, `luski`, `zaspy` (niskie), `szyja`, `klatka`, `ogon` powyżej 16 st. (niski koniec ogona x 64…90, y 40…60 jako dwa pudełka), `czaszka`, sople, `krysztaly` (albo walce r 2).

## Światła i kolory
- PointLight zimne #66CCFF: oczy czaszki zasięg 30, gniazda 24, misy tarasu 32 w (46.5, −21, 9.7), (46.5, 25, 9.7), (80.5, −9, 9.7), (80.5, 13, 9.7), kryształy 18, obelisk 20. Ciepłe #FFA857 zasięg 24: osiem latarni
  (−19, −101), (−61, −84), (−60, −30), (−47, 4), (27, −25), (27, 31), (64, 62), (57, 102). Dokładne punkty wypisuje `build.py` (`LIGHTS`). Przy oszczędzaniu najpierw wyłączyć kryształy.
- Neon: `lod_blask` #9FE6FF, `lampa` #FFC977. Lekko świecące: `jajo` #BFE4F2, `lod_skalny` #7FB9D6 (Ice).
- `skala` #7B726A, `skala_ciemna` #5C554F (Slate/Rock), `snieg` #E2E8F0, `udeptany` #BCC8D8 (Snow), `kosc` #D8CBAA, `kosc_ciemna` #A39374 (SmoothPlastic), `kamien` #968D81, `bruk` #6F675F (Slate/Cobblestone), `luska` #4D7C93 (Metal, odbicie
  0.1), `gniazdo` #5A4330 (Wood), `plotno` #1E2A44 (Fabric), `zloto` #C9A24A i `zelazo` #2A292B (Metal), `mrok` #14161C.
- Bez krwi, krzyży, szubienic i prawdziwych symboli religijnych. Dopisać do `MAT` w `tools/kit/world_models.py`: `lod_skalny` Ice, `mrok` SmoothPlastic, `udeptany` Snow.

## docs (PROGRESS / SESJE)
- 2026-12-24 swiat: Leże Lodowych Wyrmów v01 (Blender, 34 927 trójkątów, 23 obiekty, 267 × 258 st., wys. 156), plac r 33, elita r 26, trzy wejścia; montaż `art/zespol/swiat/leze-wyrmow/v01_montaz.png`.
