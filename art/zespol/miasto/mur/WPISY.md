# miasto.mur v2: wpisy

## Pliki
| Plik | Co to | Trójkąty (limit 1051) | Siatki | Pudło X / Y / Z |
|---|---|---|---|---|
| `v01_a_odcinek.glb` (stary) | `city_wall_02`, strzelnice blanków z poprzeczką (krzyż) | 841 | 14 | −8,353..8,407 / −4,539..4,560 / −2,371..20,850 |
| `v2_a.glb` | podstawowy: 2 strzelnice, zawilgocone kamienie; od miasta zamurowany łuk odciążający | 881 | 13 | identyczne |
| `v2_b.glb` | przypora, łatany kamień, niski bluszcz (do z ok. 6,5); od miasta łata i pochodnia (Neon) w żelaznym uchwycie | 1023 | 14 | identyczne |

`python3 build.py export` (sprawdza pudło z dokładnością 0,002), `python3 build.py render 1,2,3 32`, `python3 karta.py`.

Bez zmian wobec starego: oś (zewnątrz = Blender +Y = −Z w grze), pivot, korpus x −8..8, chodnik z 16, przedpiersie do
17,7, blanki do 20,1 z daszkami do 20,85, daszek ganku.
Końce obu wariantów są takie same (poza kamieniami przy fundamencie): te same warstwy, ten sam odcień i głębokość
ciosów, bez spoiny, zacieku i mchu. Dlatego zakładka generatora (`OVERLAP` 0,6) nie migocze, a układ a a, a b, b a, b b
się schodzi.

## Rytm na stykach
Odcinek długości L jest rozciągany do L + 1,2, więc sąsiad stoi co 16·L/(L + 1,2) w modelu. Na prawdziwym terenie (139
suchych odcinków z `Structures.walls`): 101 odcinków po 16,4–24 studów (typowo 21) ma okres 14,91–15,24, 38 połówek na
stokach (10,4–12) 14,35–14,54. Model ma `PERIOD` 15,14: wsporniki ±0,95 / ±2,84 / ±4,73 / ±6,62, blanki ±1,89 / ±5,68,
słupy ganku −5,05 / 0 / 5,05, belki ±1,68 / ±3,36 / ±6,73. Błąd odstępu na styku: do ok. 0,2 studa przy długich
odcinkach; na połówkach o 0,6–0,8 studa modelu za ciasno (0,4–0,6 w grze), nigdzie nie nachodzą na siebie.
Osobno: na 38 połówkach rozciąganie w X wychodzi 0,40–0,79, a `KitSeat.STRETCH_MIN` je przycina do 0,6 (5 odcinków), więc
model wystaje tam za odcinek (jak dzisiejszy `city_wall_02`).

## `Data/Kit.luau`, slot `wall:segment` (`fit`, `size` 1.22 zostają)
```lua
city = {
	{ model = "city_wall_03", weight = 2, scale = { 1, 1 }, yaw = false, sink = 0.103, span = 16 / 16.8 },
	{ model = "city_wall_04", weight = 1, scale = { 1, 1 }, yaw = false, sink = 0.103, span = 16 / 16.8 },
},
```
Każdy z `fallback` = dzisiejszy wpis `city_wall_02`, dopóki modele nie są zaimportowane. `KitPick` losuje po wagach, więc
nie zawsze wyjdzie a/b na przemian; styki są zgodne w każdej kolejności. Ścisłe a/b wymaga dwóch slotów jak
`wall:tower` / `wall:towerSquare`.

`tools/kit/town_models.py`: `'city_wall_03': 'mur v2_a.glb'`, `'city_wall_04': 'mur v2_b.glb'`.

## `Data/KitColors.luau` (siatki `mur_<materiał>__<Roblox>`, kamień jak baszty v3)
mur_dach #343B47, mur_drewno #3B2A1F, mur_drewno2 #4D3A2B, mur_fuga #3F3D3A, mur_k_cokol #403E3B, mur_k_dark #5E5C59,
mur_k_lata #75695A, mur_k_light #8E8B85, mur_k_mid #817E79, mur_mech #3F6136, mur_otwor #0B0B0B (w b też żelazo
uchwytu), mur_rock #5C6168, mur_zacieki #686560; tylko b: mur_ogien #FFB35C (Neon). 0 PointLight.

## Uwagi
- Pochodnia b (Blender x 3,1, z 6,5–9,5, wystaje do y −4,2) może wejść w schody `wall:stairs` / wartownię `wall:guard`,
  jeśli staną na tym samym miejscu. Dla takich odcinków (`bare`) lepiej brać a.
- Przypora b wystaje 1,45 na zewnątrz i nie ma kolizji (kolizja generatora bez zmian).
- Te same krzyże mają `v01_b_schodkowy.glb` i `v01_b_schodkowy_lustro.glb` (wspólny kod `wall_body`): nie używać.
- Rendery kładą odcinki jak generator: co 21,6 studa (typowa długość), rozciągnięte do 22,8, układ a b a a b (2:1).
