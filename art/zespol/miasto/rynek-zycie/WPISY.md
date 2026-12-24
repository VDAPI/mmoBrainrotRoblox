# miasto.rynek-zycie (R26): cztery żywe miejsca na Rynek, wersja v2

Budowa: `python3 build.py [--only ogrodek,herold,woz,owoce] [--render ogrodek_1,...,razem_3] [--samples 16] [--no-glb]`,
`karta.py` = montaże v1. `scena.py` = scena renderów (postacie, domy, światła), nigdy nie eksportowana.

- **v1**: ogródek karczmy (pasiasty dach na 4 słupach, złoty kufel na szczycie, 4 stoły z ławami, lampiony, płotek z donicami,
  beczka z kranem); podest herolda (granatowo-złoty baldachim, złoty róg na kotarze, pulpit ze zwojem, bęben, 2 kosze ognia,
  skrzynia zwojów); rozładunek wozu kupieckiego (plandeka zwinięta od rampy, bele sukna, beczki, worki, waga z odważnikami,
  skrzynie); stragan owoców i kwiatów (12 skrzynek na 3 stopniach, 6 wiader kwiatów, dynie, 3 latarenki).

- **v2** (po krytyku R26; liczby niżej są dla v2, pliki v1 zostają do porównania):
  - ogródek: dach łupkowo-niebieski z kremem, o 0.9 wyżej; 12 lampionów jednej wielkości (o 25% mniejsze) co 2.7 studa, najniższy
    7.05 nad ziemią; beczka na koźle przy bocznym płotku, nie dotyka słupa ani płotka, kran do frontu; mniejsze kwiaty.
  - herold: kosze ognia 1.5 studa dalej na boki, granat #1E2A44, płomień #FFB35C na ciemniejszym dole #D8702C.
  - wóz: przygaszone bele, ciemny dolny pas i łaty na plandece, waga (szalki stalowe) ponad 1 stud od skrzyń i bel.
  - owoce: śliwka #4A3548, żółcie i czerwienie ciemniejsze o 22–24%, markiza w przygaszonej czerwieni z kremem, kwiaty mniejsze
    o 40%, każdy pochylony inaczej.

## Budżet i wymiary (Blender: x w prawo, y w głąb, front −Y, z w górę; pivot (0, 0, 0) na gruncie; 1 = 1 stud)
| plik | korzeń | trójkąty | siatki | x | y | wys. |
|---|---|---|---|---|---|---|
| v2_ogrodek.glb | city_rynek_garden_01 | 3484 / 3500 | 8 / 8 | −11.44..11.44 | −7.12..7.18 | 12.95 |
| v2_herold.glb | city_rynek_herald_01 | 2923 / 3500 | 8 / 8 | −6.41..6.41 | −4.02..4.18 | 15.50 |
| v2_woz.glb | city_rynek_wagon_01 | 3469 / 3500 | 8 / 8 | −6.99..7.86 | −4.62..4.75 | 7.61 |
| v2_owoce.glb | city_rynek_fruit_01 | 3467 / 3500 | 8 / 8 | −6.18..6.26 | −3.84..4.08 | 10.42 |

Bez tekstur, 0 PointLight. Wejście do ogródka: od frontu, x 0.8..4.2. Schodki herolda: od frontu, x ±1.75.

## Kolizje v2 (zmienione względem v1 oznaczone **[v2]**; układ Blendera: środek x, y, z; wymiary x, y, z; obrót wokół z w stopniach)
Siatki modelu `CanCollide = false`; niewidoczne pudła. Zamiana na lokalne Roblox: (−x, z, y) przy froncie −Z.

**city_rynek_garden_01**
- płotek i donice przód lewy (−5.0, −6.5, 1.1) 11.6 × 1.2 × 2.2; przód prawy (7.65, −6.5, 1.1) 6.6 × 1.2 × 2.2
- tył (0, 6.5, 1.1) 22 × 0.6 × 2.2 (donica w środku wystaje 0.3); boki (±10.8, 0, 1.1) 0.6 × 13 × 2.2
- słupy **[v2]**: (−10.2, ±5.3), (−0.6, ±5.3), (10.2, ±5.3), z 4.4: 0.6 × 0.6 × 8.8
- stoły: (−5.5, −2.55, 1.45) 6.0 × 2.3 × 2.9 obrót 2; (−4.6, 2.75, 1.45) 5.6 × 2.3 × 2.9 obrót −2;
  (4.6, 3.2, 1.45) 5.6 × 2.3 × 2.9 obrót 3; (7.0, −2.75, 1.45) 5.2 × 2.3 × 2.9 obrót 93
- ławy (po 2 na stół): 2.05 od osi stołu w poprzek, z 0.82: (długość − 0.4) × 1.0 × 1.64, obrót jak stół
- beczka **[v2]** (−9.0, 3.3, 1.5) 2.0 × 2.6 × 3.0. Dach, lampiony i liny bez kolizji.

