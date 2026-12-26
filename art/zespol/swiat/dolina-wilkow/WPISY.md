# Wpisy do plików wspólnych: swiat.dolina-wilkow v03

## v03 (2026-12-26): odciski w śniegu, klatka żebrowa, miejsce Elity
- **Tropy** są teraz zagłębieniami: dno tylko trochę ciemniejsze od śniegu (`slad` #8C9FBC, `slad2` #7388A9 na zacienionym stoku),
  cienki brzeg wypchniętego śniegu, jasny z jednej strony. Trzy kształty (wyraźny, na wpół zawiany, poślizg), różne wielkości
  i skręty. Żaden odcisk nie wypada pod kością, czaszką ani zaspą (`BONES` w `build.py`).
- **Klatka żebrowa**: łoś leży na grzbiecie na wpół w śniegu, pochylony; każde żebro to jedna ciągła bryła (`tube`), jedno złamane,
  jednego brak. Rogi czaszek też są jedną bryłą. Rogata czaszka leży obok kości, szlak omija ją łukiem.
- **Miejsce Elity**: wydeptany krąg, wokół niego odciski półtora raza większe, rysy pazurów w śniegu i na skałach po obu stronach
  (`rysa` #262B36, `rysa2` #98A0AE, w grupie `kosci`, bez kolizji), rozrzucone kości. Koło bez zmian: 20,1 (dane: 18,6).
- Rozgrzebany śnieg z grudami przed trzema jamami.
- **Druga runda krytyki:** żaden odcisk nie leży pod czaszką ani rogami (`BONES` zna teraz rogi, a skrypt sprawdza każdy odcisk na końcu), koniec rogu nie
  wchodzi w śnieg, rysy na skałach wystają 0,05 i mają cienki jasny brzeg, luźne kości mają pełne kłykcie zachodzące na trzon.
- 28 793 trójkąty, 34 siatki; kolizje, miejsca i światła bez zmian.

## v02 (2026-12-26): tropy i udeptany śnieg
- **Tropy**: odcisk 1,85 st. w świecie (było ok. 3,5), krok 4,3 st.; cztery czytelne szlaki (bliska jama → brama, daleka jama →
  wschodnia jama, rozpadlina → brama, skała pantery → bliska jama). Odciski na siebie nie zachodzą; gdzie szlaki się krzyżują,
  drugi trop jest zadeptany. Leżą 0,05 (sztuka) nad udeptanym śniegiem.
- **Udeptany śnieg**: jedna płaszczyzna od bramy przez plac do dna rozpadliny (były trzy nałożone łaty), falisty brzeg w dwóch
  tonach (`udeptany` → `snieg2`), a zewnętrzny brzeg schodzi pod śnieg.
- `build.py` ma teraz ściany podłogi rozpadliny zwrócone do góry, tak jak poprawiony wcześniej plik w `do_importu`, więc konwersja
  z `v02.glb` niczego nie cofa. Reszta modelu bez zmian (porównane trójkąt po trójkącie). 21 213 trójkątów.

(Niżej opis v01.)

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu duża
i wysoka (lekcja z R13: „trochę wyżej, więcej klifów”).

## Co to jest
Dolina Lodowych Wilków: dom lodowych wilków i śnieżnych panter (`frostpeak_valley`, Lodowe Szczyty, 70–75), pierwsze
łowisko w ośnieżonych górach. Celowo inna niż Wilcze Legowisko (zielona skalna turnia) i Jaskinie Yeti (łupkowe urwisko).
- **Wilk z lodu**: naturalna bryła lodu na łupkowej stopie, wycięta przez wiatr, **61 st.** wysoka. Ze szlaku widać profil
  wyjącego wilka: pysk w górę w lewo, otwarta paszcza z soplami, uszy i grzywa z lodowych ostrzy z wiatrem w prawo. Z bliska
  to nadal płaty lodu, skała i śnieg; ze szczelin, oczodołu i paszczy bije blady niebieski blask.
- **Rozpadlina**: lodowiec za wilkiem pęknięty na dwoje. Dno (szer. ok. 14 st., długość 57) jest płaskie i do przejścia,
  ściany 24–33 st., niebieskie światło, na ślepym końcu kryształy.
- **Lodowy most** nad rozpadliną (z = 24), wejście szeroką śnieżną rampą od wschodniej strony placu; za mostem półka przy
  karku wilka.
- **Trzy jamy wilków** pod przechylonymi płytami łupku: oszronione kępki sierści, posłania ze śniegu, stare czyste kości.
- **Czatownia pantery**: samotna skała z półką na 17 st. i ostrym zębem z tyłu (24 st.).
- **Zgubiona skrytka trapera**: niski daszek ze skór przy głazie, kufer, beczki, zwinięte skóry, rakiety śnieżne i latarnia,
  która wciąż się pali (jedyne ciepłe światło).
- **Stare drogowskazy**: pięć stojących kamiennych słupów i jeden przewrócony, wyblakły pas farby i trzy nacięcia (znak
  „wilki”); prowadzą od szlaku przez plac do rozpadliny.
- Zaspy wyrzeźbione wiatrem, karłowate sosny zgięte pod śniegiem, głazy w lodowych skorupach, tropy łap.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **20 302 trójkąty** (limit ~30 000, największy obiekt 1 754), 26 obiektów
  `wilki_<element>` + sześcian 1 stud `world_ice_wolf_valley_01__ref` w początku sceny (znacznik, nie renderować). Każdy
  obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu:
  `wilk_szyja` 192, `wilk_futro` 728, `wilk_grzywa` 126, `wilk_glowa` 452, `wilk_blask` 128, `wilk_snieg` 82, `wilk_skala` 898;
  `lodowiec_z` 1598, `lodowiec_w` 560, `lodowiec_skaly` 1754, `szczelina` 916, `most` 220, `szczyt` 88, `rampa` 1616,
  `odlamki` 320; `legowiska` 1394, `czatownia` 696, `kosci` 1092, `slady` 884, `plac` 30; `zaspy` 846, `sosny` 1750, `sosny2` 1750,
  `glazy` 654; `drogowskazy` 452, `skrytka` 1076.
- Proponowana nazwa: `world_ice_wolf_valley_01` (Data/WorldModels, rola `"camp"`, mapa `frostpeak`).
- Początek = środek modelu na poziomie śniegu; wejście od −Y między dwoma wysokimi drogowskazami, lodowiec w +Y.
  Obrys x −65…71, y −65…74 = **136 × 140 studów**, wys. 61. Stopy skał schodzą do −2,6.
- Rampa (środek, x, y, z): (35, −46, 0) → (49, −39, 4.2) → (56.5, −24, 9.6) → (57.5, −6.5, 15.2) → (53.5, 10, 20.2) → (45, 22, 24) →
  (36.5, 29.5, 24); spadek do 18°, między zaspami na brzegach ok. 7,5 st. szerokości. Most: (28, 33, 24) → (15.5, 33, 24), dalej półka
  (6, 32) → (1.5, 25) → (3, 20).
- Wilki, pantera, postacie, dalekie góry i ciemne świerki na renderach są tylko dla skali, **nie ma ich w GLB**.

## Miejsce (sprawdzone na wysokościach z Logic/RegionTerrain i danych mapy)
- **`at = { x = −470, z = 245 }`, `rot = 90`** (front na zachód do szlaku nad Harpi Staw, lodowiec plecami do Stopnia,
  który wspina się na przełęcz). Blender +Y → wschód, +X → południe. Przód stoi na płaskim dnie doliny (y 2,4–4), pod
  lodowcem teren rośnie do ok. 12, więc bryła wtapia się w zbocze.
- To już dziś miejsce wilków: `frostpeak_valley_6` (−509, 248) wypada na placu i jest naturalną grupą obozu.
- Odległości od początku modelu: krawędź szlaku 91 st. (od frontu modelu ok. 9), Skała Wycia `howlRock` 224,
  kotwica `fp_howl_offering` 227, kryjówka `frostpeak_frozencamp` 291, najbliższy punkt odrodzenia (−700, 56) 298, przybycie na
  łowisko (−682, 7) 319, przybycie Harpich Skał 226, posterunek `outpost_frostpeak` 366, `harpy_rocks` 265, najbliższy NPC (`cairn`)
  339. Popielne Schody wchodzą na mapę na południowym wschodzie przy Lodowej Straży, ponad 1000 st. stąd. Żaden krąg
  `avoid`, NPC, kotwica, potok ani droga nie wypada w modelu.
- **Zastępuje** proceduralne ozdoby `wolfDen` i `gnawedBones` z `Logic/FrostpeakGen/Homes.luau`, które dziś stają w tym miejscu
  (jamy −512, 269 i −536, 289; kości −495, 274, −498, 291 i −507, 315): po dodaniu kręgu same znajdą miejsce obok. Żaden build
  z `Logic/FrostpeakGen/Valley.luau` nie koliduje: `howlRock` (zadanie `side_fp_howl`), `trapperCamp`, `leopardLedge` i kopiec
  **zostają**, więc `replacesBuilds` jest puste.
- `Data/Areas/frostpeak.luau`: nowe `sites.iceWolfValley = { x = −470, z = 245, rot = 90 }` i krąg `avoid` `at("iceWolfValley", 90)`.
  Nowe miejsca dostaną grupy `frostpeak_valley_2` (−446, 218) i `frostpeak_valley_6` (jeśli nie zostanie grupą obozu) oraz stado
  `frostpeak_valley_pack2` (−448, 227); trasa `pack3` ma punkt (−463, 253) w modelu i też się przeliczy. `frostpeak_valley_7`
  (−469, 337) jest 92 st. od środka, tuż za kręgiem. Trasy i węzły zbierania trzeba sprawdzić testami; ja ich nie uruchamiałem.

```lua
{
	id = "ice_wolf_valley",
	model = "world_ice_wolf_valley_01",
	map = "frostpeak",
	role = "camp",
	at = { x = -470, z = 245 },
	rot = 90,
	ground = { samples = { { 0, -34 }, { -30, -40 }, { 30, -48 }, { 0, -60 }, { 14, -14 } }, sink = 0.2 },
	pads = {
		{ x = 2, y = 6, rIn = 62, rOut = 78, h = 0, material = "Snow" },
	},
	clear = 90,
	persistent = false,
	replacesBuilds = {},
	sites = { "iceWolfValley" },
	camp = {
		area = "frostpeak_valley",
		kind = "iceWolf",
		plaza = { { 1, -32, 15 } },
		gate = { 0, -61 },
		door = { 0, -69 },
	},
}
```
- Zmierzone na siatce GLB: plac ma 16 st. promienia bez przeszkód (tropy i udeptany śnieg są płaskie); na linii droga → brama →
  plac najbliższa przeszkoda jest 8 st. od osi; w rozpadlinie wolne przejście aż do kryształów na końcu (y 52).
- Od `door` do krawędzi szlaku jest ok. 5 st. płaskiego śniegu, nowa droga nie jest potrzebna. Można dodać krótki odnóg
  `{ points = { −549, 245, −537, 245 }, width = 8, material = "Salt" }`.

## Teren i kolizje
- **Dziur nie trzeba**, ale potrzebny jest **pad** (wyżej): wycina półkę w zboczu pod rozpadliną, gdzie teren jest dziś do 9 st.
  nad placem. Dno rozpadliny leży 0,06 st., a tropy 0,09 st. nad zerem, więc teren pod modelem nie może wystawać nad 0.
  Za lodowcem (y > 68) teren może wrócić do swojej wysokości; zasłoni go skała.
- Kolizja z siatki (PreciseConvexDecomposition): `wilk_szyja`, `wilk_skala`, `lodowiec_z`, `lodowiec_w`, `lodowiec_skaly`, `szczelina`,
  `czatownia`, `legowiska` (płyty i boki; wnętrza jam puste). **Chodzone podłogi**: `rampa`, `szczyt`, `most` (najlepiej `deck` albo pochylone pudełka
  po punktach wyżej). Brzeg mostu i rampy nie ma poręczy; upadek do rozpadliny to 24 st. i zawsze da się z niej wyjść.
- Proste kształty: `drogowskazy` (pudełka), `glazy` (kule), pnie sosen (walce), kufer, beczki i głaz `skrytka`.
- Bez kolizji: `wilk_futro`, `wilk_grzywa`, `wilk_glowa`, `wilk_blask`, `wilk_snieg`, `odlamki`, `slady`, `plac`, `zaspy`, `kosci`, gałęzie, daszek.
- Jamy (wyjścia potworów): (−17, −19), (−46, −18), (36, −16). Pantera: (−49, −37, 17,5). Miejsce dla przywódcy stada:
  koniec rozpadliny (20, 48).

## Światła i kolory
- PointLight (Blender x, y, z): rozpadlina #52ADFF zasięg 30 w (23.6, 24, 9) i (19.7, 46, 10), zasięg 16 w (22, 9, 6); wilk #73CCFF
  zasięg 24, słabe, w (−33, −8, 40) i (−14, −14, 24); latarnia #FF9947 zasięg 16 w (27.5, −39, 3.2), może lekko migotać.
- Neon: `lod_blask` #9BEAFF, `ogien` #FFB35C; słabo świecące `lod_g` #2C86C8 (Glass/Ice albo Neon z przyciemnieniem).
- Nowe kolory (do `KitColors`): łupek `skala` #5F6673, `skala2` #757C89, `skala3` #4A505E, `mrok` #0A0E18 (Slate); śnieg `snieg` #E4EAF1,
  `snieg2` #CBD6E4, `udeptany` #B9C5D6, `slad` #5C74A0 (Snow); lód `lod` #BFE3F0, `lod2` #86BCD6, `lod3` #4F8DB4 (Ice); `igly` #24442F,
  `igly2` #2F5640, `kora` #3B2E26; `futro` #C9D4E2, `futro2` #8FA3BF (Fabric); `kosc` #DCD0B4, `kosc2` #B8AA8C, `rog` #5E5246,
  `oczodol` #18161A; `drewno` #6B4A30, `deski` #8A6644, `skora` #654A38, `plotno` #7F5A42, `metal` #2B2B30, `lina` #A8946C; `slup` #7F7D7C,
  `znak` #8F5A3E.
- Bez krwi (kości stare i czyste), bez krzyży i symboli religijnych; drogowskazy to same słupy bez ramion, latarnia stoi na
  pieńku, nic nie wisi oprócz sopli.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Dolina Lodowych Wilków v01 (Blender, 20 302 trójkąty, 26 obiektów, obrys 136 × 140 st., wilk z lodu
  61 st., rozpadlina z mostem, trzy jamy), montaż `art/zespol/swiat/dolina-wilkow/v01_montaz.png`.
