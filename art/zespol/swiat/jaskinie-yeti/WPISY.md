# Wpisy do plików wspólnych: swiat.jaskinie-yeti v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu
duża i wysoka (lekcja z R13: „trochę wyżej, więcej urwisk”).

## Co to jest
Jaskinie Yeti: dom yeti na Zboczach Yeti (Lodowe Szczyty, 71–80, PLAN §10: „jaskinie śnieżne, yeti rzuca
śnieżkami/głazami”). Strome urwisko z chłodnego łupku, śniegu i niebieskich nacieków lodu, z poszarpaną koroną rogów
do **66 st.**, a w nim trzy jaskinie na trzech wysokościach:
- **A, lodowa grota (poziom 0):** wylot 22 st. szeroki, łuk do 20,5 st., pod wargą z olbrzymich sopli; w środku sala
  27 st. w głąb ze świecącymi niebieskimi ścianami lodu, kryształami, dwiema kolumnami i wielkim gniazdem.
- **B, legowisko (taras z = 14, wschód):** wylot 11 × 12 st., na progu gniazdo z gałęzi świerka i kudłatego futra.
- **C, czatownia (taras z = 31, zachód):** wylot 10,5 × 11 st., posłanie z futra, stos głazów i piramida śnieżek.

Jedna szeroka droga łączy wszystko: śnieżna rampa z niecki (10 st. szer.) → taras B → pochyła półka nad wylotem groty
(ok. 14 st. szer.) → taras C. Na obu tarasach i przy grocie leży amunicja: piramidy olbrzymich śnieżek i stosy głazów.
Ślady domu yeti: gniazda, ułożone kamienie, stare czyste kości (żebra małego mamuta, czaszki baranów), olbrzymie odciski
stóp. Przy bramie ostrzeżenie: podarty namiot wyprawy, sanie zgniecione śnieżką i latarnia, która wciąż słabo świeci.
Na zachodzie zamarznięty wodospad (41 st.) z lodowym stawem; dookoła ośnieżone świerki i lodowe słupy (dwa z nich
tworzą bramę). Przed urwiskiem szeroka, płaska śnieżna niecka.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **22 549 trójkątów** (limit ~30 000, największy obiekt 1 952), 23 obiekty
  `yeti_<element>` + sześcian 1 stud `world_yeti_caves_01__ref` w początku sceny (znacznik, nie renderować). Każdy
  obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu:
  `skala_dol` 810 i `skala_gora` 742 (ściany pod i nad tarasami), `korona` 958 (rogi i nawisy śniegu), `grzbiet` 164
  (śnieżny stok z tyłu), `ostrogi` 752, `snieg_polki` 832, `tarasy` 486, `rampa` 460, `grota` 980, `sople` 464, `nacieki` 1216,
  `wodospad` 1398, `kule` 1044 (śnieżki), `glazy` 890, `slady` 1829 (odciski stóp), `slupy` 778, `swierki` 1536,
  `swierki2` 1952, `zaspy` 262, `legowiska` 988, `kamienie` 1768, `kosci` 1306, `wyprawa` 934.
- Proponowana nazwa: `world_yeti_caves_01` (Data/WorldModels, rola `"camp"`, mapa `frostpeak`).
- Układ (Blender (x, y, z) → gra (x, z, −y)): początek = środek niecki przed grotą na poziomie śniegu. Urwisko w +Y,
  brama i wejście od zachodu (−X). Obrys x −73…75, y −74…59 = **148 × 133 studów**, wys. 67 (sam środek: urwisko
  130 × 70). Stopy skał i słupów schodzą do −4,5.
- Rampa (środek, x, y, z): (30, −50, 0) → (41, −51.5, 3.2) → (50.5, −46, 6.8) → (56, −33.5, 10.8) → (57, −17.5, 14); spadek
  do 18°. Półka nad grotą: z 14 (x 28) do 31 (x −20), ok. 19,5°.