**city_rynek_herald_01**
- scena (0, 0.98, 1.05) 10 × 5.95 × 2.1
- schody: klin albo 3 pudła 3.6 szerokie: (0, −2.9, 0.26) 3.6 × 2.2 × 0.53; (0, −2.56, 0.53) 3.6 × 1.52 × 1.05; (0, −2.22, 0.79) 3.6 × 0.84 × 1.58
- słupy baldachimu (±4.35, 0.35) i (±4.35, 3.45), z 5.85: 0.8 × 0.8 × 7.5; tylna ścianka (0, 3.4, 3.15) 8.7 × 0.5 × 2.1
- pulpit (−2.75, −0.8, 3.5) 1.9 × 1.3 × 2.8; bęben (2.85, −0.55, 3.6) 2.4 × 2.4 × 3.0; skrzynia (−3.0, 2.1, 2.7) 1.5 × 1.0 × 1.2 obrót 7
- kosze ognia **[v2]** (±5.5, −3.15, 2.2) 1.6 × 1.6 × 4.4. Miejsce herolda (NPC): (−2.75, 0.6), stopy na 2.1, twarzą do −Y.

**city_rynek_wagon_01**
- wóz z plandeką (−0.7, 2.35, 3.8) 8.4 × 4.6 × 7.6; dyszle (−6.0, 2.35, 0.6) 2.2 × 2.2 × 1.2
- rampa: klin od (3.3, 2.35, 2.7) do (6.65, 2.35, 0), szeroki 2.5 (albo bez kolizji)
- bele (−1.7, −2.85, 1.45) 3.8 × 2.8 × 2.9; beczki (−5.3, −1.8, 1.25) 3.2 × 3.6 × 2.5; worki (−5.6, −3.7, 0.8) 2.6 × 1.8 × 1.6
- **[v2]** waga (2.35, −2.9, 2.6) 2.6 × 2.0 × 5.2; skrzynie (6.7, −0.75, 1.7) 2.3 × 2.1 × 3.4 obrót 3; otwarta skrzynia (6.6, −3.2, 1.0) 1.8 × 1.7 × 2.0 obrót −6

**city_rynek_fruit_01**
- lada, stopień 1 (−1.07, −2.05, 0.9) 7.1 × 1.4 × 1.8; stopień 2 (−1.07, −0.65, 1.35) 7.1 × 1.4 × 2.7; stopień 3 (−1.07, 0.75, 1.8) 7.1 × 1.5 × 3.6
- tylna ściana (0, 3.2, 2.25) 9.5 × 0.5 × 4.5; słupy (±4.75, −2.0, 3.8) i (±4.75, 3.2, 5.0) 0.6 × 0.6 × 7.6 / 10
- półka kwiatów (4.15, 0.8, 1.6) 3.0 × 1.6 × 3.2; wiadra (4.4, −1.9, 0.8) 3.0 × 3.2 × 1.6; jabłka i dynie (−5.2, −1.6, 0.8) 1.6 × 4.2 × 1.6

## Punkty świateł (opcjonalne PointLight 255,186,110; modele nie mają żadnych)
- ogródek: stoły (−5.5, −2.5, 3.9), (4.6, 3.2, 3.9); lampiony **[v2]** (4.8, −5.3, 7.5), (10.2, 0, 7.5). Wystarczy jedno: (1.5, 0, 6.6), zasięg 18.
- herold: ogień **[v2]** (±5.5, −3.15, 4.9), zasięg 14 (ten punkt także dla cząsteczek ognia).
- wóz: latarnia (−4.15, 0.0, 4.2), zasięg 10.
- stragan: latarnie (±4.75, −2.9, 5.4), (−1.1, 3.2, 5.2). Wystarczy jedno: (0, −3.2, 5.6), zasięg 14.

## KitColors (nazwa siatki `ryz_<model>_<część>__<materiał>`; te same kolory we wszystkich modelach)
belki #3B2A1F (Wood); deski #6A5139 (WoodPlanks); plotno #B9AC8E, plotno_stare #6F644F, czerwien #7A3B35, bordo #6C3830,
lupek #2F4652, granat #1E2A44 (Fabric); zloto #C9A050, zolte #A28337, fiolet #4A3548, cyna #97928A, zelazo #1E1E22 (SmoothPlastic);
lisc #46683A (Grass); okna #FFB35C, zar #D8702C (Neon).
- ogrodek: belki, zloto, lupek, plotno, okna, deski, cyna, lisc (bez czerwien)
- herold: belki, deski, granat, zloto, plotno, zelazo, zar, okna (bez deski_stare; zar = dół płomieni)
- woz: belki, zelazo, deski, plotno, plotno_stare, granat, czerwien, okna (bez zloto)
- owoce: belki, plotno, bordo, deski, lisc, zolte, fiolet, okna (bordo zamiast czerwien)

## Treść
Bez krzyży (koła po 7 szprych, skrzynie z poziomych desek, sznury bębna w zygzak), bez kształtu szubienicy (waga na kozłach w A,
lampiony między dwoma słupami, latarnie na półce przy słupie). Kufle bez napisów.
