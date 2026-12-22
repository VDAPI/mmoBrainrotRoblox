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

## v4 (R11, poprawki krytyka v3)

Pliki: `v4_pomost.glb`, `v4_schody.glb`, `v4_lodz.glb`, `v4_zuraw.glb`, `v4_slupki.glb` (słupki bez zmian od v1),
`v4.glb` (montaż), `v4_1..3.png`, `v4_karta.jpg`. Pivoty, osie, nazwy siatek jak w v3
(`python3 art/zespol/miasto/nabrzeze/build.py --variant 4`).

- **Latarnia pomostu**: prosty słup 0.36 × 4.0 na głowicy pala od wody (−X), latarnia Neon stoi na czubku. Bez ramienia
  i bez niczego wiszącego. Latarnia przy drzwiach żurawia stoi na kamiennym wsporniku, latarnia barki na słupku na
  dziobie (zamiast wiszących).
- **Schody**: każdy stopień z 2–3 bloków o losowej szerokości, czoło każdego przesunięte naprzemiennie o 0.10–0.15;
  dwa tony kamienia naprzemiennie (stopnica `#7C766D` / `#69645C`, czoło `#54504A` / `#48443F`, faza `#8E877C` /
  `#79736A`, ok. 15 % różnicy). Glony ciemnozielono-brązowe (`glony_b`, Grass `#353A24`) na 2 najniższych stopniach
  (pas u stóp czoła i postrzępiony język na stopnicy). Żelazna poręcz usunięta; zamiast niej kamienne murki boczne
  1.1 nad stopnicą z czapką (dwa tony czapki).
- **Żuraw**: wysięgnik 0.8 × 0.8, dł. 8.6 (17°) z dwiema żelaznymi obejmami, dwa zastrzały ze słupa (wachlarz, bez
  krzyżowania), koło linowe między policzkami 1.0; lina schodzi do bloczka (drewno 0.5 × 0.6 × 0.85, dwie żelazne
  obręcze, oś), pod nim otwarty żelazny hak J, zawiesie 4-cięgnowe i skrzynia 1.4 (spód Z −1.4 lokalnie, czyli nad
  barką). Lina w lokalnym Y −12.57: **pivot żurawia stawiać 8.8 studa za krawędzią nabrzeża**, wtedy lina jest 3.75
  poza krawędzią, a skrzynia nad wodą / barką (barka w montażu: oś 3.75 od krawędzi). Koło deptakowe: obręcz z 10
  segmentów, 8 szprych na obręcz.
- **Deski pomostu**: 3 tony (`deski`, `deski_ciemne`, `deski_jasne`, nigdy dwa takie same obok siebie), końce
  nierówne (−0.2..+0.5 poza krawędź), co trzecia deska z dwóch kawałków z przesuniętym stykiem w innym tonie.
- **Barka**: kadłub 12.0 (Y −6..6); krótsze wiosło sterowe (do Y 6.9) i lina dziobowa (do Y −6.2), obwiednia 13.2.

| v | model | trójkąty | siatki | obwiednia X × Y (Blender) | Z |
|---|---|---|---|---|---|
| 4 | pomost | 2003 | 16 | −4.9..4.9 × −8.4..8.0 | −2.0..7.2 |
| 4 | schody | 1539 | 15 | −5.2..5.2 × −6.8..7.2 | −2.2..7.3 |
| 4 | lodz | 1628 | 14 | −2.1..2.1 × −6.2..6.9 | −0.45..2.7 |
| 4 | zuraw | 2282 | 17 | −5.4..4.6 × −13.3..4.4 | −1.4..14.5 |
| 4 | slupki | 1115 | 7 | −5.4..5.4 × −2.7..2.2 | −0.9..2.6 |

Światła v4 (pozycje lokalne Roblox x, y, z; 0 PointLight w GLB): pomost (−4.32, 6.54, 7.36); schody (4.45, 6.59,
−6.40); łódź (1.10, 2.09, 4.90); żuraw: okno od wody (−0.10, 7.60, 3.93), okno boczne (−4.45, 7.80, 0.00), latarnia
przy drzwiach (−3.90, 2.55, −1.40).
Kolizje v4: jak v3; bloczek, hak, skrzynia na linie i liny `CanCollide = false`.

## v5 (R11, poprawki krytyka v4: żuraw osobno, schody w szarości nabrzeża, pomost z poręczą)

Pliki: `v5_pomost.glb`, `v5_schody.glb`, `v5_lodz.glb` (barka jak v4), `v5_zuraw.glb`, `v5_slupki.glb` (jak v1),
`v5.glb` (montaż), `v5_1..3.png`, `v5_karta.jpg`. Pivoty, osie, nazwy siatek jak w v3/v4
(`python3 art/zespol/miasto/nabrzeze/build.py --variant 5 --render 1,2,3`; karta: `python3 .../karta.py 5`).

