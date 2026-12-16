# miasto.swiatynia: wpisy dla integracji (dyrektor-tech, teren-kompozytor `miasto.uklad`, operator-studio)

Nowa świątynia miasta od zera: **Katedra Świtu** (wariant A, wersja do gry: `v02.glb`). Wariant B (rotunda z kopułą,
`v01B.glb`) zostaje jako alternatywa do porównania, nie do importu. Skrypt: `build.py --variant A|B`.

## Działka i ustawienie
- Osie: Blender (x, y, z) → GLB (x, z, −y). **Front (schody, ulica) w Blenderze po stronie −Y, w GLB po stronie +Z.**
  Obrócić model tak, żeby +Z GLB patrzyło na Plac Czterech Ścieżek / ulicę, z której gracz podchodzi (dziś special
  `swiatynia` ma rot 180 → front na +Z świata; sprawdzić w generatorze).
- **Działka większa niż dzisiejsza (34 × 60):** model z terenem zajmuje x −36..36, y −62..54 (72 × 116 studów).
  Sama budowla: x −19.5..19.5, y −14.5..43 (39 × 57,5), wysokość do z = 84,5 (krzyżyk-słońce na hełmach wież).
  Środek budowli ok. (0, 14). Propozycja: środek działki w (−110, −176) jak dziś, ale wtedy schody (stopa y = −51,4)
  wchodzą ok. 25 studów dalej w stronę placu; `miasto.uklad` musi przesunąć sąsiadów (gildia (−172, −122), Plac Czterech
  Ścieżek (−64, −132)) albo przesunąć świątynię głębiej na skarpę. Ogród Świtu (kapłani, (−104, −230)) zostaje osobnym
  miejscem za katedrą (apsyda kończy się na y = 43 działki).
- Poziomy: ulica u stóp schodów z = 0; podest schodów z = 4,5 (y −39,7..−35,7); dziedziniec z = 9 (COURT,
  y −24..−2); posadzka kościoła z = 10 (FLOOR, 2 stopnie przy portalu). Za katedrą teren wznosi się do z ≈ 12,
  boki działki opadają (skarpa z murem oporowym na y = −24 i x = ±31). Krawędź terenu modelu ma się zejść z terenem miasta.

## Siatki (GLB `v02.glb`, 40 siatek, 59 104 trójkątów)
- Każda siatka `swiatynia_<część>__<MateriałRoblox>` = jedna MeshPart, jeden materiał i kolor.
- **Dach znikający w środku (`dach_*`):** `dach_lupek__Slate` (nawa, nawy boczne, apsyda), `dach_listwa__Slate`
  (listwy, kalenica, żebra apsydy), `dach_zloto__Metal` (grzebień kalenicy, słońce sygnaturki),
  `dach_miedz__Metal` / `dach_miedz_ciemna__Metal` (sygnaturka na kalenicy). Wieże i ich hełmy NIE są `dach_*`
  (nie wiszą nad wnętrzem).
- Neon: `szklo_zloto__Neon` #FFB35C i `szklo_blekit__Neon` #5C86D6 (witraże: dolna część ciepła, ostrołuk chłodny;
  rozeta: złote promienie na błękicie), `zloto_swiatlo__Neon` #FFC46A (środki słońc), `plomien__Neon` #FFB35C,
  `zar__Neon` #FF7A30, `rdzen__Neon` #FFD08A (ogień w koszach: nic białego). Jeśli w grze witraże świecą mocniej niż
  okna domów, zmienić `szklo_blekit` na Glass w tym samym kolorze.