- Yeti, postacie, dalekie góry i ciemne sosny na renderach są tylko dla skali, **nie ma ich w GLB**.

## Miejsce (sprawdzone na wysokościach z Logic/RegionTerrain)
- **`at = { x = −168, z = −702 }`, `rot = 180`** (front na południe, urwisko plecami do krawędzi mapy): górna półka Zboczy
  Yeti (y 55 + rzeźba). Pod całym modelem przed ścianą teren ma dziś 57,2–58,8, za nią łagodnie rośnie w stronę
  krawędzi (61 na z −750, 66 na z −762). To dzisiejsze miejsce Legowiska Yeti (site `yetiDen` −150, −690).
- Zastępuje: build **"yetiDen"** (`Logic/FrostpeakGen/Slopes.luau` `yetiDen()`: nisza pod nawisem 30 × 18). Zostają
  `yetiBoulders` (−370, −520), `avalanche` (−86, −560), Lodowa Grota (`grottoMouth`, inna jaskinia: wejście do lochu)
  i nory `YetiBurrow_1…4`. Małe jaskinie `yetiCave` z `Logic/FrostpeakGen/Homes.luau` stają przy stadach poza kręgiem.
- Odległości od początku modelu: droga do Groty 127 st., Lodowa Grota 138, krąg lawiny 133 od brzegu, kotwica
  `fp_avalanche_horn` 180, Eskil (`horn`) 346, `mammoth_graveyard` 400, `harpy_rocks` 1246, kryjówka
  `frostpeak_frozencamp` 771, `frostpeak_tuskcamp` 422. Żaden NPC, kotwica zadania ani punkt odrodzenia nie wypada w modelu.
- `Data/Areas/frostpeak.luau`: `sites.yetiDen` przenieść na `{ x = −168, z = −702, rot = 180 }`, krąg `avoid`
  `at("yetiDen", 30)` → `at("yetiDen", 92)`. Dwie z 7 grup obszaru stoją dziś w tym kręgu i dostaną nowe miejsca:
  `frostpeak_slopes_4` (−181, −672; dokładnie na placu, naturalna grupa obozu) i `frostpeak_slopes_6` (−223, −744).
  Trasy stad (`Data/Packs/frostpeak`) i węzły zbierania trzeba po zmianie kręgu przeliczyć testami; ja ich nie uruchamiałem.
- **Droga:** dzisiejsza droga do Groty biegnie obok w wykopie (na z −655 ma y 51,5, skarpa jest nie do przejścia).
  Dopiero koło z −706 jest na poziomie półki. Dlatego potrzebny krótki odnóg:
  `{ points = { −244, −656, −270, −690, −297, −706 }, width = 8, material = "Salt" }` (sprawdziłem: cała linia jest
  chodliwa, y 57–58,6).

```lua
{
	id = "yeti_caves",
	model = "world_yeti_caves_01",
	map = "frostpeak",
	role = "camp",
	at = { x = -168, z = -702 },
	rot = 180,
	ground = { samples = { { 0, -36 }, { -40, -44 }, { 30, -50 }, { 0, -10 }, { -60, -46 } }, sink = 0.2 },
	pads = {
		{ x = 0, y = -30, rIn = 58, rOut = 72, h = 0, material = "Snow" },
	},
	clear = 92,
	persistent = false,
	replacesBuilds = { "yetiDen" },
	sites = { "yetiDen" },
	camp = {
		area = "frostpeak_slopes",
		kind = "yeti",
		plaza = { { 2, -35, 14 } },
		gate = { -50, -44 },
		door = { -76, -46 },
	},
}
```
- Linia plac → brama → droga jest wolna: najbliższa przeszkoda 4,8 st. od osi (północny słup bramy), od placu do groty
  3,5 st. (gniazdo w sali); plac ma 15–17 st. promienia bez przeszkód.

