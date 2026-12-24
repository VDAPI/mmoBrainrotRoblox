# miasto.chaty-warianty (R29, część A): wpisy dla integracji

Trzy nowe domy obok `city_cottage_lt_01` i `city_workshop_lt_01`. Źródło: `build.py v2`, pliki `v2_<nazwa>.glb`.
Front (drzwi) = Blender −Y = GLB +Z. Pudło wycentrowane: środek w (0, 0), z = 0 to ziemia, kamień do z −1.5. Siatki bez
rodzica i bez tekstur, zero świateł. Ściany, których kamera nie widzi, są wycięte (jak w `lzejsze/domy.py`).

| | city_cottage_03 | city_cottage_04 | city_workshop_03 |
|---|---|---|---|
| podmurówka (szer. × gł.) | 7.5 × 11.1; z przybudówką 10.2 × 11.1 | 13.35 × 11.1 (L, z kominem) | 13.5 × 12.4 (z podcieniem) |
| podmurówka x, y | −4.77..5.43, −4.57..6.53 (dom do x 2.73) | −6.41..6.94, −5.34..5.76 | −6.75..6.75, −6.41..5.99 |
| pudło (szer. × gł.) | 11.46 × 14.54 | 14.22 × 13.58 | 15.6 × 13.88 |
| wysokość nad ziemią | 16.12 | 13.12 (kalenica ok. 12) | 15.12 (kalenica ok. 14) |
| środek drzwi x | −2.87 | 1.74 (pod gankiem) | −2.9 (brama) |
| pół szerokości drzwi (z ramą) | 1.08 (1.34) | 1.08 (1.34) | 2.4 (2.85) |
| lico ściany drzwi y / próg z | −4.42 / 0.6, stopnie do y −5.92 | −0.84 / 0.45, stopień do y −4.84 | −2.56 / 0.2, posadzka podcienia od y −6.41 |
| środek pudła x, y, z | 0, 0, 7.31 | 0, 0, 5.81 | 0, 0, 6.81 |
| trójkąty / siatki | 1476 / 11 | 1695 / 11 | 1695 / 11 |

Słupy (kolizja): ganek 04 przy x 3.14 i 5.29, y −3.69; podcień warsztatu x −6.4, −0.1, 6.4, y −6.0; przybudówka 03 x 5.13.
Najniższy okap warsztatu: spód z ok. 5.05. We wnęce bramy (x −5.3..−0.5, y −2.56..0.04) nie ma światła w pliku:
świeci tylko panel Neon za regałem; jeden PointLight #FFB35C przy (−2.9, −1.5, 3.6) mocno pomoże.

## Kolory (KitColors)
- `cot3_`: tynk #C9A873, belki #3B2A1F, strzecha #8A7350, strzecha_kalenica #574A37, kamien #8E8C88, drewno_jasne #7A5E43,
  gont #4A4138, okiennice #2F4652, okna #FFB35C, szyba #1E2129 (ciemne szkło i okucia), rosliny #4B663F (mech).
- `cot4_`: kamien #8E8C88, kamien_ciemny #6A6763, kamien_jasny #A7A49D, deski #5E4A38, belki #3B2A1F, drewno_jasne #7A5E43,
  gont #4A4138, gont_listwy #352E28, okna #FFB35C, szyba #1E2129, rosliny #4B663F (zioła, mech).
- `ws3_`: tynk #CFC7B6, belki #3B2A1F, dachowka #8E4A35, dachowka_ciemna #6A3729, kamien #8E8C88, deski #5E4A38 (brama),
  drewno_jasne #7A5E43 (beczki), okiennice #2F4652, okna #FFB35C, szyba #1E2129 (też obręcze), rosliny #4B663F (mech).

Okna: świeci 4 z 6 (03), 5 z 8 (04), 5 z 8 (warsztat); tylko pionowe szczebliny. Szyld warsztatu: dno beczki pod belką.
v1 → v2: rygiel 04 nie przecina okna facjaty, słupy pięter przesunięte (bez krzyży), mech ciemniejszy i mniej płatów, wciągnik
03 wystaje przed strzechę, we wnęce bramy deski z panelem zamiast całej ściany Neon, trójkąty z 2154 i 2124 do 1695.

Rendery: `v2_<nazwa>_1.jpg` (oczy gracza), `_2` (z góry), `_3` (tył), `v2_row.jpg` (z 66 studów, z brzegów dzisiejsze domy).