- **Smugi światła** `swiatynia_smuga__Neon` (#FFD9A0, 13 sztuk: rozeta + okna nawy głównej): w grze Transparency 0.88,
  CanCollide = false, CastShadow = false. Jeśli wyglądają jak szkło, usunąć (to tylko efekt).
- Kolizja z klocków gry (nie z siatki): teren działki, dziedziniec (top 9), schody jako 2 rampy 16 × 11,7 + podest,
  murki schodów, mur oporowy, posadzka (top 10), ściany naw (x ±11..12,2; y −6..30; do z 21), kolumny (walce r 0,9
  w x ±6,1, y 0/6/12/18/24), ściany apsydy, fasada z otworem drzwi 6 × 11,8 (x −3..3), wieże (bloki 8 × 8 × 43),
  ławki (bloki), ołtarz (podest 13 × 9 schodkowy, stół 5,6 × 2,4). Dachy, sygnaturka, hełmy, smugi, chorągwie,
  żyrandole, świece: CanCollide = false.

## Wnętrze (przechodnie, drzwi otwarte do środka)
- Portal y = −7,6 (lico fasady), otwór x −3..3, z 10..21,8. Nawa x −5,6..5,6 do z 36, nawy boczne x ±6,6..11 do z 21,
  apsyda (pół-dziesięciokąt r 11) od y = 30. Ołtarz: podest środek (0, 31,6), stół (0, 32,5); **wielki złoty dysk
  słońca** środek (0, 37,4, 20,4), r 4 + promienie do r ≈ 6,6, twarzą w −Y.
- Trójkąty wnętrza (sekcje `in_*`): **9 804** (limit 25 000).
- Proponowane miejsce NPC (jeśli kapłan/kronikarz ma stać w katedrze): Brat Anzelm przy pulpicie w nawie bocznej
  (−8,5, 26, 10), patrzy w +X; ołtarz zostaje wolny.

## Światła (PointLight; pozycje w Blenderze (x, y, z), w GLB (x, z, −y))
Wnętrze, 8 (limit 8):
1. dysk słońca (0, 35.6, 19.0): 255,190,110, zasięg 24, Brightness 2.2;
2. świece ołtarza (0, 32.2, 16.2): 255,170,90, 14, 1.5 (migotanie ±10%);
3. żyrandol 1 (0, 6.0, 24.2): 255,180,100, 22, 1.6;
4. żyrandol 2 (0, 17.5, 24.2): 255,180,100, 22, 1.6;
5. świeczniki lewej nawy (−9.4, 12.0, 13.0): 255,170,90, 16, 1.4;
6. świeczniki prawej nawy (9.4, 12.0, 13.0): 255,170,90, 16, 1.4;
7. wejście (0, −3.5, 16.0): 255,186,110, 16, 1.2;
8. chłodne światło rozety (0, −3.0, 30.0): 150,175,230, 26, 0.8.
Na zewnątrz, 5: kosze ognia na szczycie schodów (±8.7, −24.6, 13.4) 255,150,80 / 22 / 2.0; latarnie podestu (jedno
na obie) (0, −36.0, 9.0) 255,186,110 / 20 / 1.6; portal (0, −10.6, 16.0) 255,186,110 / 18 / 1.8; poświata rozety
(0, −11.6, 31.6) 255,190,120 / 18 / 1.0. Reszta latarni, okna i słońca: tylko Neon.

## Efekty (robi gra)
- Iskry/żar nad dwoma koszami ognia (ParticleEmitter, pomarańczowe, bez dymu-kul); opcjonalnie powolne drobinki
  kurzu w smugach światła (Rate niski, #FFD9A0).
- Dzwony: dźwięk z dzwonnic wież (x ±15, y −10, z ≈ 46) co pełną godzinę gry (dzwiekowiec).

## Wersje
- v01A / v01B: dwa pomysły bryły (A katedra gotycka, B rotunda z kopułą i dzwonnicą). v01A wygenerowało wcześniejsze
  wydanie skryptu (bez fug i zacieków z v02); v01B powtarza się 1:1 z `--variant B`.
- v02 = A po samokrytyce: bloki kamienia w 2 tonach i ciemne fugi na fasadzie, wieżach, apsydzie i ścianach naw,
  zacieki sadzy pod oknami, ciemniejsza podmurówka w środku, smugi światła bez krzyżowania się w nawie.
