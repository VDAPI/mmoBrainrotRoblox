# miasto.rynek-dodatki (R21): Sala Sław i donice na Rynku, wersje v1, v2 i v3

Budowa: `python3 build.py --variant 1|2|3 [--render 1,2 | 3 | 4,gora] [--samples 24] [--pct 100] [--no-glb]`
(`3` osobno, bo przestawia donice), karta: `python3 karta.py 1|2|3`. Scena renderów: `scena.py` (nigdy nie eksportowana).
Posągi, napisy na tablicy i tabliczkach, postacie, domy i ratusz w renderach to rekwizyty, nie części modelu.

- **v1 „wiata kupiecka”**: ciemna drewniana wiata na 4 słupach z kamiennymi stopami, stromy szczyt od frontu, łupek,
  świecąca latarenka na kalenicy, złoty wieniec i 4 tarcze klas. Kwadratowe cokoły. Donice: ośmiokąt z ławką dookoła
  (a: dwie strzyżone kule, b: skręcony stożek).
- **v2 „kamienny portal”**: tablica w kamiennym portalu między dwiema wieżyczkami z łupkowymi hełmami, kamienny szczyt
  z wieńcem, chorągwie klas na wieżyczkach. Cokoły ze ściętymi narożnikami i kolumienkami, między nimi kamienne latarnie.
  Donice: okrągła rzeźbiona misa na stopniu (a: trzy talerze, b: strzyżona kostka).
- **v3 (= v1 po uwagach krytyka)**: bez wieżyczki na kalenicy; gładkie złote pąki na szczytach; ściana nad i obok tablicy
  zamknięta ciemnymi deskami w płaszczyźnie tablicy (z 8.3–10.75); deski szczytu jaśniejsze od belek; tylny szczyt z
  zastrzałami i złotym rombem; cokoły ze ściętymi rogami, kolumienkami i murem z całych ciosów (ciemne przy ziemi i pod
  gzymsem). Donice: 5 kęp po 2 drobne kwiaty (co trzeci żółty), stożek ścięty i zaokrąglony na 8.3, nierówna dolna kula;
  stopa donicy w kolorze `kamien`, a wsporniki ławki z drewna (zwolniona siatka na żółte kwiaty).

## Budżet i wymiary (studs, układ Blendera: x w prawo, y w głąb, front −Y, z w górę; pivot (0, 0, 0) na gruncie)
| plik | korzeń | trójkąty | siatki | x | y | wys. |
|---|---|---|---|---|---|---|
| v1_pawilon.glb | city_fame_01 | 2411 / 3000 | 14 / 14 | −16.20..16.22 | −12.23..2.62 | 27.3 |
| v1_donica_a.glb | city_planter_a_01 | 498 / 500 | 6 / 6 | ±2.93 | ±2.93 | 8.50 |
| v1_donica_b.glb | city_planter_b_01 | 476 / 500 | 6 / 6 | ±2.93 | ±2.93 | 9.20 |
| v2_pawilon.glb | city_fame_02 | 2988 / 3000 | 14 / 14 | −16.21..16.20 | −12.21..2.44 | 22.55 |
| v2_donica_a.glb | city_planter_a_02 | 487 / 500 | 6 / 6 | ±2.99 | ±2.84 | 8.80 |
| v2_donica_b.glb | city_planter_b_02 | 483 / 500 | 6 / 6 | ±2.99 | ±2.84 | 8.90 |
| v3_pawilon.glb | city_fame_03 | 2999 / 3000 | 14 / 14 | −16.20..16.20 | −12.20..2.62 | 22.75 |
| v3_donica_a.glb | city_planter_a_03 | 500 / 500 | 6 / 6 | ±2.93 | ±2.93 | 8.45 |
| v3_donica_b.glb | city_planter_b_03 | 478 / 500 | 6 / 6 | ±2.93 | ±2.93 | 8.30 |

