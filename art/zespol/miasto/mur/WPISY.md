# miasto.mur v1: wpisy

## Pliki
| Plik | Co to | Trójkąty (limit 1051) | Siatki | Pudło X / Y / Z |
|---|---|---|---|---|
| `v01_a_odcinek.glb` (stary) | `city_wall_02`, strzelnice blanków z poprzeczką (krzyż) | 841 | 14 | −8,353..8,407 / −4,539..4,560 / −2,371..20,850 |
| `v1_a.glb` | podstawowy: 2 strzelnice, zacieki; od miasta zamurowany łuk odciążający | 878 | 20 | identyczne |
| `v1_b.glb` | przypora, łatany kamień, bluszcz; od miasta łata i pochodnia (Neon) w żelaznym uchwycie | 1016 | 22 | identyczne |

`python3 build.py export` (sprawdza pudło z dokładnością 0,002), `python3 build.py render 1,2,3 32`, `python3 karta.py`.

Bez zmian wobec starego: oś (zewnątrz = Blender +Y = −Z w grze), pivot, korpus x −8..8, chodnik z 16, przedpiersie do
17,7, blanki do 20,1 z daszkami do 20,85 na x ±2 i ±6, wsporniki, słupy ganku na x −6 / 0 / 6, daszek ganku.
Końce (1,75 studa z każdej strony) obu wariantów są takie same: te same warstwy, ten sam odcień i głębokość ciosów, bez
spoiny, zacieku i mchu. Dlatego zakładka generatora (`OVERLAP` 0,6) nie migocze i układ a a, a b, b a, b b się schodzi.

## `Data/Kit.luau`, slot `wall:segment` (`fit`, `size` 1.22 zostają)
```lua
city = {
	{ model = "city_wall_03", weight = 1, scale = { 1, 1 }, yaw = false, sink = 0.103, span = 16 / 16.8 },
	{ model = "city_wall_04", weight = 1, scale = { 1, 1 }, yaw = false, sink = 0.103, span = 16 / 16.8 },
},
```
Każdy z `fallback` = dzisiejszy wpis `city_wall_02`, dopóki modele nie są zaimportowane. `KitPick` losuje po wagach, więc
nie zawsze wyjdzie a/b na przemian; styki są zgodne w każdej kolejności. Ścisłe a/b wymaga dwóch slotów jak
`wall:tower` / `wall:towerSquare`.

`tools/kit/town_models.py`: `'city_wall_03': 'mur v1_a.glb'`, `'city_wall_04': 'mur v1_b.glb'`.

## `Data/KitColors.luau` (siatki `mur_<materiał>__<Roblox>`, kamień jak baszty v3)
mur_dach #343B47, mur_deski #2E2017, mur_deski2 #46352A, mur_drewno #3B2A1F, mur_drewno2 #4D3A2B, mur_fuga #3F3D3A,
mur_k_cokol #403E3B, mur_k_dark #5E5C59, mur_k_flag #7E7B76, mur_k_lata #75695A, mur_k_light #8E8B85, mur_k_mid #817E79,
mur_listwy #252A33, mur_mech #3F6136, mur_mech2 #4F6E3C, mur_otwor #0B0B0B, mur_rock #5C6168, mur_rock2 #4E545B,
mur_zacieki #46443F, mur_zacieki2 #5B5853; tylko b: mur_metal #1E1E22, mur_ogien #FFB35C (Neon). 0 PointLight.

## Uwagi
- Pochodnia b (Blender x 3,1, z 6,5–9,5, wystaje do y −4,2) może wejść w schody `wall:stairs` / wartownię `wall:guard`,
  jeśli staną na tym samym miejscu. Dla takich odcinków (`bare`) lepiej brać a.
- Przypora b wystaje 1,45 na zewnątrz i nie ma kolizji (kolizja generatora bez zmian).
- Te same krzyże mają `v01_b_schodkowy.glb` i `v01_b_schodkowy_lustro.glb` (wspólny kod `wall_body`): nie używać.
- Rendery kładą odcinki jak generator: co 18 studów, rozciągnięte w X do 19,2, zakładka 1,2.
