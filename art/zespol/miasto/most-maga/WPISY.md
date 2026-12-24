# miasto.most-maga v3 (R25, 2026-12-24): wpisy do plików wspólnych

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
