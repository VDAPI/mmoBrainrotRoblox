# miasto.most-maga v5 (R26, 2026-12-24): kryształy; reszta mostu jak w v4

Źródło `build.py`, wynik `v5.glb` (pod nazwą z gry: `../okna/city_bridge_mage_02.glb`), kolizje `v5_kolizje.txt`.
- Osiem słupów: pęk 4 ciętych kryształów (różna wysokość i kąt, skośnie ścięte końce) w ciemnej kamiennej oprawie z 4 pazurami
  (`stone_dark` zamiast żelaza). Kryształy we wnękach filaru i przy rogach w tym samym kroju.
- Kryształ nad drogą: 5,4 → 3,24 wysokości (-40%), dół z 33,5 na ok. 35,6, między końcami rogów i nad nimi, przekrzywiony, obok dwa
  odłamki.
- Neon w Roblox nie ma cieniowania, więc co druga ścianka kryształu jest w istniejącej siatce `rune`, a jej kolor ciemnieje.
- Trójkąty 8570 → 9152 (+6,8%). Pudełko bez zmian: -33 / -11,47 / -3 .. 33 / 11,47 / 38,93. Siatki, materiały i pivot bez zmian.

Do kodu:
1. `Data/KitColors` `city_bridge_mage_02`: `city_bridge_mage_01_rune` `#7FB8FF` → `#4A7FC4`. Bez tego ścianki zleją się w jedną plamę.
2. `Data/Town/BridgeModels` `mostMaga`: płyty i 47 pudełek kolizji bez zmian, zmieniają się tylko światła:
   (29,4, 0, 34,6 → 36,9); (-2,5, -7,75, 28,32 → 28,35); (-2,5, 7,75, 28,46 → 28,42); (-30, -8,2, 26,95 → 26,71);
   (-30, 8,2, 26,63 → 26,74).
3. `tools/kit/bridge_models.py` `READY`: `v4_kolizje.txt` → `v5_kolizje.txt`, inaczej następne uruchomienie cofnie światła.

# Historia: v4

# miasto.most-maga v4 (R25, 2026-12-24): wpisy do plików wspólnych

Źródło `build.py`, wynik `v4.glb`, kolizje `v4_kolizje.txt` (`build.py --collide`), rendery `v4_1..4.png` (4 = z jezdni przy
rogach). Do gry idzie v4 zamiast v3; v3 niżej tylko jako historia.

## Co zmienione wobec v3 (brief 6b)
- Cokół poręczy wysunięty o 0,09 i opuszczony do -0,45: bez wspólnej płaszczyzny ze ścianą i czarnej szczeliny.
- Mniej neonu: po 3 kreski run na stronę (x 14,4 / 20,4 / 26,9, długość 0,8; w pasie schodów 22-26 brak), krąg nad filarem z 6
  krótkich łuków, najwyżej 2 runy na ścianę słupa i rogu, małe słupy bez run.
- Dwie ciepłe latarnie na wewnętrznych ścianach obelisków, 6 nad jezdnią. Świateł nadal 6.
- Pachwiny: do 10 ciosów w 3 odcieniach, po 8 ciosów w podniebieniu każdego łuku, nieregularne zacieki do 2 nad wodą.
- Szpony na ścianach słupa (obrót o 45 st.), 0,4 wysokości kryształu; kryształy z różnym obrotem, pochyleniem i wysokością
  (±15%), rozszerzają się ku górze.

## Liczby
| | v3 | v4 |
|---|---|---|
| Trójkąty | 8 526 | 8 570 (+12,3% wobec mostów v03, limit 8 776) |
| Siatki | 10 | 11 |
| Pudło min (x, y, z Blendera) | -33 / -11,46 / -3 | -33 / -11,47 / -3 |
| Pudło max | 33 / 11,46 / 38,93 | 33 / 11,47 / 38,93 |
| `half` (kolizja jezdni) | 5,5 | 5,5 |
| Elementy kolizji | 197 | 58 (11 płyt + 47 pudełek) |

Części i kolory: `stone_a` #8E8C88, `stone_b` #A7A49D, `stone_c` #7B7975, `stone_dark` #5E5C59, `joint` #4A4846, `stone_wet`
#45474A (Slate); `metal` #1E1E22 (SmoothPlastic); `rune`, `crystal` #7FB8FF (Neon). Nowe wobec gry:
`city_bridge_mage_01_moss__Grass` #3F6136 i `city_bridge_mage_01_lantern__Neon` #FFB35C (obie bez kolizji).

## Światła (6), współrzędne Blendera, zasięg 20
Zimne #7FB8FF, jasność 1,3: obeliski (-30, -8,2, 26,95) i (-30, 8,2, 26,63), filar (-2,5, -7,75, 28,32) i (-2,5, 7,75, 28,46),
lewitujący kryształ (29,4, 0, 34,6). Ciepłe #FFB35C, jasność 1,6: między obeliskami (-30, 0, 20).