Donica dziś 4 × 4; nowa mieści się w 6 × 6 (dozwolony 1 stud z każdej strony). Bez tekstur, 0 PointLight.

## Miejsce w świecie
Jeden model na całą salę (tablica i 4 cokoły). Pivot = `Data/Town/fame.board` (240, −26), facing 180, y gruntu.
Dla facing 180: świat x = 240 + x Blendera, świat z = −26 − y Blendera. W układzie `fameHall` (lokalne Roblox, front −Z):
lokalne x = −x Blendera, lokalne z = y Blendera, lokalne y = z Blendera. Model zakłada równy grunt pod tablicą i cokołami.
Tył (podłoga 1.75, okap do 2.62) nie dochodzi do znaku ratusza (y Blendera +3.5). Drzwi ratusza (x −14) zostają wolne.

## Tablica: dokładny prostokąt tekstu (bez zmian wobec dzisiejszego kodu)
- Część `fameBoard` zostaje: **12 × 6 × 0.4**, środek lokalnie **(0, 5, 0)**, czyli x −6..6, wysokość 2..8.
- Tekst na obu ścianach: Front lokalne z = −0.2 i Back z = +0.2; 50 px/stud = 600 × 300 px. Nic nie wchodzi w ten prostokąt:
  złota rama zaczyna się na x ±6.0 i na wysokościach 2.0 / 8.0; narożne guzy zachodzą na sam róg pola 0.12 × 0.13 studa.
- Model ma za częścią własne pole (`deski`, grubość 0.34, ściany na ±0.17), więc część może być `Transparency = 1`.

## Cokoły i tabliczki (te same punkty i wysokość)
| nr (klasa) | świat x, z | lokalne Roblox x, z | Blender x, y |
|---|---|---|---|
| 1 Wojownik | 226, −16 | +14, −10 | −14, −10 |
| 2 Łowca | 232, −16 | +8, −10 | −8, −10 |
| 3 Mag | 248, −16 | −8, −10 | 8, −10 |
| 4 Kapłan | 254, −16 | −14, −10 | 14, −10 |

- Wysokość stania **3.7** (`FameStatue.TOP` bez zmian), środek posągu w środku cokołu. Płaski wierzch 3.7 × 3.7 (v1),
  3.76 × 3.76 ze ściętymi rogami (v2), 3.86 × 3.86 ze ściętymi rogami (v3). Podstawa 4.4 × 4.4.
- Część `famePlinth` zostaje: **2.6 × 1.3 × 0.12**, środek lokalnie do cokołu **(0, 1.8, −1.46)**, tekst na Front (z −1.52),
  60 px/stud. Ściana cokołu na −1.40, złota ramka dookoła (wystaje do −1.56). Punkt posągu (tabliczka × (0, 1.9, 1.46)) bez zmian.
- Z `fameHall` dla tagu `fame` wypadają: podstawa, filary, ramy, daszek, herb, latarnie, stopnie, tarcza klasy (jest w modelu).
  Zostają tylko części `fameBoard` i `famePlinth` ×4. Hale areny i turnieju: nie ruszać.

## Kolizje (układ Blendera: środek x, y; rozmiar; od–do wysokości)
Siatki modelu `CanCollide = false`, `CanQuery = false`; niewidoczne pudła:
- cokół ×4: 4.4 × 4.4, 0–0.5; 3.7 × 3.7, 0.5–3.7.
- tablica: (0, 0), 12.8 × 0.7, 0.9–8.5.
- **v1**: podłoga (0, −1.43) 18.6 × 6.35, 0–0.4; stopy słupów (±7.45, 0.35) i (±7.45, −3.6) 1.8 × 1.8, 0–3; słupy tamże
  1 × 1, 3–10.3; boczne deski (±7.45, −1.6) 0.5 × 2.5, 0.4–2.8. Dach bez kolizji.