- **Żuraw wolnostojący** (`v5_zuraw.glb`, pivot = środek słupa na poziomie bruku): kamienna stopa 2.4 × 2.4 (Z 0..0.75),
  słup 1.2 × 1.2 do Z 10.4 z czapką (szczyt 11.2), trzy żelazne obejmy, dwa krótkie zastrzały u stopy (w płaszczyźnie X).
  Wysięgnik 0.72 × 0.72, dł. 9.6, 40° w górę w stronę wody (−Y), od Z 6.0 do ok. 12.2; zastrzał słup → wysięgnik,
  lina odciągowa z głowicy słupa skośnie do głowicy wysięgnika (nigdy poziomo). Na końcu policzki i koło linowe Ø 1.24,
  lina do jasnego bloczka (`blok_z`, Wood `#B89A72`, żelazne obręcze), hak, zawiesie i jasna skrzynia 1.4 (`deski_z`,
  WoodPlanks `#A6865E`, spód Z −1.6). Drewno żurawia `drewno_z` `#977552` / `drewno_z2` `#836446` (2 tony jaśniej niż
  belki fasad `#3B2A1F`). Lina nośna wraca po wysięgniku i po boku słupa do kołowrotu za słupem (bęben Ø 0.72, korby);
  za kołowrotem mała buda z desek 3.8 × 2.6 (kalenica Z 4.2, poniżej nasady wysięgnika) z latarnią przy drzwiach.
  U stopy 3 skrzynie i 2 worki.
- **Gdzie postawić żuraw**: środek słupa **1.6 studa za krawędzią nabrzeża** (lokalne −Y = woda, przód stopy 0.5 za
  krawędzią). Wtedy koniec wysięgnika wystaje 5.9 nad wodę, a lina ze skrzynią wisi 6.8 od krawędzi. Barka pod hakiem:
  oś barki 6.4–6.8 od krawędzi, skrzynia przy dziobie (w montażu barka X −21.5, żuraw X −18).
- **Schody**: kamień schłodzony i przyciemniony do szarości nabrzeża (stopnice `#6C6D6C` / `#626362`, czoła `#525453` /
  `#4A4C4C`, czapki murków `#7C7D7B` / `#727371`); jasny nosek `#8E8E8A` tylko na środkowych (chodzonych) kamieniach.
  Mech: 4 łatki grubości 0.05 wtopione w wewnętrzne naroża stopni (język na stopnicy u stóp czoła + rąbek 0.2–0.4 na
  czole), `mech_d` Grass `#33432A` (2 tony ciemniej niż `mech`); bez luźnych sześciokątnych łatek. Zewnętrzne ściany
  murków: bloki ok. 2.0 × 1.0 w dwóch szarościach (`#6A6C6C` / `#5D5F5F`) z przesuniętymi spoinami, ciemny rdzeń jako
  spoina; bloki przycięte pod czapką każdego stopnia murka.
- **Pomost**: niskie belki krawędziowe (czytane jako ukośna belka na pokładzie) usunięte; poręcz wzdłuż krawędzi −X
  równolegle do niej: 7 słupków co ok. 2.6, 2.5 nad pokładem, poręcz i środkowa listwa; sieć suszy się na poręczy.
  Od strony lądu (+Y) kładka 2 × 5.2 z desek na kamiennym przyczółku 6.3 × 2.4 (Y 8.5..10.9, wierzch Z 2.15), dwa
  słupki na końcu. Latarnia na słupie na zewnętrznym rogu od wody (+X, −Y); drabina przeniesiona na stronę −X.

| v | model | trójkąty | siatki | obwiednia X × Y (Blender) | Z |
|---|---|---|---|---|---|
| 5 | pomost | 2131 | 19 | −4.75..4.90 × −8.42..10.90 | −2.0..7.2 |
| 5 | schody | 1475 | 18 | −5.17..5.17 × −6.84..7.18 | −2.2..7.25 |
| 5 | lodz | 1628 | 14 | −2.11..2.11 × −6.23..6.92 | −0.45..2.72 |
| 5 | zuraw | 1062 | 17 | −2.66..2.56 × −9.14..5.47 | −1.6..13.07 |
| 5 | slupki | 1115 | 7 | −5.40..5.40 × −2.69..2.16 | −0.94..2.58 |