## Kolizje
Pudło, profil, `half` i światła liczy `bridge()` z `tools/kit/bridge_models.py`; pudełka są ułożone w `build.py` `collide()`,
bo samo `bridge()` daje ich ponad 200 i zamyka oba łuki (płyty jezdni nie mają spodu, więc kolumna czyta się jako pełna do dna).
Sprawdzone co 0,5 x 0,25 studa: jezdnia bez dziur i bez pudełek na drodze, poręcz ciągła, pod łukami (x -26,4..-5,2 i
0,2..21,4) wolno do 4,5 nad wodą. Jedno pudełko na obelisk (do z 28,5).

## Do zrobienia w kodzie
1. `tools/kit/town_models.py --glb <out> city_bridge_mage_01=art/zespol/miasto/most-maga/v4.glb`, potem Import 3D. KitColors:
   dochodzą `city_bridge_mage_01_moss = "#3F6136"` i `city_bridge_mage_01_lantern = "#FFB35C"`.
2. `src/shared/Data/Town/BridgeModels.luau`: wpis `mostMaga` zastąpić zawartością `v4_kolizje.txt`. `bridge_models.py` musi
   Most Maga pomijać albo brać z tego pliku, inaczej następne uruchomienie przywróci stary wpis.
3. `src/shared/Data/Town/city.luau` i `docs/miasto/tools/plan.py`: `mostMaga` `w = 7` -> `w = 14`.
4. Kolizje i model wchodzą razem.

# Historia: v3 (R25, 2026-12-24), zastąpione przez v4

Źródło `build.py` (sam Most Maga; pomocnicze funkcje skopiowane z `art/zespol/miasto/mosty/build.py`, gałąź
`zespol/miasto/mosty-v3`, gdzie most maga był taki sam jak w v02). Wynik `v3.glb`, rendery `v3_1..3.png`.

## Co zmienione wobec mostów v03
- Jezdnia między poręczami 12 (było ok. 6), korpus 13,8 (było 7). Długość 66, końce 14 / 22, profil i schody bez zmian.
- Dwa wielkie łuki (rozpiętość 21,4 każdy) z klińcami zamiast pięciu wąskich; w środku wody jeden gruby filar z izbicą
  i wnęką z trzema kryształami po obu stronach.
- Od miasta (zachód, x = -30) dwa obeliski do z 30 na przyporach; na filarze (x = -2,5) dwa takie same wyższe słupy;
  nad łukami (x = -15,9 i 10,9) cztery mniejsze słupy na wspornikach. Każdy z kryształem w żelaznych szponach.
- Na skale (x = 29,4) dwa kamienne rogi zamiast pełnego łuku, między nimi lewitujący kryształ (do z 38,9).
- Runy: przerywana linia wzdłuż jezdni, przerwany krąg nad filarem, znaki na słupach (pojedyncze płaszczyzny przy murze).

## Liczby
| | mosty v03 | v3 |
|---|---|---|
| Trójkąty | 7 632 | 8 526 (+11,7%, limit 8 776) |
| Siatki | 9 | 10 |
| Pudło min (x, y, z Blendera) | -33 / -4,85 / -3 | -33 / -11,46 / -3 |
| Pudło max | 33 / 4,85 / 35,9 | 33 / 11,46 / 38,93 |
| `half` (kolizja jezdni) | 2,5 | 5,5 |
| Elementy kolizji | 134 | 197 |

Nazwy siatek jak dziś (`crystal`, `joint`, `metal`, `rune`, `stone_a/b/c/dark/wet`), kolory bez zmian. Nowa jedna:
`city_bridge_mage_01_moss__Grass` #3F6136 (mech na izbicach przy wodzie, bez kolizji).

## Światła (6, #7FB8FF, zasięg 20, jasność 1,3), współrzędne Blendera
Obeliski miasta (-30, ±8,2, 26,7), filar (-2,5, ±7,75, 28,25), rogi (29,4, ±4,6, 34,2); dokładnie w `v3_kolizje.txt`.

## Do zrobienia w kodzie
1. `tools/kit/town_models.py --glb <out> city_bridge_mage_01=art/zespol/miasto/most-maga/v3.glb` (GLB do importu, KitColors:
   dochodzi `city_bridge_mage_01_moss = "#3F6136"`, koszty), potem Import 3D modelu.
2. `src/shared/Data/Town/BridgeModels.luau`: wpis `mostMaga` zastąpić zawartością `v3_kolizje.txt`. `bridge_models.py`
   czyta dziś jeden GLB z pięcioma mostami, więc musi brać Most Maga z osobnego pliku, inaczej następne uruchomienie
   przywróci stary. `mage_top()` bez zmian (sprawdzone na v3: odchyłka 0,21, dziur 0).
3. `src/shared/Data/Town/city.luau` i `docs/miasto/tools/plan.py`: `mostMaga` `w = 7` -> `w = 14` (odstępy lamp i mebli).
4. Kolizje i model wchodzą razem: stary wpis z nowym modelem dałby niewidzialne ściany w jezdni.
