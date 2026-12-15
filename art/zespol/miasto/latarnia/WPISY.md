# miasto.latarnia v01: wpisy do plików wspólnych (do przeniesienia przez Producenta)

## docs/wyglad/BLENDER-MAPA.md (nowe wiersze; skala w studach, Blender Z w górę = Y w grze)
| Nazwa | Gdzie | Fit | Rozmiar | Kierunek, punkt światła (PointLight, względem środka dolnej krawędzi słupa / ściany) |
|---|---|---|---|---|
| `city_lantern_post_01` (v01_a.glb) | ulice i drogi miasta, co ok. 24 studia na zmianę po obu stronach | wysokość | 9,9 (stopa 1,9 × 1,9) | słup w (0,0), ramię do **+X**, latarnia na X 1,73; światło (1,73; 0; 6,94) w Blenderze = (1,73; 6,94; 0) w grze. Bbox X od −0,95 do 2,31, więc pivot gry (środek dołu bbox) jest 0,68 na +X od osi słupa |
| `city_lantern_bollard_01` (v01_b.glb) | ścieżki, schody, place | wysokość | 3,56 (podstawa 1,42 × 1,42) | symetryczny; światło (0; 0; 2,61) |
| `city_lantern_wall_01` (v01_c.glb) | przy drzwiach domów | wysokość | 2,73 (wysięg 1,49) | ściana w płaszczyźnie X = 0, wysięgnik do **+X**, najniższy punkt Z 0; światło (1,02; 0; 0,75). Środek płytki ściennej na Z 1,95 (wstawiać tak, by płytka była ok. 6–6,5 nad ziemią, obok drzwi 6,4) |

- Siatki: `metal__SmoothPlastic` (#1E1E22), `szklo__Neon` (#FFB35C), `kamien__Slate` (#8E8C88), `kamien_ciemny__Slate` (#5E5C59), `kamien_jasny__Slate` (#A7A49D); c ma tylko metal i szkło.
- Światło wg STYL.md: PointLight 255,186,110, Range 20, Brightness 2.2, w punkcie światła (środek szybek). Szkło otwarte od góry i dołu (zakryte płytkami), bez kolizji.
- Jeśli `common_lantern_01` (słup 6) ma przejść na nowy model a: fit po wysokości da skalę 6/9,9; ramię już do +X, więc gniazdo `prop:lantern` nie powinno go obracać o 180° (dotyczy tylko starego modelu z Tripo).

## docs/zespol/miasto/KARTA.md (tabela Rzeczy)
| `miasto.latarnia` | modelarz-blender | `art/zespol/miasto/latarnia/` | v1 | – | do oceny |