Światła v5 (pozycje lokalne Roblox x, y, z; 0 PointLight w GLB): pomost (4.30, 6.54, 7.44); schody (4.45, 6.59, −6.40);
łódź (1.10, 2.09, 4.90); żuraw: latarnia przy drzwiach budy (−1.45, 2.36, −2.15).
Kolizje v5: słup, stopa, buda, skrzynie u stopy kolidują; wysięgnik, koło, lina, bloczek, hak i wisząca skrzynia
`CanCollide = false`. Pomost: poręcz i kładka kolidują.

## v6 (R11, poprawki krytyka v5: bez krzyży, żuraw ze skrzynią na zawiesiu, pachoły-grzybki, jaśniejsza barka)

Pliki: `v6_pomost.glb`, `v6_schody.glb`, `v6_lodz.glb`, `v6_zuraw.glb`, `v6_slupki.glb`, `v6.glb` (montaż),
`v6_1..3.png`, `v6_karta.jpg` (`python3 art/zespol/miasto/nabrzeze/build.py --variant 6 --render 1,2,3 --samples 32`;
karta: `python3 .../karta.py 6`). Pivoty, osie i nazwy siatek jak w v5.

- **Skrzynie (cały zestaw)**: nowa skrzynia `crate6`: obręcze góra / środek / dół i dwie równoległe listwy na wieku;
  żadnych ukośnych listew ani krzyży (łódź, żuraw, pomost).
- **Żuraw**: drewno `drewno_z6` Wood `#6E5238` / `drewno_z6b` `#604731`, 2 żelazne obręcze na słupie (Z 2.9 i 8.7).
  Na linie bloczek, hak i skrzynia 2 × 2 × 2 (`deski_z6` WoodPlanks `#8A6B4B`) na zawiesiu z dwóch lin (po jednej na
  bok X, pod dnem listwa z liny); wierzch skrzyni 3.5 pod głowicą wysięgnika, oś liny 8.4 od osi słupa (lokalne Y −8.38,
  6.8 za krawędzią nabrzeża). U stopy stos 4 skrzyń (2 + 1 na górze po +X, 1 po −X) i beczka.
- **Pachoły** (`v6_slupki.glb`): 3 przysadziste walce Ø 1.2 × 1.5 (`pachol` Wood `#5A4838`) z szyjką i kołnierzem-grzybkiem
  Ø 1.56, zaokrąglony wierzch, mokra stopa, żelazna obręcz, kamienna płyta; na każdej szyjce 2 zwoje liny, liny między
  nimi zwisają 0.5; zwój na ziemi i lina przez krawędź.
- **Łódź**: burty `deski_l` `#76593F` / `deski_l2` `#86684A`, wnętrze `deski_l3` `#6A5039` (1–2 tony jaśniej); 2 ławki
  poprzeczne (Y −3.9 i −0.1, Z 0.64), drąg wzdłuż burty +X, wiosło na ławkach po −X, pokładzik dziobowy ze zwojem liny;
  latarnia na słupku przeniesiona na −X.
- **Schody**: każdy kamień w jednym z 3 tonów (stopnice `#757675` / `#6C6D6C` / `#636463`, czoła `#5A5C5B` / `#525453` /
  `#4B4D4C`, nigdy dwa takie same obok siebie), faza 0.1; mokry pas `kamien_wet6` Slate `#383A3A` od Z 0 do 0.5
  (podest, dolny stopień, murki), bez pasa glonów.
- **Pomost**: model jak v5; w montażu przesunięty w rzekę (cały pomost nad wodą, pale w wodzie, przyczółek kładki na linii
  brzegu). W grze stawiać pomost tak, by teren pod pokładem był < Z 0.
- Rendery: miękkie słońce (kąt 16°), woda mniej lustrzana, słabsze światła latarni; bez twardych jasnych klinów.

| v | model | trójkąty | siatki | obwiednia X × Y (Blender) | Z |
|---|---|---|---|---|---|
| 6 | pomost | 2157 | 19 | −4.78..4.85 × −8.42..10.90 | −2.0..7.2 |
| 6 | schody | 1327 | 15 | −5.17..5.17 × −6.81..7.18 | −2.2..7.25 |
| 6 | lodz | 1542 | 16 | −2.11..2.11 × −6.23..6.92 | −0.45..2.72 |
| 6 | zuraw | 1246 | 16 | −2.75..2.85 × −9.42..5.47 | −0.04..13.07 |
| 6 | slupki | 1421 | 7 | −5.20..5.20 × −2.69..2.26 | −0.95..1.56 |

Światła v6 (lokalne Roblox x, y, z; 0 PointLight w GLB): pomost (4.35, 6.54, 7.35); schody (4.45, 6.59, −6.40);
łódź (−1.00, 2.09, 4.75); żuraw: latarnia przy drzwiach budy (−1.45, 2.36, −2.15).
Kolizje v6: jak v5; wisząca skrzynia, zawiesie, lina, bloczek i hak `CanCollide = false`; pachoły kolidują (walec),
liny między nimi nie.