- **v2**: podłoga (0, −0.75) 14.4 × 4.9, 0–0.4; wieżyczki (±8, 0.1) walec r 1.6 (stopa r 2.1 do 1.0), 0–14;
  mur nad tablicą (0, 0) 13.6 × 1.5, 8.4–11.6 i cokół muru 0–1.3; latarnie (±11, −10.6) 1.1 × 1.1, 0–4.6. Dach bez kolizji.
- **v3**: jak v1, dodatkowo ściana nad tablicą (0, 0.3) 14 × 0.8, 8.3–10.75. Donice v3 jak v1.
- donica **v1**: walec r 2.95, 0–1.35 (ławka) i r 2.0, 1.35–2.1; pień r 0.3 do 4. **v2**: walec r 2.9, 0–0.64 i r 2.5, 0.64–2.65; pień.
  Liście i kwiaty bez kolizji.

## Sloty Kit (propozycja, wersję wybiera właściciel)
```lua
-- filler(model, height, anchor { -środek x, -środek y Blendera }, sink)
["prop:fameHall"] = filler("city_fame_01", 27.3, { -0.007, 4.804 }, 0),
["prop:plazaPlanterA"] = filler("city_planter_a_01", 8.5, { 0, 0 }, 0),
["prop:plazaPlanterB"] = filler("city_planter_b_01", 9.2, { 0, 0 }, 0),
-- v2: city_fame_02 22.55 { 0.002, 4.885 }; city_planter_a_02 8.8; city_planter_b_02 8.9 { 0, 0 }
-- v3: city_fame_03 22.75 { 0, 4.79 }; city_planter_a_03 8.45; city_planter_b_03 8.3 { 0, 0 }
```
Zamiast `prop:fameHall` można wstawić pawilon jak `city_champions_01` (Data/Town/models, Util/TownModels z polem `fame`), ale
wtedy trzeba zachować tagi `FameBoard` / `FamePlinth`. Donice na `plaza` (kind `planter`): warianty na zmianę, a = nieparzyste
`i`, b = parzyste; każda para na Rynku ma wtedy oba. `TownTerrain.plazaSize.planter` 4 × 4 → 6 × 6 i sprawdzić odstępy
w `town.spec`. Donica (256, −8) ma 2.8 studa do cokołu 4.

## KitColors (nazwa siatki bez przedrostka; te same w v1 i v2, różnice v3 niżej)
Pawilon `ryn_pawilon_*`: kamien #7E7A72, kamien_ciemny #55524C, kamien_jasny #98938A, kamien_brudny #676155, dach #343B47,
dach_listwy #252A33 (Slate); belki #3B2A1F (Wood); deski #33251C (WoodPlanks); zloto #C9A050 (SmoothPlastic); okna #FFB35C (Neon);
klasa_wojownik #A8483A, klasa_lowca #4A8450, klasa_mag #4672B0, klasa_kaplan #D0AE58 (Fabric; przygaszone kolory `Data/Classes`,
kolejność `Classes.order`).
Donice `ryn_donicaa_*` / `ryn_donicab_*`: kamien #7E7A72, kamien_ciemny #55524C (Slate); lawka #54402F (Wood; też pień i ziemia);
lisc #46683A, lisc_ciemny #2E4A2C (Grass); kwiaty #B5524A (SmoothPlastic).
v3: pawilon `deski` #6A5139 (reszta jak wyżej); donice mają `zolte` #D9B44A (SmoothPlastic), a nie mają `kamien_ciemny`.

## Światła
Model nie ma żadnych. Kod ma dziś 2 przy tablicy i 4 przy cokołach. Jeśli zostają, przy tablicy pasują nowe miejsca latarni
(Blender): v1 i v3 (±7.45, −4.6, 6.3), v2 (±8.0, −1.95, 6.0).

## Treść
Bez krzyży (listwy szczytu to dwa skosy i jedna rozpora u góry, godło = romb w wieńcu), bez ramion z wiszącymi latarniami
(latarnie płasko na słupie / wieżyczce albo na własnym słupku), bez krwi.
