# domy-boki (miasto R36, v3): boki i tyły pięciu domów

`build.py` dokłada trójkąty do siatek z GLB, które są teraz w grze; reszta pliku (węzły, nazwy, materiały, `__ref`) jest
kopiowana. Kopie tych GLB leżą w `zrodla/` (nie ma ich już w drzewie). Trójkąty bez znacznika `__ref`.

| wynik | źródło (git) | trójkąty | siatki | pudełko x / y / z przed | po |
|---|---|---|---|---|---|
| `v3_city_corner_lt_01.glb` | `f6cc1e462` do_importu (= `lzejsze/dom_narozny`) | 2466 → 2804 (+338) | 10 → 10 | -7,91..9,86 / -9,86..8,29 / -1,50..30,40 | bez zmian |
| `v3_city_townhouse_3f_lt_01.glb` | `21bcb0d7c` do_importu (= `okienne-kwiaty/dom_3f`) | 2574 → 2918 (+344) | 11 → 11 | -6,02..6,02 / -10,60..8,65 / -0,80..29,98 | x -6,28..6,28 |
| `v3_city_townhouse_2f_lt_01.glb` | `21bcb0d7c` do_importu (= `okienne-kwiaty/dom_2f`) | 2065 → 2407 (+342) | 11 → 11 | -6,02..6,04 / -11,48..9,10 / -0,80..22,98 | x -6,28..6,30 |
| `v3_city_townhouse_narrow_lt_01.glb` | `21bcb0d7c` do_importu (= `okienne-kwiaty/dom_waska`) | 1657 → 1993 (+336) | 10 → 10 | -4,02..4,02 / -9,97..8,65 / -0,80..25,38 | x -4,28..4,28 |
| `v3_city_patrician_lt_01.glb` | `f6cc1e462` do_importu (= `lzejsze/dom_patrycjusz`) | 3268 → 3602 (+334) | 10 → 10 | -8,92..8,92 / -11,99..10,81 / -1,50..36,95 | bez zmian |

Środek pudełka: przesunięcie najwyżej 0,0003; spód i wysokość bez zmian.

## Dla integracji
- Do importu trzeba plik nazwać bez `v3_` (`city_corner_lt_01.glb` itd.).
- Kolory w `Data/KitColors` bez zmian (te same nazwy części). GLB mają stare kolory dachów, jak źródła; maluje gra.
- `tools/kit/town_model_costs.json` do przeliczenia (nowe liczby trójkątów).
- Tylne okienko kamienic 2p, 3p i wąskiej jest przesunięte o -1,9 / +1,9 / -1,65, żeby zmieściły się drzwi.
- Front: bonie, cokół i gzyms boków wychodzą ze ściany od zera przy krawędzi frontu.

## v3 (po krytykach 3,8 i 4,0)
- Spody bloków narożnych nad 4 studami domknięte, cokół narożnego i patrycjusza z szarego `kamien` zamiast `brud`,
  jeden słupek w oknie, okna prawego boku przesunięte względem lewego, na 3f ławka z tyłu i drugie okno zamiast bluszczu.
- Liczby z tabeli są z v1; aktualne drukuje `build.py` (do +390 na dom).
- Gzyms ma spód, dolne bloki wierzch, jedno z dwóch bocznych okien zostaje nocą ciemne.
- `render.py`: tylne ściany naprawdę przezroczyste; nieba przez narożniki nie widać.
