# miasto.chaty-warianty (R29, część A): wpisy dla integracji

Trzy nowe domy obok `city_cottage_lt_01` i `city_workshop_lt_01`. Źródło: `build.py v3`, pliki `v3_<nazwa>.glb` (v2 zostaje do porównania).
Front (drzwi) = Blender −Y = GLB +Z. Pudło wycentrowane: środek w (0, 0) (03 od v3: y 0.34), z = 0 to ziemia, kamień do z −1.5. Siatki bez
rodzica i bez tekstur, zero świateł. Ściany, których kamera nie widzi, są wycięte (jak w `lzejsze/domy.py`).

| | city_cottage_03 | city_cottage_04 | city_workshop_03 |
|---|---|---|---|
| podmurówka (szer. × gł.) | 7.5 × 11.1; z przybudówką 10.2 × 11.1 | 13.35 × 11.1 (L, z kominem) | 13.5 × 12.4 (z podcieniem) |
| podmurówka x, y | −4.77..5.43, −4.57..6.53 (dom do x 2.73) | −6.41..6.94, −5.34..5.76 | −6.75..6.75, −6.41..5.99 |
| pudło (szer. × gł.) | 11.46 × 13.86 | 14.22 × 13.58 | 15.6 × 13.88 |
| wysokość nad ziemią | 16.12 | 13.12 (kalenica ok. 12) | 15.12 (kalenica ok. 14) |
| środek drzwi x | −2.87 | 1.74 (pod gankiem) | −2.9 (brama) |
| pół szerokości drzwi (z ramą) | 1.08 (1.34) | 1.08 (1.34) | 2.4 (2.85) |
| lico ściany drzwi y / próg z | −4.42 / 0.6, stopnie do y −5.92 | −0.84 / 0.45, stopień do y −4.84 | −2.56 / 0.2, posadzka podcienia od y −6.41 |
| środek pudła x, y, z | 0, 0.34, 7.31 | 0, 0, 5.81 | 0, 0, 6.81 |
| trójkąty / siatki | 1468 / 11 | 1693 / 11 | 1700 / 10 |

Słupy (kolizja): ganek 04 przy x 3.14 i 5.29, y −3.69; podcień warsztatu x −6.4, −0.1, 6.4, y −6.0; przybudówka 03 x 5.13.
Skrzydła bramy warsztatu są od v3 oba szeroko otwarte: końce przy (−6.7, −4.6) i (0.5, −4.8), przejście x −5.3..−0.5 wolne.
Najniższy okap warsztatu: spód z ok. 5.05. We wnęce bramy (x −5.3..−0.5, y −2.56..0.04) nie ma światła w pliku: świecą dwa
panele Neon (tylna ściana za regałem i lewy bok); jeden PointLight #FFB35C przy (−2.9, −1.5, 3.6) mocno pomoże.
Latarnie (środek, miejsce na PointLight): 04 (0.74, −2.84, 3.7) na ścianie skrzydła przy drzwiach; warsztat (−1.13, −6.01, 3.45)
na środkowym słupie od strony bramy.

## Kolory (KitColors)
- `cot3_`: tynk #C9A873, belki #3B2A1F, strzecha #8A7350, strzecha_kalenica #574A37, kamien #8E8C88, drewno_jasne #7A5E43,
  gont #4A4138, okiennice #2F4652, okna #FFB35C, szyba #1E2129 (ciemne szkło i okucia), rosliny #4B663F (mech).
- `cot4_`: kamien #8E8C88, kamien_ciemny #6A6763, kamien_jasny #A7A49D, deski #5E4A38, belki #3B2A1F, drewno_jasne #7A5E43,
  gont #4A4138, gont_listwy #352E28, okna #FFB35C, szyba #1E2129, rosliny #4B663F (zioła).
- `ws3_`: tynk #CFC7B6, belki #3B2A1F, dachowka #7E4635, dachowka_ciemna #6A3729, kamien #8E8C88, deski #5E4A38 (brama),
  drewno_jasne #7A5E43 (beczki), okiennice #2F4652, okna #FFB35C, szyba #1E2129 (też obręcze i tło szyldu). Bez `rosliny` od v3.

Okna: świeci 4 z 6 (03), 5 z 8 (04), 5 z 8 (warsztat); tylko pionowe szczebliny. Szyld warsztatu: jasna beczka na ciemnej
okrągłej tarczy na prawym słupie (x 6.4, z 3.8..5.2).
v1 → v2: rygiel 04 nie przecina okna facjaty, słupy pięter przesunięte (bez krzyży), mech ciemniejszy i mniej płatów, wciągnik
03 wystaje przed strzechę, we wnęce bramy deski z panelem zamiast całej ściany Neon, trójkąty z 2154 i 2124 do 1695.

v2 → v3 (krytyk): 03 belka 2.2 → 1.4, zamiast wiszącego krążka bęben z liną (kolor strzechy) na końcu belki, zwis 0.4; 04 bez rygli
przy oknie facjaty, latarnia z wejścia na ścianę obok drzwi, bez mchu, jasne ciosy na prawym boku, kominie i ścianie ganku;
warsztat: brama otwarta, większy panel i drugi na boku, latarnia na słupie, nowy szyld, bez górnej beczki i mchu. Podmurówki i
drzwi w tych samych miejscach co w v2. `build.py v3 check`: promienie z zewnątrz, tył ściany trafiony pierwszy < 0.02%.

Rendery: `v3_<nazwa>_1.jpg` (oczy gracza), `_2` (strona ze zmianami), `v3_row.jpg` (z 66 studów, z brzegów dzisiejsze domy).

Po drugim krytyku (04 i warsztat 4,2): zawiasy krótkie, półka kończy się na stojakach, szyld niżej, dachówka #7E4635.
