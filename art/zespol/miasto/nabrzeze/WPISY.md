# Nabrzeże (miasto.nabrzeze, R11): wpisy dla integracji

Zestaw pięciu osobnych modeli nad rzeką, w dwóch wersjach. Źródło: `python3 art/zespol/miasto/nabrzeze/build.py
--variant 1|2|3 [--render 1,2,3] [--samples 20]`, montaż `python3 art/zespol/miasto/nabrzeze/karta.py 1|2|3`.
Rendery Cycles (Eevee w chmurze nie startuje: brak libEGL), wieczór stylu C; woda, mur nabrzeża, teren i domy są
tylko w renderze.

- **v1, drewniane nabrzeże**: pomost z desek na palach (mokre ciemne pale, pas glonów, latarnia na wysięgniku, drabinka,
  beczki, sieć), kamienne schody prostopadłe do brzegu z policzkami i latarnią na słupku, szpiczasta łódź płaskodenna
  z ładunkiem i latarenką na rufie, żuraw słupowy (sylwetka Γ, kołowrót z korbami, skrzynia na linie), trzy drewniane
  pachoły z linami.
- **v2, kamienne nabrzeże z murkiem**: kamienne molo z murkiem, słupem latarni, kamiennymi pachołami i odbojnicami,
  schody biegnące wzdłuż muru nabrzeża za schodkowym murkiem (otwarcie do wody na dolnym podeście), barka
  z płóciennym daszkiem i wiosłem sterowym, żuraw deptakowy (kamienny parter, szachulcowe piętro, koło deptakowe
  widoczne z boku, czerwona dachówka), żeliwne i kamienny pachoł na granitowym krawężniku.

## Pliki i układ
- Osobne GLB: `vN_pomost.glb`, `vN_schody.glb`, `vN_lodz.glb`, `vN_zuraw.glb`, `vN_slupki.glb`. Każdy ma rodzica
  `nabrz_<model>` (pusty, w (0,0,0)) i siatki `nabrz_<model>_<materiał>__<MateriałRoblox>` (1 siatka = 1 materiał,
  kolor w materiale, bez tekstur, 0 świateł).
- `vN.glb` = cały zestaw w układzie z renderu (rodzice przesunięci jak w scenie montażu), tylko do podglądu.
- Osie: Blender (x, y, z) → GLB/Roblox (x, z, −y). Front = Blender −Y = strona wody (Roblox +Z). 1 j. = 1 stud.
- **Pivoty**: pomost, schody, łódź: (0,0,0) = środek obrysu na **poziomie wody** (woda Z 0). Żuraw, słupki: (0,0,0) =
  środek podstawy na **poziomie gruntu nabrzeża**. Importer Roblox stawia pivot w środku obwiedni, więc po imporcie
  ustaw `WorldPivot` na pozycję rodzica.
- Wysokości: pokład pomostu Z 1.5; schody od Z 4.0 (góra, brzeg) do podestu Z 0.4, stopień pod wodą do −0.35;
  żuraw i słupki stoją na nabrzeżu (w scenie Z 4); wysięgnik żurawia sięga ok. 8–9 studów w stronę wody (−Y), lina
  z ładunkiem schodzi poniżej poziomu gruntu (nad łódź).

## Budżet (zmierzone; limit 2500 trójkątów na model)
| v | model | trójkąty | siatki | obwiednia X × Y (Blender) | Z |
|---|---|---|---|---|---|
| 1 | pomost | 2427 | 16 | −4.3..4.2 × −8.4..8.0 | −2.6..5.6 |
| 1 | schody | 1495 | 10 | −5.2..5.2 × −6.7..7.1 | −2.2..7.3 |
| 1 | lodz | 1240 | 12 | −2.0..2.0 × −7.0..6.0 | −0.45..2.9 |
| 1 | zuraw | 1186 | 10 | −4.6..4.9 × −9.9..3.2 | −1.7..13.6 |
| 1 | slupki | 1115 | 7 | −5.4..5.4 × −2.7..2.2 | −0.9..2.6 |
| 2 | pomost | 1958 | 17 | −4.2..5.4 × −8.2..8.0 | −1.6..6.0 |
| 2 | schody | 1306 | 13 | −8.6..8.6 × −5.6..4.0 | −2.2..7.4 |
| 2 | lodz | 1624 | 12 | −2.1..2.1 × −6.9..8.4 | −0.45..2.7 |
| 2 | zuraw | 2390 | 17 | −5.4..4.6 × −8.6..4.4 | −2.5..14.5 |
| 2 | slupki | 1350 | 7 | −5.0..5.0 × −1.5..1.0 | −1.4..2.1 |

## Światła (GLB ich nie niesie; PointLight 255,186,110, Range 16–18, Brightness 2.0, Shadows wył.)
Pozycje lokalne Roblox (x, y, z) przy rdzeniu Neon latarni:
- v1: pomost (−2.70, 4.38, 7.50); schody (4.45, 6.59, −6.40); łódź (1.00, 2.33, −5.55); żuraw (0.00, 4.44, 1.30).
- v2: pomost (−3.45, 5.22, 7.45); schody (−7.85, 6.62, 4.20); łódź (0.00, 1.73, −0.60); żuraw: okno od wody
  (−2.25, 8.10, 3.93), okno boczne (−4.45, 8.00, 0.00), latarnia przy drzwiach (−4.25, 2.45, −1.40) (wystarczy jedna,
  przy drzwiach).

