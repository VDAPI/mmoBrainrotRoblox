# Wpisy do plików wspólnych: swiat.gniazda-skorpionow v02

## v02 (2026-12-26): przebudowa całego miejsca

Nazwa modelu, miejsce, skala 1,25 i koła obozu bez zmian. **29 978 trójkątów** (v01: 25 134), 24 obiekty, 47 siatek w grze,
największa 2 092. Obrys −70,5…69,8 × −64,4…71,5.

- **Pancerz olbrzyma** leży teraz przodem do placu: tarcza głowy z pękniętym grzbietem, puste oczodoły, w których tli się żar,
  siedem zachodzących na siebie płyt (z prawej wyłamane, widać jaja), grube nogi z kolanami nad grzbietem, ogon łukiem 45 st.
  nad ciałem. Kleszcze leżą nisko i otwarte; między nimi wchodzi się przed samą głowę (ok. 25 st. w świecie).
- **Wieże-gniazda** z warstw gliny: twarde ławice wystają półkami (na nich pył), miękkie cofnięte, przypory przy stopie. 67 nor
  w skupiskach zamiast 95 rozrzuconych, każda wgłębiona, z progiem i usypanym piaskiem; cztery wielkie z kamieniami wokół
  wylotu. Z pięciu wystają szczypce albo ogon żywych skorpionów (`lokatorzy`).
- **Piasek**: łagodne płaty, których brzeg schodzi pod teren (bez ciętej krawędzi); popiół i pęknięcia z żarem u stóp wież.
- **Krąg Elity**: wydeptany piasek w niskim wale, płot z płyt pancerza i żeber, własna wylinka na wschodzie, ślady wleczenia.
- **Jaja**: 6 lęgów, każdy z jajami różnej wielkości: świecące, zamknięte nakrapiane, wyklute z wieczkiem.
- **Kamień** przy wejściu: tylko płaskorzeźba skorpiona, żadnych znaków.
- Wolne koła w świecie (przed / po): plac 26,0 / 26,8, Elita 19,2 / 19,8, wejście 40 / 40, plac do Elity 37 / 34.
- Ozdoby (`Data/WorldModels/Dressing`) dostały nowe miejsca: kości przy wielkiej norze, bazalt za zachodnią wieżą bramy, wywerna
  przy drodze obok wozu.
- Obrazy w skali świata: `v02_1` wejście, `v02_2` plac, `v02_3` krąg Elity na wielką norę, `v02_5` krąg Elity na plac, `v02_4` z góry.

Niżej wpisy v01 (miejsce, teren, droga: nadal aktualne; wygląd, listy obiektów i świateł: nieaktualne).

# Wpisy do plików wspólnych: swiat.gniazda-skorpionow v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu
duża i wysoka (lekcja z R13: „trochę wyżej, więcej urwisk”).

## Co to jest
Gniazda Skorpionów: dom pustynnych skorpionów na Wydmach Skorpionów (Spalone Pustkowia, `ashen_dunes`, 55–63). Płaska
piaszczysta niecka w kręgu wyrzeźbionych przez wiatr skalnych płetw z piaskowca i bazaltu, które pochylają się nad nią
jak fale (główne 37–63 st.). Skały są podziurawione jak plaster miodu: **95 nor** od małych po **wielką norę
14 st. szeroką i 10 st. wysoką** w najwyższej płetwie na wschodzie modelu (ciemny tunel 11 st. w głąb).
- **Znak rozpoznawczy: olbrzymi zrzucony pancerz skorpiona**, na wpół zasypany popiołem. Uniesione kleszcze tworzą łuk,
  pod którym się przechodzi (światło ok. 13 st. szer., 13–18 st. wys.), ogon z kolcem zawija się 51 st. nad piaskiem.
  To sucha, pusta wylinka: pęknięty grzbiet, dziury, ciemne puste wnętrze, w środku lęg jaj. Żadnych tkanek ani krwi.
- 7 kęp bladych, półprzezroczystych jaj z bursztynowym żarem w środku i ósma w pancerzu; 6 lejów w piasku;
  ślady wleczenia od placu do nor; małe wylinki; stare, czyste kości (żebra jucznego zwierzęcia, czaszki).
- Przy wejściu na wpół zasypany wóz karawany z podartą plandeką, dzbany całe i rozbite, skrzynie, odpadłe koło
  i ostatnia latarnia, która wciąż świeci; po drugiej stronie przechylony kamień ostrzegawczy z wymyślonymi znakami
  (zwinięty ogon, trzy kreski pazurów, trzy nory).
