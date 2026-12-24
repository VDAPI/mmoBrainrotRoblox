# Zieleń miejska (miasto.zielen-miejska, R30 B) v1: wpisy dla integracji

`python3 build.py` (5 × `v1_<model>.glb` + tabela), `python3 scene.py 1,2,3 32` (rendery `v1_1..3.jpg`; `4` = rząd z kamery gry z modułem 12.5;
`BF=1` = tylne ściany na różowo). Każdy GLB: pusty rodzic o nazwie modelu w (0, 0, 0), front = Blender −Y, ziemia z = 0, spód z = −0.3.

| model | trójkąty / siatki (limit) | pudło X × Y × Z | min | max | środek pudła (Blender) |
|---|---|---|---|---|---|
| city_hedge_garden_02 | 170 / 4 (170 / 4) | 8.000 × 1.897 × 3.300 | −4.000, −0.949, −0.300 | 4.000, 0.948, 3.000 | 0.000, −0.001, 1.350 |
| city_hedge_garden_03 | 170 / 4 (170 / 4) | 8.000 × 1.889 × 3.300 | −4.000, −0.946, −0.300 | 4.000, 0.943, 3.000 | 0.000, −0.001, 1.350 |
| city_edge_tuft_01 | 109 / 3 (110 / 3) | 4.197 × 1.368 × 1.380 | −2.073, −0.765, −0.300 | 2.125, 0.603, 1.080 | 0.026, −0.081, 0.390 |
| city_edge_tuft_02 | 108 / 3 (110 / 3) | 3.407 × 1.379 × 1.380 | −1.794, −0.730, −0.300 | 1.613, 0.649, 1.080 | −0.090, −0.040, 0.390 |
| city_edge_tuft_03 | 110 / 3 (110 / 3) | 4.385 × 1.375 × 1.380 | −1.984, −0.763, −0.300 | 2.401, 0.611, 1.080 | 0.208, −0.076, 0.390 |

- **Wysokość pudła żywopłotu to 3.3, nie 3.0**: 3.0 nad ziemią i 0.3 w ziemi. W `Data/Kit` (`fit = "height"`): wysokość 3.3, `sink` 0.3. Kępy: wysokość
  1.38, `sink` 0.3.
- Żywopłot: końce x = ±4 płaskie, zamknięte, ten sam symetryczny profil w obu modułach, więc 02 i 03 stykają się w dowolnej kolejności, także obrócone
  o 180°. Rozciąganie w X do 12.5 (× 1.56) bez szpar. Bez darni pod spodem (dzisiejszy `city_garden_hedge_lt_01` ma darń ±2).
- Kępy: kamienie po stronie −Y (do bruku), trawa po stronie +Y (do trawnika); linia y = 0 na granicy bruku. Bez kolizji.
- Ściany na spodzie (z = −0.3, w ziemi) są pominięte, reszta zamknięta. Kęp nie stawiać na spadku poprzecznym większym niż ok. 0.3 na 0.7.

```lua
-- Data/KitColors (Grass / Wood / Slate / SmoothPlastic per mesh name suffix)
city_hedge_garden_02 = { zie_zyw2_gora = "#5C7748", zie_zyw2_bok = "#4B663F", zie_zyw2_cien = "#3D5535", zie_zyw2_galezie = "#4A392E" },
city_hedge_garden_03 = { zie_zyw3_gora = "#5C7748", zie_zyw3_bok = "#4B663F", zie_zyw3_galezie = "#4A392E", zie_zyw3_kwiaty = "#D8D2C4" },
city_edge_tuft_01 = { zie_kepa1_trawa = "#4B663F", zie_kepa1_zdzbla = "#6F8250", zie_kepa1_kamien = "#77746E" },
city_edge_tuft_02 = { zie_kepa2_trawa = "#4B663F", zie_kepa2_kwiatki = "#B9A9C4", zie_kepa2_kamien = "#77746E" },
city_edge_tuft_03 = { zie_kepa3_trawa = "#4B663F", zie_kepa3_mech = "#5A6B3A", zie_kepa3_kamien = "#77746E" },
```
Pełne nazwy siatek: `gora`, `bok`, `cien`, `trawa`, `zdzbla`, `mech` → `__Grass`; `galezie` → `__Wood`; `kamien` → `__Slate`; `kwiaty`, `kwiatki` →
`__SmoothPlastic` (np. `zie_zyw2_gora__Grass`).
