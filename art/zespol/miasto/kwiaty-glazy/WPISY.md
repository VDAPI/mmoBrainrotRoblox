# Kwiaty i głazy (miasto.kwiaty-glazy, R23 nr 2, prefiks `kwi`): wpisy dla integracji

`python3 build.py v1 v2` (GLB, `budzet_v*.txt`), `python3 scene.py v1 1,2,3 24`, `python3 karta.py v1 v2`.
Sprawdzenie tylnych ścian: `BF=1 python3 scene.py v1 maki,glaz_a 10 45` (tył na różowo, pliki w /tmp/kwi).
`vN_<model>.glb` osobno (do importu), `vN.glb` = wszystko obok siebie (podgląd).

- **v1**: niskie, pełne kępy (5 główek nad wiązką liści, szałwia w 3 krótkich kłosach); obłe, pęknięte głazy; pałka wodna; białe lilie.
- **v2**: wysokie, rzadkie łodygi nad rozetą zgiętych liści (duże margerytki, łubin, maki z pąkiem, owies); pochylone płyty
  skalne; trzcina z liśćmi i wiechami; żółte grążele na szypułkach i strzałka wodna.
- Limit 2 siatek nie mieści bieli i żółci w jednej kępie, więc „białe i żółte” to dwa modele: `biale` i `zolte` (razem 5 kęp).
- Wersje można mieszać (np. kwiaty z v1, głazy z v2): pivoty i sloty są te same.

## Wymiary (study), trójkąty / siatki
| model | v1 szer. × gł. × wys. | v1 tris / siatki | v2 szer. × gł. × wys. | v2 tris / siatki | limit |
|---|---|---|---|---|---|
| biale | 1,8 × 1,5 × 1,40 | 58 / 2 | 1,7 × 1,7 × 2,11 | 60 / 2 | 60 / 2 |
| zolte | 1,5 × 1,7 × 1,36 | 58 / 2 | 1,9 × 1,4 × 2,16 | 56 / 2 | 60 / 2 |
| fiolet | 1,7 × 1,9 × 1,55 | 60 / 2 | 1,4 × 1,5 × 2,16 | 57 / 2 | 60 / 2 |
| maki | 1,5 × 1,7 × 1,47 | 59 / 2 | 1,7 × 1,8 × 2,11 | 58 / 2 | 60 / 2 |
| klosy | 2,0 × 1,7 × 1,54 | 60 / 2 | 1,9 × 2,1 × 1,94 | 59 / 2 | 60 / 2 |
| glaz_a | 6,7 × 6,3 × 3,19 | 189 / 4 | 8,2 × 6,4 × 3,60 | 140 / 4 | 250 / 4 |
| glaz_b | 7,5 × 6,4 × 3,08 | 191 / 4 | 7,5 × 6,0 × 2,97 | 149 / 4 | 250 / 4 |
| glaz_c | 7,8 × 5,9 × 3,19 | 187 / 4 | 7,5 × 5,9 × 2,86 | 156 / 4 | 250 / 4 |
| trzciny | 3,3 × 3,3 × 4,10 | 120 / 3 | 4,1 × 3,8 × 5,50 | 119 / 3 | 120 / 3 |
| lilie | 5,7 × 4,3 × 0,50 | 99 / 3 | 5,2 × 4,7 × 1,56 | 102 / 3 | 120 / 3 |

Wysokość = nad pivotem. **Pivot**: kępy = środek kępy na ziemi (łodygi schodzą 0,15 pod ziemię, więc trzymają się na stoku);
głazy, trzciny i lilie = **lustro wody** (mokry pas głazu kończy się 0,3–0,45 nad wodą). Głazy schodzą do −6,1…−6,8, trzciny do −2,2.
Front nie ma znaczenia, wszystkie mogą się kręcić (`yaw = true`). `sink` i `anchor` niżej liczone dla importu z pivotem w środku pudła.

## Sloty `Data/Kit.luau`
`["under:wildflowers"]` (`fit = "height"`, `size = 1.4` bez zmian, bo wspólny z łąkami), biom `city`:
```lua
-- v1 (nad ziemią 1.1..1.5 studa)
city = {
	{ model = "city_flowers_white_01", weight = 3, scale = { 0.95, 1.2 }, yaw = true, sink = 0.097, anchor = { 0.08, -0.01 } },
	{ model = "city_flowers_yellow_01", weight = 3, scale = { 0.9, 1.15 }, yaw = true, sink = 0.1, anchor = { 0.12, 0.09 } },
	{ model = "city_flowers_violet_01", weight = 2, scale = { 1, 1.25 }, yaw = true, sink = 0.088, anchor = { 0.08, 0.11 } },
	{ model = "city_flowers_poppy_01", weight = 2, scale = { 0.95, 1.2 }, yaw = true, sink = 0.093, anchor = { -0.03, -0.05 } },
	{ model = "city_grass_ears_01", weight = 4, scale = { 1, 1.25 }, yaw = true, sink = 0.089, anchor = { 0.08, 0.04 } },
}
-- v2 (nad ziemią 1.8..2.3): te same nazwy, scale = { 1.4, 1.75 } (klosy { 1.3, 1.6 }),
-- sink / anchor: biale 0.066 { 0.01, 0.06 }, zolte 0.065 { 0.01, -0.01 }, fiolet 0.065 { 0.03, -0.01 },
-- maki 0.066 { 0.01, -0.04 }, klosy 0.072 { 0, 0.04 }
```
- `grass_flowers_01/02` zostają dla biomu `grass` (Łąki); miasto przestaje ich używać. Osobnego slotu samej trawy w mieście nie ma: kłosy idą
  jako wariant kwiatów. 1100 miejsc × 60 = najwyżej 66 tys. trójkątów, dalej ogranicza je poziom szczegółu `under`.