## v7 (R11, poprawki krytyka v6: krzyż na przyczółku, zawiesie w V, ciągłe policzki schodów, spłowiały pokład)

Pliki: `v7_pomost.glb`, `v7_schody.glb`, `v7_lodz.glb`, `v7_zuraw.glb`, `v7_slupki.glb`, `v7.glb` (montaż),
`v7_1..3.png`, `v7_zblizenie.png` (zbliżenie przyczółka), `v7_karta.jpg`
(`python3 art/zespol/miasto/nabrzeze/build.py --variant 7 --render 1,2,3 --samples 32`; karta: `python3 .../karta.py 7`).
Pivoty, osie, układ montażu, kamery i światła renderu jak w v6; łódź i pachoły bez zmian (funkcje v6).

- **Krzyż (v6_1, x 830 y 490)**: to nie był przedmiot, tylko świecące spoiny kamiennego przyczółka kładki pomostu.
  Przyczółek v5/v6 był pusty w środku (same lica bloków `stone_course(face_only=True)` ze spoinami 0.06), więc światło
  ulicznej latarni renderu przechodziło przez pionową spoinę i spoinę warstwy: jasny „pręt z poprzeczką”. v7: pełny
  rdzeń `kamien_ciemny` (5.92 × 2.36, Z −1.6..1.9) za licami; na zbliżeniu spoiny są ciemne.
- **Żuraw**: koło na końcu wysięgnika 1.5× (r 0.93, jasne `blok_z`), wąskie policzki 0.8, żeby koło było widać; jedna
  lina do bloczka, hak J szer. 0.6 w płaszczyźnie XZ, z dna haka dwa cięgna w V do dwóch przeciwległych górnych rogów
  skrzyni 2 × 2 × 2 (żelazne okucia na rogach), bez lin bocznych i pod dnem. Wierzch skrzyni 4.4 pod głowicą, lina
  8.8 od osi słupa (7.2 za krawędzią nabrzeża).
- **Schody**: bieg 8 szer., zejście 4 (Z 4 → podest Z 0.4 → mokry stopień). Po każdej stronie jeden ciągły policzek
  0.8 (`kamien_pol` Slate `#4F5150`) z czapką `kamien_polk` `#6F706E`: płaski nad górnym podestem (Z 4.6), skos 0.4
  (= nachylenie biegu, 0.6 nad noskami), płaski nad podestem przy wodzie (Z 1.0); mokry pas Z 0..0.5 na licu.
  Słupki na policzkach u góry, latarnia na +X. Podest przy wodzie w 3 tonach `#8A8B88` / `#82837F` / `#7A7B78`
  (2 tony jaśniej od stopnic), tylko jego czoło mokre.
- **Pomost**: pokład spłowiały szary `deski_p` WoodPlanks `#867D70`, co 3–4 deska na przemian `deski_pj` `#948B7D` /
  `deski_pc` `#776E62`; pale (nad wodą), oczepy, legary, zastrzały, słup latarni i drabina ciemne `pal` Wood `#33261C`;
  ciemna belka czołowa w poprzek końca od wody (Y −8.32..−7.98, Z 0.78..1.36). Drobnica tylko w jednej grupie przy
  końcu od lądu (+X): 2 beczki, 2 skrzynie w stosie, zwój liny; usunięte wiadro, kosz z rybami, zwój na końcu od wody.

| v | model | trójkąty | siatki | obwiednia X × Y (Blender) | Z |
|---|---|---|---|---|---|
| 7 | pomost | 2000 | 20 | −4.75..4.89 × −8.62..10.90 | −2.0..7.2 |
| 7 | schody | 915 | 18 | −5.02..5.02 × −6.80..7.26 | −2.2..7.12 |
| 7 | lodz | 1542 | 16 | −2.11..2.11 × −6.23..6.92 | −0.45..2.72 |
| 7 | zuraw | 1266 | 16 | −2.75..2.85 × −9.87..5.47 | −0.04..13.47 |
| 7 | slupki | 1421 | 7 | −5.20..5.20 × −2.69..2.26 | −0.95..1.56 |

Światła v7 (lokalne Roblox x, y, z; 0 PointLight w GLB): pomost (4.29, 6.54, 7.38); schody (4.40, 6.46, −6.40);
łódź (−1.00, 2.09, 4.75); żuraw (−1.45, 2.36, −2.15).
Kolizje v7: jak v6; policzki schodów kolidują (prosty klin), zawiesie, hak, bloczek, lina i wisząca skrzynia
`CanCollide = false`.