- Trzy szczeliny z żarem u stóp skał.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **25 134 trójkąty** (limit ~30 000, największy obiekt 1 958), 22 obiekty
  `skorp_<element>` + sześcian 1 stud `world_scorpion_nests_01__ref` w początku sceny (znacznik, nie renderować). Każdy
  obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu:
  `pletwa_glowna` 1279, `pletwa_zach` 1636, `pletwa_pln` 1923 (trzy z tyłu), `pletwa_brama` 1864 (dwie przy wejściu),
  `pletwa_boki` 1958, `odlamki` 1166 (niskie skały, głazy i skalny łuk na zachodzie), `wylinka_tulow` 1084,
  `wylinka_nogi` 560, `wylinka_ogon` 696, `wylinka_kleszcze` 952, `jaja` 1704, `jaja2` 1524, `leje` 756, `slady` 280, `piasek` 142,
  `zaspy` 794, `karawana` 1808, `znak` 368, `kosci` 1436, `krzaki` 1344, `wylinki_male` 1800, `zar` 60.
- Proponowana nazwa: `world_scorpion_nests_01` (Data/WorldModels, rola `"camp"`, mapa `ashen`).
- Początek = środek niecki na poziomie piasku, wejście od −Y. Obrys x −69,3…68,4, y −63,4…69,9 = **138 × 133 studów**,
  wys. 63,4; najdalszy punkt 77,5 st. od początku. Stopy skał schodzą do −2, wóz do −4,9.
- Żywe skorpiony, postacie, wydmy, droga, góry i wulkan na renderach są tylko dla skali i tła, **nie ma ich w GLB**.

## Miejsce (sprawdzone na wysokościach z Logic/RegionTerrain i na listach z Logic/AshenGen, AreaSpawns)
- **`at = { x = 404, z = 492 }`, `rot = 0`** (front na północ, tak samo jak przy `dead_oasis`; przeliczenie: gra x = 404 − bx,
  z = 492 + by). To zachodnia dolina wydm na południe od końca piaszczystej drogi (420, 360). Dno doliny ma y ok. 10, grzbiety
  po obu stronach (x ok. 335 i 455) sięgają y 19–20, więc po wyrównaniu środka wydmy same zrobią z tego zagłębioną nieckę.
- Odległości od początku modelu (promień modelu 77,5, proponowany krąg 84):
  | co | odległość |
  |---|---|
  | `desert_tombs` (450, 178) | 317 st. |
  | `burnt_ruins` (0, 600) | 418 st. |
  | `dead_oasis` (−465, 610) | 877 st. |
  | małe nory Spalonych Ruin, site `scorpionNests` (250, 716), **zostają** | 272 st. |
  | krąg Zasypanego Króla (560, 560, r 36) | 170 st. od środka, 134 od brzegu |
  | sarkofagi (620, 520, r 18) | 218 st. |
  | wykute grobowce (520, 286, r 30) | 236 st. |
  | punkt odrodzenia (296, 250) | 265 st. |
  | punkt przybycia obszaru (401, 316) | 176 st. |
  | kryjówka `ashen_sunkengrave` (546, 112) | 406 st. |
  | kryjówki `ashen_bonepit` (90, 4), `ashen_bonenest` (524, −580) | 580 i 1 079 st. |
  | trasa Ezry `tombwardenToKing` (420, 360) → (490, 460) | mija model o 88,8 st. |
  Żaden NPC, kotwica zadania ani punkt odrodzenia nie wypada w modelu.
- **Zastępuje** z `Logic/AshenGen/Dunes.luau` (`scatter`): build `Dunes_column_1` (420, 460), złamane kolumny. `Dunes_burrow_9`
  (460, 560; 88 st.) i pozostałe nory na wydmach zostają. Drzewa `Trees_3_3` (448, 448) usuwa `clear`; trzeba sprawdzić
  `Rocks_dunes_3` (86 st., tuż za kręgiem).
- W `Logic/AshenGen/Grounds.luau` pierwszy dom obszaru (`burrows`, dziś w (563, 508)) stanie się obozem na placu modelu, jak
  przy innych obozach; kolejne domy i trasy patroli przelicza planer.
- `Data/Areas/ashen.luau`: nowe miejsce `sites.dunesNests = { x = 404, z = 492, rot = 0 }` (nazwa `scorpionNests` jest już
  zajęta przez Spalone Ruiny) i krąg `avoid` `at("dunesNests", 84)`. Grupa `ashen_dunes_1` (380, 529) stoi dziś w kręgu,
  a `ashen_dunes_6` (395, 403) tuż przy nowej drodze: obie dostaną nowe miejsca. Po zmianie kręgu trzeba przeliczyć
  testami grupy i węzły zbierania; ja testów nie uruchamiałem.
- **Droga:** dziś kończy się w (420, 360). Potrzebny odcinek `{ points = { 420, 360, 414, 385, 404, 422 }, width = 10,
  material = "Sand" }`; teren jest tam płaski (y 9,9–10,5).

