# miasto.zejscia v1, v2, v3: wpisy

`python3 build.py` (10 GLB, `budzet_v*.txt`), `python3 verify.py` (trójkąty, pudła, końce, zgodność stopni, dziury),
`python3 scene.py v1 1,2,3 24`, `python3 karta.py`. Kamień i `kit.py` z `../mur`, odcienie jak mury oporowe v3.

- **v1 „kamienne balustrady”**: wytarte stopnie, pełne murki z pochyłą czapą, słupy z kulą-latarnią, w połowie filary z
  misą ziół, u dołu dwie donice, bluszcz, mech, zacieki. Rampy: grube tralki, bruk w rzędach z koleinami po kołach.
- **v2 „żywopłot i ogień”**: stopnie z krawężnikiem i drobnym brukiem, boki to pięć kamiennych koryt schodkami z
  żywopłotem i lawendą, na słupach żelazne kosze z ogniem. Rampy: niski murek z żywopłotem, płyty i poprzeczne progi.

| Model | v1 tris / siatki | v2 tris / siatki | Limit | Pudło v1 (Blender x; y; z) | Pudło v2 |
|---|---|---|---|---|---|
| schody | 3347 / 11 | 3449 / 13 | 3500 | ±7,97; −2,61..29,25; −1,5..15,31 | ±7,91; −1,15..29,25; −1,5..15,37 |
| balustrada_krolewska | 350 / 5 | 322 / 8 | 350 | ±5; ±0,75; −1,182..3,682 | ±5; ±0,845; −1,182..3,627 |
| balustrada_zachodnia | 350 / 5 | 322 / 8 | 350 | ±5; ±0,75; −1,4..3,9 | ±5; ±0,845; −1,4..3,82 |
| slup | 193 / 6 | 214 / 6 | 400 | ±0,9; ±0,9; −0,6..6,31 | ±0,9; ±0,9; −0,6..6,37 |
| nawierzchnia | 395 / 6 | 314 / 6 | 500 | ±9; ±5,5; −0,4..0 | ±9; ±5,5; −0,4..0 |

- Schody: 23 stopnie, stopnica 28/23, podstopień 9/23 = 0,391; odchyłka od generatora najwyżej 0,088 w pionie (wytarte
  krawędzie) i 0,07 w poziomie. Między balustradami wolne pełne 12. Boki są pełne do z −1,5, z tyłu bez ścian (ziemia tarasu).
- Balustrada: X wzdłuż biegu, w górę ku +X, wysokość 3 nad nawierzchnią, 0,5 pod nią; oba lica gotowe, więc ten sam
  model stoi po obu stronach rampy (nie obracać o 180°, bo spadek się odwróci). Przekroje na x −5 i +5 identyczne.
- **Rozciąganie samego X zmienia spadek** (skala s daje spadek / s). Rozmieszczenie niżej ma skalę 1. Przy innym kroku
  różnica na końcu modułu to 5 × spadek × |s − 1| studa i musi się schować w słupie.
- Nawierzchnia: bieg w górę ku Blender +Y, kładzie się rzędami bez przerw (na styku spoina jak w środku), góra na z 0.

## Rozmieszczenie (t = odległość od dolnego końca, bok = od osi rampy)
W Roblox model schodów i nawierzchni idzie w górę ku −Z, balustrady ku +X (eksport Y w górę).

**Schody Lecznicze** (−70, 152 → 124, dół y 5): jeden model, pivot (−70, 5, 152), obrót 0.
- Do usunięcia: murki `rampSide` rw141 i rw142 (ich lice stoi 5,95 od osi, czyli w balustradzie) i latarnie `rampLantern`
  l005, l006 (zastępują je słupy). Kolizję balustrad daje wtedy po jednym pudle na stronę: bok 6,2..7,6, góra 3,2 nad z = 9/28 t.
- Teren obok leży na 0 do t ok. 22, dalej na 9, więc boki schodów są widoczne i dlatego w modelu mają pełny mur.