## Teren i kolizje
- **Dziur nie trzeba**, model stoi na poziomie 0. Pod nim wystarczy wyrównanie śniegu (pad wyżej): odciski stóp leżą
  0,07 st. nad zerem, podłoga groty 0,08, lód stawu 0,12, więc teren nie może wystawać nad 0. Wnętrze groty (x ±11, y do 17)
  też musi mieć teren ≤ 0. Za ścianą (y > 20) teren może być dowolny, do ok. 20 st. nad zerem schowa go skała.
- Kolizja z siatki (PreciseConvexDecomposition): `skala_dol`, `skala_gora`, `grota` (ściany i strop; wnętrze puste), `ostrogi`,
  `grzbiet`. **Chodzone podłogi:** `tarasy` i `rampa` (wierzch to jedna ciągła powierzchnia; najlepiej jako `deck` albo
  pochylone pudełka po punktach wyżej). Proste kształty: `slupy` i pnie świerków (walce), `glazy`, `kule` (kule),
  kopce `kamienie`, śnieżka na saniach, wodospad (pudło).
- Bez kolizji: `sople`, `nacieki`, `slady`, `snieg_polki`, `korona`, `zaspy`, `kosci`, `legowiska`, namiot, sanie, latarnia, gałęzie.
- Jaskinie B i C są płytkie (9,5 st., potem czarna ściana), bez portalu; dobre miejsca wyjścia yeti: (44, −4, 14), (−38, 4, 31).
- Miejsca rzutu śnieżkami/głazami (stoi yeti, obok zapas): (34.5, −11, 14), (−20.5, −5, 31), na dole (−14, −27).

## Światła i kolory
- PointLight (Blender x, y, z): grota #4CADFF zasięg 30 w (0, 11.5, 9) i zasięg 22 w (−3, −1, 11); kryształy #66CCFF zasięg 10:
  (−41.6, 8, 32.8), (48, 6, 15.9), (−49, −18, 2.3); latarnia wyprawy #FF9E4C zasięg 12 w (−37.3, −29.9, 2.3), słaba
  (jedyne ciepłe światło, może lekko migotać).
- Neon: `lod_blask` #7FE8FF, `ogien` #FFB35C; słabo świecące ściany groty `lod_g` #2C86C8, `lod_g2` #1D5F9E (Glass/Ice albo Neon
  z przyciemnieniem).
- Nowe kolory (do `KitColors`): łupek `skala` #66748C, `skala2` #7C8BA4, `skala3` #535F76, `kamien` #7C828C, `kamien2` #5F6671,
  `ciemny` #252C3A, `mrok` #0A0E18 (Slate); `snieg` #E4EAF1, `snieg2` #CBD6E4, `slad` #4F6A9C, `sciezka` #C2CCDA (Snow); lód
  `lod` #A9D6EA, `lod2` #6EA7C4, `lod3` #3F7FA8 (Ice); `igly` #24442F, `igly2` #2F5640, `kora` #3B2E26, `galaz` #5A4532;
  `futro` #D9DCE0, `futro2` #AEB6C2 (Fabric); `kosc` #DCD0B4, `kosc2` #B8AA8C, `rog` #5E5246, `oczodol` #18161A; wyprawa
  `plotno` #B5652F, `plotno2` #8E4A26, `plotno3` #D2B98A, `koc` #3A5276, `drewno` #6B4A30, `deski` #8A6644, `metal` #2B2B30, `lina` #A8946C.
- Bez krwi (kości stare i czyste), bez krzyży i symboli religijnych, nic nie wisi oprócz lodu; namiot ma pojedynczy
  maszt, bez skrzyżowanych żerdzi.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Jaskinie Yeti v01 (Blender, 22 549 trójkątów, 23 obiekty, obrys 148 × 133 st., urwisko 66 st., trzy
  jaskinie), montaż `art/zespol/swiat/jaskinie-yeti/v01_montaz.png`.