## Kolizje (propozycja)
- Kolizja: deski pomostu / bruk mola, stopnie i policzki schodów, kadłub łodzi (Hull), podstawa i maszt żurawia, pachoły.
- `CanCollide = false`: liny (`_lina__Fabric`), sieć, płótno daszka, mech, latarnie, drobny ładunek. Łódź zakotwiczona
  (`Anchored`), bez fizyki.
- Schody przechodnie: stopień 0.6 wysokości, 1.5 głębokości (v1 i v2).

## Treść
- Bez symboli religijnych: żuraw v1 ma maszt kończący się na wysięgniku (bez belki ponad nim), stężenia pojedyncze,
  korby kołowrotu w kształcie L, koło deptakowe ma 6 szprych; szachulec v2 bez krzyży (zastrzały tylko w narożach).

## v3 (R11, poprawki krytyka): pomost i schody z v1, barka i żuraw deptakowy z v2, słupki z v1
Pliki: `v3_pomost.glb`, `v3_schody.glb`, `v3_lodz.glb`, `v3_zuraw.glb`, `v3_slupki.glb`, `v3.glb` (zestaw, tylko
podgląd), `v3_1..3.png`, `v3_karta.jpg`. Pivoty, osie, nazwy siatek i kolizje jak wyżej.

- **Pomost 8 × 16** (deski X −4..4, Y −8..8, góra deski Z 1.5): 8 pali Ø 0.9 (po 4 na bok, X ±4.3, Y −7.4 / −2.5 /
  2.5 / 7.4) od Z −2.0 do Z 2.2 (0.7 nad deską), oczepy przez pale, 3 podłużnice, 3 ukośne zastrzały w płaszczyźnie pali
  pod deskami (Z 0.85 → −0.55, każdy w innym przęśle, bez X), liny na 3 palach, latarnia na wysięgniku z pala od wody.
- **Schody** (szer. 8, Z 4.0 → podest 0.4, stopnie 0.6 × 1.5): kamień przyciemniony o ~25 % do ciepłej szarości
  (stopnica `#7C766D`, czoło `#54504A`, policzki `#6D6861`, faza i daszki `#8E877C`), faza 0.15 na przedniej krawędzi
  każdego stopnia, ciemnozielony pas glonów 0.3 (`glony`, Grass `#2E3B2B`) u stóp czoła 3 dolnych stopni i na policzkach
  przy linii wody.
- **Barka 4 × 12**: górne pasy poszycia jaśniejsze (`deski` / `deski_jasne` `#76593F`), jasna listwa odbojowa Ø 0.22
  (`listwa`, Wood `#AE8E66`) wzdłuż burty.
- **Żuraw deptakowy** (dom 7 × 6, kalenica Z 14.5): wysięgnik leży na czubku słupa przed szczytem od wody (słup X 1.6,
  od Z 4.4 do 9.5, na kamiennym wsporniku), wznosi się 17° w stronę wody, dł. 7.2, nic nie wystaje nad złącze;
  zastrzał słup → wysięgnik; koło linowe Ø 1.5 między policzkami na końcu; lina do haka i skrzynia 1.4 na 4-cięgnowym
  zawiesiu (spód Z 0.9, Y −10.9); lina wraca wzdłuż wysięgnika przez luk w ścianie do bębna koła deptakowego.
  Szczyty: dwa zastrzały w V z belki wiązarowej (bez słupka przez belkę); ściany bez środkowych rygli (brak skrzyżowań
  słupek/rygiel), tylko pojedyncze zastrzały w narożach. Koło deptakowe: 8 szprych na obręcz (przesunięte o 22.5°).

| v | model | trójkąty | siatki | obwiednia X × Y (Blender) | Z |
|---|---|---|---|---|---|
| 3 | pomost | 1967 | 16 | −4.9..4.9 × −8.4..8.0 | −2.0..5.6 |
| 3 | schody | 1677 | 12 | −5.2..5.2 × −6.7..7.1 | −2.2..7.3 |
| 3 | lodz | 1624 | 14 | −2.1..2.1 × −6.9..8.4 | −0.45..2.7 |
| 3 | zuraw | 2446 | 17 | −5.4..4.6 × −12.0..4.4 | 0.0..14.5 |
| 3 | slupki | 1115 | 7 | −5.4..5.4 × −2.7..2.2 | −0.9..2.6 |

Światła v3 (pozycje lokalne Roblox x, y, z; GLB ich nie niesie, 0 PointLight w modelach): pomost (−3.01, 4.38, 7.40);
schody (4.45, 6.59, −6.40); łódź (0.00, 1.73, −0.60); żuraw: okno od wody (−0.10, 7.60, 3.93), okno boczne
(−4.45, 7.80, 0.00), latarnia przy drzwiach (−4.25, 2.45, −1.40) (wystarczy jedna, przy drzwiach).
Kolizje v3: jak wyżej; skrzynia na linie i liny `CanCollide = false`, koło linowe bez kolizji.