**Rampa Królewska** (−264, 56 → −198, 56; szer. 18), obrót nawierzchni −90°, balustrad 0:
- nawierzchnia 6 sztuk na t 5,5 + 11 i, pochylona o 7,77°, długość × 1,009, podniesiona o 0,1 (góra płyty generatora);
- słupy po obu stronach na boku ±9,9, t = 0, 11, … 66 (14 sztuk); balustrady na boku ±9,7, t = 5,5 + 11 i (12 sztuk),
  skala 1: każda wchodzi 0,4 w słupy. Gdyby kul było za dużo: słupy na t 2; 22,67; 43,33; 64 i po 2 balustrady między nimi;
- murki rw130–rw136 kończą się dziś 2–5 studów NAD rampą i stałyby w balustradzie: trzeba je podzielić na krótsze odcinki
  z górą równą rampie w dolnym końcu odcinka i osią na boku ±10,35 (na renderze stoi tam mur tylko do podglądu);
- latarnie l001, l002 do usunięcia.

**Rampa Zachodnia** (−412, 20 → −30; szer. 12), obrót nawierzchni 0, balustrad 90°:
- nawierzchnia 5 sztuk na t 5 + 10 i, pochylona o 10,2°, szerokość × 0,667, długość × 0,924;
- od t ok. 18 rampa jest wcięta w taras (teren obok od razu na 9), więc balustrady tylko na dole: słupy t 0, 10, 20 na boku
  ±6,9, balustrady t 5 i 15 na boku ±6,7 (4 sztuki, skala 1, końce w osi słupa); dwa słupy na górze t 50;
- murki rw137 i rw139 zaczynać od t 20 zamiast 8, rw138 i rw140 bez zmian; latarnie l003, l004 do usunięcia.

**Dzisiejsza kolizja u góry**: `Structures.ramps` kładzie na górnym końcu płytę szer. × szer. wyśrodkowaną NA końcu biegu
(t ± pół szerokości, góra 9,05). Zakrywa ona ostatnie 5 stopni schodów (próg ok. 1,6 studa na t 22) i końcówki ramp. Trzeba ją
przesunąć o pół szerokości w górę biegu, inaczej gracz idzie nad stopniami modelu.

## `Data/Kit.luau` (sloty 1:1; nazwy do uznania; w nawiasie v2)
`size` = wysokość pudła, `sink` = część pudła pod z 0, `anchor` = pivot względem środka pudła (x, z Robloxa). Prefiks „ramp:”
dopisać do `Kit.KEEP_PIECES` (kolizja zostaje z generatora). Obroty z rozmieszczenia są obrotami w świecie; w ramce
`Structures.ramps` (lokalne +X = w górę) schody i nawierzchnia mają −90°, balustrady 0.
```lua
-- like `filler`, but no turn: the rotations above are the model's own (uphill: stairs and paving -Z, rails +X)
local function way(model: string, height: number, anchor: { number }, sink: number): Entry
	return { fit = "height", size = height, city = {
		{ model = model, weight = 1, scale = { 1, 1 }, yaw = false, sink = sink, anchor = anchor },
	} }
end
["ramp:stairs"] = way("city_stairs_healer_01", 16.81, { 0, 13.32 }, 0.0892),   -- v2: 16.87, { 0, 14.05 }, 0.0889
["ramp:railRoyal"] = way("city_ramprail_01", 4.864, { 0, 0 }, 0.243),          -- v2: 4.809, 0.2458
["ramp:railWest"] = way("city_ramprail_02", 5.3, { 0, 0 }, 0.2642),            -- v2: 5.22, 0.2682
["ramp:post"] = way("city_ramppost_01", 6.91, { 0, 0 }, 0.0868),               -- v2: 6.97, 0.0861
["ramp:paving"] = way("city_ramppaving_01", 0.4, { 0, 0 }, 1),                 -- laid pitched, z 0 = its top
```
Bez zaimportowanego modelu zostają pudła generatora.

## `Data/KitColors.luau` (siatki `zej_<materiał>__<Roblox>`)
- v1 i v2: zej_fuga #3F3D3A, zej_k_dark #5E5C59, zej_k_mid #817E79, zej_k_light #8E8B85, zej_zaciek_c #625E58 (Slate);
  zej_mech_c #36522E, zej_ziele #566A49 (Grass); zej_ziemia #352B22 (Ground); zej_lawenda #6A5E82, zej_metal #1E1E22
  (SmoothPlastic); zej_ogien #FFB35C (Neon).
