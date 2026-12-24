# miasto.gory-horyzont v2 (R25, poprawki 5b)

Cztery masywy na horyzont miasta zamiast piramid z klinów. Skrypt: `build.py` (modele), `render.py` (rendery).
Do gry idą pliki `v2_*`; `v1_*` zostają tylko do porównania.

| Plik | Trójkąty v1 / v2 (limit 900) | Pudło min..max (x, y, z; Blender, Z w górę) | Kształt |
|---|---|---|---|
| `v2_a.glb` | 883 / 700 | -450..450, -340..340, 0..560 | ostry szczyt z dwoma ramionami, żebro środkowe wysunięte |
| `v2_b.glb` | 882 / 781 | -550..550, -270..270, 0..420 | wspólna grań, 4 zęby, przełęcze ok. 300–310, przy najniższym zębie ok. 243 |
| `v2_c.glb` | 746 / 893 | -400..400, -325..325, 0..480 | lewy szczyt ok. 360 ze ściętą granią, przełęcz ok. 305, prawy 480; prawy bok ok. 68°, lewy ok. 38° |
| `v2_d.glb` | 883 / 894 | -500..500, -300..300, 0..300 | niski, rozłożysty |

Zmiany wobec v1: duże żebra z przodu (3 w `a`, `c`; 4 w `d`; 5 w `b`, z tego jedno z przełęczy głównej i jedno z
przełęczy środkowej) i żleby między nimi, tył uproszczony; ciemna skała u podnóża nieregularnie do ok. 1/4 wysokości,
w żlebach i na części ścian bocznych; po 3 wąskie języki śniegu w żlebach (cięte w siatce) i po 2 nagie ściany nad linią śniegu.
Nazwy siatek, kolory i pudła bez zmian.

Siatki w każdym pliku (x = a, b, c, d), nazwa siatki = nazwa obiektu:

| Siatka | Kolor | Materiał |
|---|---|---|
| `gora_<x>_skala__Rock` | #6C737C | Rock |
| `gora_<x>_skala_ciemna__Rock` | #4B525C | Rock |
| `gora_<x>_snieg__Snow` | #F2F5F8 | Snow |

- Pivot całego masywu = środek podstawy, podstawa z = 0, bez spodu. Trzy siatki mają wspólny początek układu; Roblox
  po imporcie liczy środek każdej siatki osobno, więc masyw ustawiać jako jeden model, nie siatki pojedynczo.
- Front (do miasta) = Blender -Y. Tył ma jedno żebro i większe fasety.
- Ustawienie na renderach (kąt od osi widoku, odległość): d -38/1500, a -14/1300, b 11/1650, c 31/1300; masywy
  zachodzą na siebie, dzięki temu nie widać przerw przy ziemi. Warto zakryć podnóże lasem albo wzgórzem.
- Bez kolizji, zapytań i cieni, jak dzisiejszy pierścień (`HorizonController`).
- Sprawdzone na GLB: 0 trafień w tył ściany (ok. 22 tys. promieni z przodu, tyłu, boków i góry na masyw), brak dziur nad podstawą.
