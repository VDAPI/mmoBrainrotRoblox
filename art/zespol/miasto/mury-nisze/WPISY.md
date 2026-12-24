# miasto.mury-nisze v1: wpisy

`python3 build.py` (3 GLB, `budzet.txt`), `python3 scene.py wall,walld,niche,ban,rock,rockd 26`, `python3 karta.py`
(`v1_karta.jpg`, `/mnt/project-files/zespol/miasto/R28/v1_mury.jpg`). Kamień i mech jak `city_retain_*`.
Front = Blender −Y, płaski tył y = 0, z 0 = grunt. Skala 1:1.

| Model | tris | Limit | Siatki | Pudło (Blender x; y; z) |
|---|---|---|---|---|
| city_retain_niche_01 | 1792 | 1800 | 7 | −5,98..5,98; −4,42..0; −1,50..13,00 |
| city_retain_banner_01 | 290 | 500 | 4 | −3,33..3,34; −1,25..0; 0..12,26 |
| city_cliff_rock_01 | 856 | 1200 | 4 | −12,35..12,35; −6,34..0; −1,50..15,00 |

## Ustawianie
- Tył na licu muru (oś odcinka − 1,25 × skala odcinka). Nisza mieści się między przyporami przy styku dwóch odcinków
  `midLong` (tam nie ma bluszczu ani otworów): rdzeń 8,1 szeroki, gzyms 8,5, skrzydła i misy ognia stają przed przyporami.
  Mur od 13 studów (na 13,5 szczyt niszy kończy się pod czapą).
- Sztandar: na środku styku dwóch odcinków, dół 0,6 nad ziemią, mur od 13 studów; na wysokim (18) z = 3–5.
- Skała: moduł co 24 (× rozciągnięcie do 1,3); kamienie wchodzą 0,35 w sąsiada z każdej strony. Bez lustra.

## Kolizja (Blender: środek; wymiary)
- Nisza: korpus (0; −0,8; 5,75) 8,0 × 1,6 × 14,5; misa (0; −2,9; 0,75) 5,0 × 2,8 × 4,5 (pełna do krawędzi, nie da się wejść
  do wody); boki (±5,0; −1,55; 1,8) 1,95 × 3,1 × 6,6. Razem 4 pudła.
- Sztandar: bez kolizji.
- Skała: jedno pudło (0; −2,2; 6,75) 24 × 4,4 × 16,5; osypisko bez kolizji.

## Światło
Jedno na niszę: PointLight w (0; −3,0; 7,0), kolor 255,186,110, Brightness ok. 1,5, zasięg 16. Sztandar i skała: 0.

## Kolory (`Data/KitColors.luau`)
- city_retain_niche_01: mni_fuga #3F3D3A, mni_k_dark #5E5C59, mni_k_mid #817E79, mni_k_light #8E8B85 (Slate),
  mni_mech_c #36522E (Grass), mni_woda #17585F (SmoothPlastic), mni_ogien #FFB35C (Neon).
- city_retain_banner_01: mba_k_dark #5E5C59, mba_k_mid #817E79 (Slate), mba_granat #1E2A44 (Fabric), mba_zloto #C9A050
  (SmoothPlastic).
- city_cliff_rock_01: mro_skala #5C6168, mro_skala_c #4E545B, mro_szczelina #2B2F35 (Slate), mro_mech #3F6136 (Grass).

## Dzisiejsza skała w grze
Sloty `cliff:a`, `cliff:b`, `cliff:c`, `cliff:post` (`Data/Kit`) → city_cliff_a_01, _b_01, _c_01, city_cliff_post_01.
Odcinki rw001–rw010 (bottom 12, top 32,5), kolejność w `Structures.CLIFF_ORDER`, moduł 12. Różnice przy podmianie:
- stare moduły mają 20,5 wysokości z parapetem (od z 17,6), nowa skała 15 i bez parapetu: skala pionowa 1,17 pod
  parapet albo 1,37 na całość;
- stare są ciepłobrązowe (#757068, #8C867D), nowa jest chłodna: słupek `cliff:post` trzeba przemalować albo wymienić;
- na ciągi 34 / 52,6 / 37,6 / 64 wypadają 2 / 2 / 2 / 3 moduły po 24 (rozciągnięcie 0,71 / 1,10 / 0,78 / 0,89).