- `under:poppies` jest tylko na Łąkach; `maki` mogą tam wejść później tym samym wpisem (`size = 1.6`: skala × 0,875).

**Głazy** (dziś kule z `Props.luau` `boulder`, bez slotu). Rozmiar 1 modelu = `s` 3, więc skala `s / 3` (0,73–1,33); mokry pas zostaje na wodzie przy
każdej skali, bo pivot to lustro wody. Dno pod 9 głazami jest na −2,1…−4,3, model sięga głębiej (najmniejszy, `s` 2,2: ok. −4,5 i niżej):
```lua
-- Data/Kit: filler(model, box height, anchor, sink)
["prop:boulderA"] = filler("city_boulder_a_01", 9.966, { -0.04, -0.35 }, 0.68), -- v2: 9.959, { -0.27, -0.04 }, 0.638
["prop:boulderB"] = filler("city_boulder_b_01", 9.694, { -0.2, -0.01 }, 0.682), -- v2: 9.112, { 0.51, -0.15 }, 0.674
["prop:boulderC"] = filler("city_boulder_c_01", 9.737, { 0.17, -0.27 }, 0.672), -- v2: 9.602, { 0.42, -0.02 }, 0.702
-- Props.boulder: bp:beginProp(slot, 0, TownTerrain.WATER_LEVEL - bed, 0, s / 3, "shell") ... obie kule ... bp:endKit()
```
Kolejność dla `city.boulders` 1–9: `C A C B A B A C A` (największy, nr 6, to B; żaden sąsiad się nie powtarza). Obrót z `yaw` jak dziś.

## Trzciny i lilie: gdzie stawiać (nowe sloty)
```lua
["prop:reeds"] = filler("city_reeds_01", 6.3, { 0.22, -0.01 }, 0.349), -- v2: 7.7, { -0.23, -0.01 }, 0.286
["prop:lilies"] = filler("city_lilies_01", 0.475, { -0.04, 0.13 }, -0.063), -- v2: 1.963, { -0.34, 0.02 }, 0.204
```
- Tylko tam, gdzie brzeg jest niski (2,2–3 study nad wodą); nie pod ścianami 14 studów (zachód i południe stawu, zachodnia odnoga).
  Pasujące odcinki brzegu (x, z z `TownTerrain`): staw od (−127, −360) przez (−82, −377), (−54, −380), (−16, −377), (29, −359), (51, −343), (69, −319) do
  (77, −297); dopływ, wschodni brzeg (−110, −435) do (−93, −385); rzeka południowa, wschodni brzeg (58, 247), (72, 305), (81, 323), (100, 359), (124, 402).
- **Trzciny**: 1,5–2 study od brzegu w wodę (dno tam −1,2…−1,7, model sięga −2,2), po 2–3 kępy co 2,5–3 study, skala 0,85–1,1, przerwa 15–25
  studów. Razem ok. 25–30 kęp. Poza pomostami, schodami i mostami (min. 6 studów od `city.quays` i przyczółków).
- **Lilie**: 4–8 studów od brzegu, zawsze przed trzcinami albo przy głazie, 8–10 sztuk na stawie, 2–3 na spokojnej wodzie rzeki; pivot 0,05–0,1 nad
  lustrem, żeby fale (0,06) ich nie przykryły. Nie na środku nurtu i nie pod mostami.
- `under:reedbed` (Łąki, Mroczny Las) zostaje bez zmian.

## Kolizja
- Kępy, trzciny, lilie: brak (`CanCollide`, `CanQuery`, `CastShadow` = false dla kęp i lilii; trzciny mogą rzucać cień).
- Głazy: zostają kule generatora (`Kit.KEEP_PIECES` += `"prop:boulder"`), duża zmniejszona do `s*1.6, h*1.9, s*1.4`; siatki `CanCollide = false`.

## Materiały i kolory (`Data/KitColors.luau`)
Siatki `kwi_<model>_<część>__<Materiał>`, bez tekstur, przezroczystości, Neonu i świateł.
| część | materiał | kolor |
|---|---|---|
| lisc / trawa / klos | SmoothPlastic | #5E7A40 / #74854A / #B39C60 |
| bialy / zolty / fiolet / mak | SmoothPlastic | #CBC5B4 / #C29E3E / #75639B / #8E4238 |
| kamien / jasny (jak `skz_srednia`, `skz_jasna`) | Slate | #757068 / #8C867D |
| mokry (mokry pas; też pałki przy głazach) | Slate | #3F3D39 |
| porost | Grass | #7E8258 |
| trzcina / trzcina_ciemna / palka / pioropusz | SmoothPlastic | #74803F / #4F6236 / #4E3526 / #8E7A5C |
| lilia_lisc / lilia_ciemna | SmoothPlastic | #4C6B3B / #365030 |

Roblox rysuje tylko przednie ściany: liście v1 to zamknięte trójścienne ostrza, zgięte liście v2 i płatki lilii mają obie strony w siatce
(nie scalać podwójnych trójkątów przy imporcie), główki kwiatów są widoczne z góry (kamera zawsze jest nad nimi).
Skała Maga na `vN_2.png` to makieta sceny (jest z terenu); na niej prawdziwa Iglica v2.
