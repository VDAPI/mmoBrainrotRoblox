# miasto.mury-nisze v4: wpisy

`python3 build.py` (4 GLB, `budzet.txt`), `python3 scene.py reyed,reye,rcamd,rtop1d,rtop2d,rjointd,rclosed 20`, `python3 check.py` (szpary pod gzymsem: 0), `python3 karta.py`
(`v4_karta.jpg`, `/mnt/project-files/zespol/miasto/R28/v4_skala.jpg`). Kamień i mech jak `city_retain_*`.
Front = Blender −Y, płaski tył y = 0, z 0 = grunt. Skala 1:1.
Skała ma osie dzisiejszej (`skala-zamkowa`): y 0 = oś odcinka, z 0 = bottom, grunt na z 2, taras na z 18.

| Model | tris | Limit | Siatki | Pudło (Blender x; y; z) |
|---|---|---|---|---|
| city_retain_niche_01 | 1795 | 1800 | 7 | −5,98..5,98; −4,42..0; −1,50..13,00 |
| city_retain_banner_01 | 450 | 500 | 4 | −3,60..3,60; −1,36..0; 0,50..12,25 |
| city_cliff_rock_01 | 1199 | 1200 | 4 | −13,77..14,55; −4,50..1,72; −1,50..20,50 |
| city_cliff_rock_02 | 1181 | 1200 | 4 | −13,77..14,55; −4,50..1,72; −1,50..20,50 |

## Ustawianie
- Tył na licu muru (oś odcinka − 1,25 × skala odcinka). Nisza mieści się między przyporami przy styku dwóch odcinków
  `midLong` (tam nie ma bluszczu ani otworów): rdzeń 8,1 szeroki, gzyms 8,5, skrzydła i misy ognia stają przed przyporami.
  Mur od 13 studów (na 13,5 szczyt niszy kończy się pod czapą).
- Sztandar: na środku styku dwóch odcinków, z 0 modelu na 0,6 nad ziemią (końce płótna wtedy 1,1), mur od 13 studów; na wysokim (18) z = 3–5.
- Skała: moduł 24, na zmianę 01, 02. Parapet kończy się równo na ±12, lico to jedna siatka, a oba końce każdego
  modułu mają tę samą poszarpaną krawędź w spękaniu, więc styk jest szczelny; bez lustra i obrotu. Wolny koniec i załamanie zakrywa `city_cliff_post_01` (sprawdzone renderem `rend`).

## Kolizja (Blender: środek; wymiary)
- Nisza: korpus (0; −0,8; 5,75) 8,0 × 1,6 × 14,5; misa (0; −2,9; 0,75) 5,0 × 2,8 × 4,5 (pełna do krawędzi, nie da się wejść
  do wody); boki (±5,0; −1,55; 1,8) 1,95 × 3,1 × 6,6. Razem 4 pudła.
- Sztandar: bez kolizji.
- Skała: pudła odcinka z `Structures.cliffs` i `CLIFF_FACE` 3,6 bez zmian: stopa skały nie wychodzi poza 3,6 przed oś.
  Luźne głazy (do 4,5) bez kolizji.

## Światło
Jedno na niszę: PointLight w (0; −5,2; 7,6), kolor 255,186,110, Brightness ok. 1,5, zasięg 16. Sztandar i skała: 0.

## Kolory (`Data/KitColors.luau`)
- city_retain_niche_01: mni_fuga #3F3D3A, mni_k_dark #5E5C59, mni_k_mid #817E79, mni_k_light #8E8B85 (Slate),
  mni_mech_c #36522E (Grass), mni_woda #17585F (SmoothPlastic), mni_ogien #FFB35C (Neon).
- city_retain_banner_01: mba_k_mid #817E79 (Slate), mba_granat #1E2A44, mba_brud #262734 (Fabric), mba_zloto #C9A050
  (SmoothPlastic). Nie ma już mba_k_dark.
- city_cliff_rock_01, _02: mro_skala #6B6A67, mro_jasna #7F7A72 (parapet, półki i górne fasety), mro_ciemna #5E5C59 (przy ziemi, spękania, podcięcia)
  (Slate), mro_mech #304A2A (Grass, 18% ciemniejszy niż #3B5B33 z v3 i na słupku). Nie ma już mro_skala_c i mro_szczelina.

## Podmiana skały w grze (`Data/Kit`, `Structures`)
- Sloty cliff:a / b / c → dwa modele; `cliff:post` zostaje. Wysokość pudła 22, `sink` 1,5 / 22.
- `CLIFF_MODULE` 12 → 24, a `span` NIE 1: pudło ma 28,32, skok 24, więc `span = 24 / 28.324` (0,847).
- `anchor` (oś od środka pudła): obie `{ -0.388, -1.390 }`.
- Ciągi 34 / 52,6 / 37,6 / 64 → 2 / 2 / 2 / 3 sztuki: rozciągnięcie 0,71 / 1,10 / 0,78 / 0,89. Pierwszy (rw001–rw002) wypada
  tuż pod zakresem 0,75–1,15; alternatywa to 1 sztuka × 1,42.
