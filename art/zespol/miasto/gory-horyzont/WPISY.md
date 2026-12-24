# miasto.gory-horyzont v1 (R25)

Cztery masywy na horyzont miasta zamiast piramid z klinów. Skrypt: `build.py` (modele), `render.py` (rendery).

| Plik | Trójkąty (limit 900) | Pudło min..max (x, y, z; Blender, Z w górę) | Kształt |
|---|---|---|---|
| `v1_a.glb` | 883 | -450..450, -340..340, 0..560 | ostry szczyt z dwoma ramionami |
| `v1_b.glb` | 882 | -550..550, -270..270, 0..420 | długa grań z 4 zębami |
| `v1_c.glb` | 746 | -400..400, -325..325, 0..480 | dwa szczyty |
| `v1_d.glb` | 883 | -500..500, -300..300, 0..300 | niski, rozłożysty |

Siatki w każdym pliku (x = a, b, c, d), nazwa siatki = nazwa obiektu:

| Siatka | Kolor | Materiał |
|---|---|---|
| `gora_<x>_skala__Rock` | #6C737C | Rock |
| `gora_<x>_skala_ciemna__Rock` | #4B525C | Rock |
| `gora_<x>_snieg__Snow` | #F2F5F8 | Snow |

- Pivot całego masywu = środek podstawy, podstawa z = 0, bez spodu. Trzy siatki mają wspólny początek układu; Roblox
  po imporcie liczy środek każdej siatki osobno, więc masyw ustawiać jako jeden model, nie siatki pojedynczo.
- Front (do miasta) = Blender -Y. Tył ma mniej żeber.
- Ustawienie na renderach (kąt od osi widoku, odległość): d -39/1500, a -13/1300, b 14/1650, c 37/1300; masywy
  zachodzą na siebie, dzięki temu nie widać przerw przy ziemi. Warto zakryć podnóże lasem albo wzgórzem.
- Bez kolizji, zapytań i cieni, jak dzisiejszy pierścień (`HorizonController`).
- Sprawdzone na GLB: 0 trafień w tył ściany (ok. 22 tys. promieni z przodu, tyłu, boków i góry na masyw), brak dziur nad podstawą.