- tylko v2: zej_zywoplot #2C4530, zej_zywoplot_l #46663F (Grass).
0 PointLight. Ziarno na kamieniu i trawie na renderach to zastępstwo materiałów Roblox; GLB ma płaskie kolory.

# v3: mieszanka (schody i słupy z v2, tralki i bruk z v1)

Tam, gdzie v3 mówi inaczej niż wyżej, obowiązuje v3. Zasady kolizji, murków i latarni do usunięcia bez zmian.

| Model | Tris / siatki | Limit | Pudło (Blender x; y; z) |
|---|---|---|---|
| v3_schody | 3500 / 13 | 3500 | ±7,91; −0,8..29,25; −1,5..15,07 |
| v3_balustrada_krolewska | 350 / 5 | 350 | ±4,917; ±0,74; −1,17..3,67 |
| v3_balustrada_zachodnia | 350 / 5 | 350 | ±5; ±0,74; −1,4..3,9 |
| v3_slup | 289 / 6 | 400 | ±0,9; ±0,9; −0,6..6,07 |
| v3_nawierzchnia (= v1) | 395 / 6 | 500 | ±9; ±5,5; −0,4..0 |
| v3_prog (nowy) | 96 / 4 | 120 (własny) | ±10,4; −1,12..1,35; −0,4..0,42 |

- Płomienie: środkowy 1,2 zamiast 1,5, trzy dolne grubsze i odchylone na zewnątrz, #FFB35C (na renderze bez przepalenia).
- Schody: próg między słupami, równo z ich stopą; pierwsze koryto wchodzi w słup; żywopłot ma płaski wierzch i jaśniejszą
  zieleń; spoiny sąsiednich rzędów (krawężnik, bruk stopnia, próg) co najmniej 0,3 od siebie (sprawdza `build.py: apart`).
- Tralki: trzy małe kępy mchu przy stopach tralek (zej_mech_d, o 15% ciemniejszy), bez plam na cokole.
- Próg: kamienny próg u stopy rampy, wyloty rynsztoków i narożne kamienie do słupów. Pivot = środek dolnego końca rampy na
  ziemi (bez podniesienia 0,1), w górę ku Blender +Y.

## Rozmieszczenie v3
- **Schody Lecznicze**: jak wyżej.
- **Rampa Królewska**: nawierzchnia jak wyżej (6 sztuk). Słupy na boku ±9,9, t = 2; 22,667; 43,333; 64 (8 sztuk).
  Balustrady na boku ±9,7, t = 7,417; 17,25; 28,083; 37,917; 48,75; 58,583 (12 sztuk), **skala 1** (moduł ma 9,833; końce
  0,5 od osi słupa, środkowy styk bez szpary). Wysokość = t × 9/66 + 0,1. Próg: t 0, wysokość 0, obrót −90° jak nawierzchnia.
- **Rampa Zachodnia**: nawierzchnia jak wyżej (5 sztuk). Słupy na boku ±6,9, t = 2, 12, 22 i 48 (8 sztuk); balustrady na boku
  ±6,7, t = 7 i 17 (4 sztuki, skala 1); murki rw137 i rw139 od t 22. Próg: t 0, wysokość 0, obrót 0, szerokość × 0,667.

## `Data/Kit.luau` v3
```lua
["ramp:stairs"] = way("city_stairs_healer_01", 16.57, { 0, 14.225 }, 0.0905),
["ramp:railRoyal"] = way("city_ramprail_01", 4.84, { 0, 0 }, 0.2417),
["ramp:railWest"] = way("city_ramprail_02", 5.3, { 0, 0 }, 0.2642),
["ramp:post"] = way("city_ramppost_01", 6.67, { 0, 0 }, 0.09),
["ramp:paving"] = way("city_ramppaving_01", 0.4, { 0, 0 }, 1),
["ramp:sill"] = way("city_rampsill_01", 0.82, { 0, 0.115 }, 0.4878),
```

## `Data/KitColors.luau` v3
Jak v1 i v2, do tego zej_mech_d #2E4627 (Grass); zmienione: zej_zywoplot #3C5D40, zej_zywoplot_l #5E8554 (Grass).
