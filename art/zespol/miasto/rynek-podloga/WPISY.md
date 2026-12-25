# miasto.rynek-podloga: kamienne wstawki w podłodze Rynku, wersja v1

Budowa: `python3 build.py [--render top,eye,ring,cross] [--out <folder>] [--samples 14] [--no-glb]`. Skrypt pada przy przekroczonym limicie
trójkątów i przy ściance patrzącej w dół. Układ Blendera (Z w górę), 1 jednostka = 1 stud, grunt = 0, pivot = środek układu.

| plik | korzeń | trójkąty | siatki | obrys na gruncie x | y | z |
|---|---|---|---|---|---|---|
| v1_ring.glb | city_rynek_ring_01 | 588 / 700 | 3 / 3 | 0..30 (promień 25..30) | 0..30 | -0.40..0.155 |
| v1_kerb.glb | city_rynek_kerb_01 | 90 / 120 | 3 / 3 | -5.93..5.93 (moduł 12) | -0.80..0.80 | -0.40..0.149 |
| v1_cross.glb | city_rynek_cross_01 | 490 / 500 | 3 / 3 | -5..5 | -6..6 | -0.40..0.155 |

Znacznik `<nazwa>__ref` (sześcian 1 stud, środek 0, 0, 0.5) jest w GLB, liczby podane bez niego. Bez tekstur, świateł i spodów.

| siatka (we wszystkich trzech) | kolor | co to | trójkąty ring / kerb / cross |
|---|---|---|---|
| ryp_plyty__Slate | #ACB1B9 | jasne płyty, tarcza medalionu | 182 / 40 / 171 |
| ryp_plyty_ciemne__Slate | #8B919B | drugi odcień płyt | 126 / 10 / 205 |
| ryp_ornament__Slate | #6A717C | krawężnik, rama, klepsydra | 280 / 40 / 114 |

## Pudełko z podziemnym skosem (układ GLB: x, y w górę, z = -y Blendera)
Boki płyt schodzą pod kątem 45° do -0.4, więc pudełko siatek jest o ok. 0.4 większe z każdej strony niż obrys na gruncie:
- ring: x -0.33..30.43, y -0.40..0.16, z -30.43..0.33
- kerb: x -6.33..6.33, y -0.40..0.15, z -1.21..1.20
- cross: x -5.40..5.40, y -0.40..0.16, z -6.40..6.40
Ustawiać względem znacznika / korzenia, nie środka pudełka.

## Ustawienie (współrzędne miasta x, z)
- Pierścień: cztery kopie w (176, 20), obrót 0 / 90 / 180 / 270 stopni wokół pionu. Kopia bez obrotu zajmuje ćwiartkę +x, -z. Medalion na 45 stopniach.
- Obrzeże: środek 0,8 za krawędzią drogi (W-E: z = 49.2 i 62.8), co 12 studów. Ciemny wąski rząd (-y Blendera = +z) od strony drogi:
  po północnej stronie bez obrotu, po południowej obrót 180.
- Pominąć odcinki bliżej niż 30.9 od (176, 20) (pierścień dotyka krawędzi drogi W-E i wchodzi ok. 7 studów w pas drugiej drogi) i odcinki na drugiej drodze.
  W układzie z renderu (liczone od skrzyżowania na zewnątrz) wychodzą 42 odcinki.
- Skrzyżowanie: (204, 56) bez obrotu, dłuższy bok (12) wzdłuż z.
- CanCollide, CanTouch, CanQuery i CastShadow wyłączone.

## KitColors.luau
```lua
	city_rynek_ring_01 = table.freeze({ -- rynek-podloga v1_ring.glb
		ryp_ornament = "#6A717C",
		ryp_plyty = "#ACB1B9",
		ryp_plyty_ciemne = "#8B919B",
	}),
```
To samo dla `city_rynek_kerb_01` (v1_kerb.glb) i `city_rynek_cross_01` (v1_cross.glb).

## tools/kit/town_models.py
```python
    'city_rynek_ring_01': 'rynek-podloga v1_ring.glb',
    'city_rynek_kerb_01': 'rynek-podloga v1_kerb.glb',
    'city_rynek_cross_01': 'rynek-podloga v1_cross.glb',
```

## v2 (2026-12-25): jeden model
`v2_floor.glb` (`city_rynek_floor_01`): 4 ćwiartki, 39 obrzeży i skrzyżowanie w trzech siatkach, 6352 trójkąty, zamiast 141 siatek w grze. Pivot (184, 45) mapy,
środek pudełka (182, 50.475), szerokość 152,6. Kolory ciemniejsze: #9EA3AB, #838993, #6A707A. Bez odcinka (204,-26)-(196,-40), bo teren tam opada, i bez obrzeży
pod rzeczami z listy `THINGS`. Tabela wyżej opisuje części (GLB części tylko z `--parts`).

## v3 (2026-12-25, po krytyku)
`v3_floor.glb`: cieplejszy, ciemniejszy kamień (#9A978F, #7F7C76, #5F5E5F), na każdym wolnym końcu obrzeża kamień z rombem, bez samotnych odcinków. Środek pudełka
(182, 50.374), szerokość 156,35.