```lua
{
	id = "scorpion_nests",
	model = "world_scorpion_nests_01",
	map = "ashen",
	role = "camp",
	at = { x = 404, z = 492 },
	rot = 0,
	ground = { samples = { { 0, -20 }, { -12, -20 }, { 12, -20 }, { 0, -46 }, { 0, 8 } }, sink = 0 },
	pads = {}, -- teren wyrównuje wpis `flats` niżej
	clear = 84,
	persistent = false,
	replacesBuilds = { "Dunes_column_1" },
	sites = { "dunesNests" },
	camp = {
		area = "ashen_dunes",
		kind = "desertScorpion",
		plaza = { { 0, -20, 15 } },
		gate = { 0, -46 },
		door = { 0, -70 },
	},
}
```
- Linia plac → brama → droga (x = 0) jest prosta i wolna: 10 st. w każdą stronę, nic nad głową. Najbliższa przeszkoda to
  kamień ostrzegawczy (11 st. od osi). Plac: promień 17 st. bez przeszkód (najbliżej lewe kleszcze); zapisany z zapasem jako 15.

## Teren i kolizje
- **Dziur nie trzeba**: leje i nory są zamodelowane nad ziemią.
- **Wyrównanie** w `Data/Terrain/ashen.luau`: `{ x = 404, z = 492, r = 78, blend = 16, y = 10, layout = "open" }` (tak jak przy
  `burnt_ruins`; dziś teren ma tu od 9,4 do 20,6, bo model zajmuje zbocza dwóch wydm). Wydmy za kręgiem mają zostać wysokie.
  Podłoga modelu to cienkie łaty 0,04–0,18 nad zerem, więc teren pod nimi nie może wystawać nad 0. Materiał: Sand.
- Kolizja z siatki (PreciseConvexDecomposition): `pletwa_*`, `odlamki`. Wielka nora ma być pusta w środku; jej otwór
  zaczyna się na poziomie piasku. Pancerz: proste kształty, żeby łuk został otwarty (2 walce na kleszcze r 4,5 × 17,
  pudło na tułów, walce na ogon, cienkie walce na nogi).
- Proste kształty: wóz, kamień, skrzynie, duże głazy, żebra; leje jako niskie stożki albo bez kolizji.
- Bez kolizji: `slady`, `piasek`, `zar`, `zaspy`, `jaja*`, `wylinki_male`, `krzaki`, drobne kości, odłamki dzbanów, latarnia.
- Nory do wychodzenia skorpionów (Blender x, y): wielka (35, 10), dalej (−47, 7), (28, 45), (−51, −22), (52, −21); w skałach przy
  wejściu (−28, −45), (30, −46). To płytkie, ciemne tunele, bez portalu.

## Światła i kolory
- PointLight (Blender x, y, z): przy jajach #FF9440 zasięg 16–20 w (25, 19, 8), (33, −5, 7), (−38, −8, 8), (−20, −28, 6), (9, 38, 8),
  (41, −29, 7), (−38, 35, 8); w pancerzu mocniejsze, zasięg 22 w (−7, 29, 7); latarnia #FFA857 zasięg 16 w (15.6, −52, 2.6);
  szczeliny #FF6B29 zasięg 10 w (−49, −13, 1.6), (−33.5, 41, 1.6), (53, 32, 1.6).
- Neon: `jajo_rdzen` #FFA83E, `ogien` #FFB35C, `zar` #FF6A1F. Skorupki jaj `jajo` #E9C48C, `jajo2` #DDAF70: przezroczystość ok. 0,5
  (Glass albo SmoothPlastic).
- Nowe kolory (do `KitColors`): piaskowiec `piask` #94694F, `piask2` #7E5744, `piask3` #AE8566, `piask4` #69493D (Sandstone); bazalt
  `bazalt` #45434C, `bazalt2` #57545E, `bazalt3` #35343C (Basalt); wargi nor `warga` #C09A72, `warga2` #77727A; wnętrza `nora` #2A1E1C,
  `czern` #0E0B0C; piasek `piasek` #A89272, `piasek2` #978163, `piasek3` #AE997A, `slad` #7C6A54, `popiol` #8C857E, `popiol3` #9E968D (Sand);
  pancerz `pancerz` #E0BE86, `pancerz2` #CBA167, `pancerz3` #A67A48, `staw` #6B4730, `wnetrze` #3A2620, `zadlo` #4A2C22
  (SmoothPlastic), `nici` #CFC4AE; wóz `drewno` #6E5B49, `deski` #88745C, `belki` #4E4034, `plotno` #7D4A3A, `plotno2` #CDBB98,
  `metal` #2C2A2E; `dzban` #A8603E, `dzban2` #C47C52, `dzban_c` #4A2C22; kamień `glaz` #8D8577, `glaz2` #756E63, `glif` #3E3A38,
  `turkus` #4F9A94; `kosc` #E2D9C4, `kosc2` #C8BCA2, `oczodol` #1A1512; krzaki `kora` #5E5246, `wegiel2` #3A322E.
- Bez krwi (kości i pancerz stare, suche i czyste), bez krzyży i symboli religijnych, nic nie wisi; koła wozu mają po 7 szprych.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Gniazda Skorpionów v01 (Blender, 25 134 trójkąty, 22 obiekty, obrys 138 × 133 st., skały do 63 st.,
  95 nor), montaż `art/zespol/swiat/gniazda-skorpionow/v01_montaz.png`.
