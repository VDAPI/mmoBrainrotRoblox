# miasto.przedpola (R26, rzecz 3): cztery przedpola, wersja v1

Budowa: `python3 build.py [--only forge,ore,archery,arena] [--render 1,2,3] [--samples 16] [--no-glb]`
(render: po jednym modelu na wywołanie), karty: `python3 karta.py`. `scena.py` = otoczenie renderów, nigdy nie eksportowane
(domy, arena, strzelnica, postać, droga, latarnie uliczne to rekwizyty).

Front = Blender −Y (z niego wchodzi gracz), Z w górę, 1 jednostka = 1 stud, pivot (0, 0, 0) = środek placu na gruncie.
Podłoże: płyta 0,14–0,2 nad 0 z nieregularnym brzegiem opadającym do −0,6 (pojedyncze płyty chodnika do 0,3).
Siatki `prz_<plac>_<część>__<Materiał Roblox>`, bez tekstur, 0 PointLight.

| plik | nazwa w grze | trójkąty / 3500 | siatki / 8 | x | y | z |
|---|---|---|---|---|---|---|
| v1_forge.glb | city_yard_forge_01 | 3368 | 8 | −9.30..9.27 | −6.14..6.62 | −0.6..9.03 |
| v1_ore.glb | city_yard_ore_01 | 1563 | 8 | −5.25..5.17 | −5.66..4.30 | −0.6..5.11 |
| v1_archery.glb | city_yard_archery_01 | 3140 | 8 | −7.45..7.38 | −12.20..12.28 | −0.6..6.15 |
| v1_arena.glb | city_yard_arena_01 | 2685 | 8 | −7.12..7.23 | −4.68..5.29 | −0.6..13.6 |

**Strzelnica jest 14 szeroka i 24 głęboka** (tory biegną od frontu w głąb, tarcze przy +Y). W polu 24 × 14 trzeba ją obrócić o 90°.
Tarcze (3 snopy z deskami za nimi) nie były w briefie; bez nich tory nie czytały się jako strzelnica.

## Kolory (materiał Roblox, kolor)
ziemia Ground #5F5242, ziemia_ciemna Ground #463C32, tor Ground #7A6A52, kamien Slate #7E7A72, kamien_ciemny Slate #55524C,
belki Wood #3B2A1F, deski WoodPlanks #6A5139, dach Slate #343B47, wegiel Slate #1F2026, zelazo Metal #454C57, ruda Slate #75503C,
ruda_ciemna Slate #4C3B35, miedz Slate #9C6B40, sloma Fabric #8C7A50, krem Fabric #CFC7B6, czerwien Fabric #7C3A33,
zloto SmoothPlastic #C9A050, zar Neon #FF8A3A, okna Neon #FFB35C. Barwa siedzi w materiale GLB.

## Kolizje (układ Blendera: środek x, y; rozmiar x × y; wysokość od–do; obrót wokół Z, dodatni = w lewo patrząc z góry)
Siatki `CanCollide = false`; niewidoczne pudła. Płyty podłoża i dachów nie potrzebują kolizji.
- **forge**: zasiek (−4.95, 3.1) 7.2 × 4.8, 0–2.6; słupy (−8.3 / −1.6, 0.9 / 5.3) 0.5 × 0.5, 0–5.7; żużel (1.9, 3.7) 3.4 × 3.0, 0–1.4;
  sztaby (6.24, 3.62) 4.3 × 3.7, 0–2.2, −7°; wózek (4.2, −2.76) 4.0 × 2.8, 0–4.2, 8°; kozioł szyn (8.46, −2.15) 1.3 × 3.3, 0–1.9, 8°;
  kowadło (−3.0, −2.2) 2.2 × 2.0, 0–3.05, −10°; koryto (−6.6, −2.7) 4.3 × 2.1, 0–1.8, 17°.
- **ore**: hałda (−1.9, 1.05) 4.6 × 4.0, 0–1.6 i 2.4 × 2.2, 1.6–3.2; ściana tylna (−1.97, 3.3) 5.6 × 0.7, 0–3.5; ściana boczna
  (−4.3, 1.85) 0.6 × 2.8, 0–2.7; taczka (0.34, −3.37) 3.6 × 2.1, 0–2.2, 37°; stojak (3.0, 2.84) 4.2 × 1.7, 0–3.6, −17°;
  skrzynie (3.95, −0.55) 1.8 × 1.7, 0–1.7, 7° i (3.5, −2.45) 1.9 × 1.7, 0–1.5, 26°.
- **archery**: płotki (±6.45 i ±2.15, 1.7) 0.4 × 13.8, 0–1.5; belka strzału (0, −6.1) 13.8 × 0.6, 0–0.7; słupy latarń (±6.95, −6.1)
  0.6 × 0.6, 0–6; stojaki (−3.75, −9.0) 5.5 × 1.8, 0–4.2, 6° i (3.75, −9.0) to samo, −6°; ława (0, −10.6) 3.9 × 1.1, 0–1.5, 2°;
  tarcze ze ścianą (0, 10.1) 13.6 × 2.6, 0–4.5.
- **arena**: budka (−3.15, 2.2) 6.0 × 4.4, 0–6.9; lada (−3.15, −0.2) 4.1 × 1.0, 0–3.0; barierki (3.15, −0.75) 5.4 × 0.5, 0–2.9,
  (−1.3, −3.55) 10.4 × 0.5, 0–2.9 i (−6.2, −2.4) 0.5 × 2.8, 0–2.9; kosz ognia (2.0, 1.95) 2.2 × 2.2, 0–3.8; maszty (4.4, 3.3)
  1.4 × 1.4, 0–11 i (6.0, 1.1) 1.4 × 1.4, 0–8.7; kamień do wsiadania (5.2, −3.62) 1.7 × 1.1, 0–1.05.
  Kolejka: wejście z prawej (x ok. 4–6) między rzędami y −0.75 i −3.55, szerokość 2.8, dojście do lady w (−3.15, −2.0).

## Punkty świateł (x, y, z; dziś 0 PointLight, punkty tylko gdyby silnik je dodawał)
- forge: latarnia (−1.6, 0.32, 4.45), żar żużla (1.8, 2.7, 1.2), rozgrzana sztaba na kowadle (−2.3, −2.5, 3.2), ciepła sztaba (6.0, 4.5, 2.4).
- ore: latarnia na stojaku (4.64, 2.27, 4.1).
- archery: latarnie (±6.95, −6.1, 4.97).
- arena: okienko (−3.15, 1.0, 4.1), kosz ognia (2.0, 1.95, 4.4), latarenka na ladzie (−1.38, −0.42, 3.35).

## Czego pilnować
- Neon w grze będzie bardziej pomarańczowy niż w renderze (render prześwietla żar do żółtego).
- Ściany sprawdzone 60 000 promieni na model: żadnych dziur ani odwróconych ścian, zostają pojedyncze trafienia w same krawędzie.
