# Dom Alchemików v3 „Pracownia Odkryć”: wpisy dla integracji (dyrektor-tech, wątek alchemików)

Model: `v03.glb` (z `build.py`, 24 940 trójkątów, 70 siatek + pusty węzeł `AlchemyCauldron`). 1 stud = 1 jednostka.
Środek modelu (0, 0, 0) = środek domu na poziomie ulicy. **Współrzędne niżej są już w osiach GLB/Roblox (Y w górę)**,
względem tego środka: ulica leży po stronie **+Z** (front/wejście patrzy na +Z), posadzka sali i taras: y = 6.
Przy wstawianiu na działkę „apteka” (środek (-200, 6), rot 180) obróć model frontem do ulicy. Obrys z podstawą
terenu: x -35..35, z -30..30, y -1.1..43.4 (środek obwiedni ≈ (0, 21, 0): importer Roblox ustawia pivot w środku
obwiedni, więc przesuń o (0, -21, 0), żeby wrócić do środka domu na poziomie ulicy). Sam dom 26 × 20 (x ±13, z ±10).

## Części GLB (jedna siatka = jeden materiał, nazwa kończy się `__<MateriałRoblox>`)
- `alch_*`: ściany (mur pruski: tynk Plaster w 2 odcieniach, belki Wood, kamienna podmurówka Slate), wnętrze,
  taras, schody, mury oporowe, teren (`alch_trawa__Grass`, `alch_trawa_ciemna__Grass`, `alch_ziemia__Ground`,
  `alch_bruk*__Cobblestone`; można zastąpić Terrain o tej samej wysokości), skały, wieżyczka, komin, rury, ogródek.
- `dach_*` (11 siatek): dach, listwy gontu, kalenica, szczyty (trójkąty nad ścianami), poprzeczny szczyt z okrągłym
  oknem, krokwie, belki stropowe i podsufitka. **Gra chowa wszystkie `dach_*`, gdy gracz jest w środku**; ściany kończą
  się na y = 17 (oczep), więc po schowaniu widać czysty przekrój sali. Wieżyczka i komin nie są `dach_` (stoją na
  zewnątrz).
- `AlchemyCauldron_*` (9 siatek, dzieci pustego węzła `AlchemyCauldron` w środku kotła): palenisko, kocioł, wywar
  (`AlchemyCauldron_zielone__Neon`: gra może zmieniać mu kolor na kolor składników), żar, chochla.
- `ChimneyTop__Brick`: gliniana nasadka na wylocie komina (emiter dymu).
- Neon: `okna` #FFB35C (najjaśniejsze), wewnątrz `zielone` #5CCB7E, `fiolet` #9A78F0, `turkus` #44CFC2, `ogien` #FF8A3A;
  szkła okien na zewnątrz ściemnione o 40% (v3): `szyba_zielona` #3E684B, `szyba_fiolet` #564C77, `szyba_turkus` #386B67;
  w każdym oknie i każdej szybie latarni wieży 3 z 4 kwater to ciepłe `okna`, kolor tylko w jednej (jasny fiolet
  i turkus zostały we wnętrzu: butelki, kryształy, krąg).
- v3: tynk ma osobny materiał od strony sali (`tynk_wn`, `tynk_wn_stary`, o 2 tony ciemniejszy niż `tynk`); posadzka to
  nieregularne płyty różnej wielkości w 3 bliskich odcieniach (`posadzka`, `posadzka_jasna`, `posadzka_srednia`);
  mury oporowe z mniejszych ciosów (wys. 0.5–0.8, dł. 0.8–1.7).
- v2: mury oporowe, podmurówka i wieżyczka mają ciosy w 3 odcieniach (`kamien`/`kamien_jasny`/`kamien_ciemny`) na
  ciemnej zaprawie (`alch_zaprawa__Slate`), mech u stóp (`alch_mech__Grass`), smugi sadzy pod oknami; posadzka
  z mniejszym kontrastem, 4 pęknięte/osmalone płytki przy kotle (`alch_posadzka_ciemna__Slate`). Dym nie jest w modelu. Szkiełka w oknach
  to 4 kwatery na okno (mieszanka ciepłych i kolorowych). `szklo_ciemne__Glass` (butelki, inspekt): Transparency ok. 0.3.
- Siatki płaskie (płytki posadzki, bruk, inkrustacje kręgu, teren) są jednostronne, do góry.

## Kocioł Eksperymentów (`AlchemyCauldron`)
- Środek: **(0, 6, -0.2)**, palenisko r = 2.05 (4.1 × 4.1), brzeg kotła y = 9.6, lustro wywaru y = 9.3.
- Wokół mosiężny krąg w posadzce r = 2.75 (strefa interakcji / ProximityPrompt ok. 4 studów od środka).
- Bąble / para nad wywarem: (0, 9.8, -0.2); żar pod kotłem: (0, 6.4, -0.2).

## NPC (stopy na posadzce y = 6; kierunek = LookVector w osiach modelu)
| NPC | id | stopy (x, y, z) | patrzy | stanowisko |
|---|---|---|---|---|
| Ysolde (błogosławieństwa) | `alchemist` | (-10.0, 6.0, -0.6) | (1, 0, 0) do kotła | kapliczka ze słońcem i świecami za nią (ściana x = -12.2), ołtarz z runami 2.3 przed nią (x -8.45..-6.95) |
| Fabian (mikstury, eliksiry, oleje) | `alchemist_distiller` | (2.6, 6.0, -7.6) | (0, 0, 1) do kotła | stół z alembikiem 1.5 przed nim (z -6.4..-5.0), półki z butelkami za nim, destylator (9.6, -7.1), atanor (-9.4, -7.4) |
| Orvel (kamienie, przemiany) | `alchemist_transmuter` | (10.0, 6.0, 0.9) | (-1, 0, 0) do kotła | stół z kryształami 2.3 przed nim (x 6.9..8.5), półka wiecznych kamieni za nim; krąg transmutacji na posadzce (6.6, 6.0, 5.6), r = 2.6 |
Każde wolne pole 3 × 3 wokół stóp (dywan r 2.4–2.6 pod NPC). Zastępuje to tymczasowe pozycje przed apteką z
`docs/zespol/alchemia/WDROZENIE.md` (alchemist z = 22 itd.) po wstawieniu modelu.

## Droga gracza i kolizja (klockami gry)
- Ulica y = 0 dla z > 25.5. Schody 6.4 szer. (x ±3.2): bieg 1 z ulicy (z 25.5 → 21.5, 4 stopnie po 0.75) na
  spocznik y = 3 (z 21.5..19), bieg 2 (z 19 → 15) na taras y = 6. Kolizja: WedgePart na bieg, klocek na spocznik.
- Taras główny x -16..22, z -13..15, y = 6, z attyką 0.9 od ulicy; ogródek ziołowy wyżej (y = 7.5) x -28..-16,
  z -10..15, wejście 2 stopniami przy z ≈ 2..5.5. Z tyłu (z = -13) mur oporowy trzyma zbocze (teren do y ≈ 10).
- Drzwi: ściana frontowa z = 9.2..10, otwór x -2.6..2.6, y 6..13.6, skrzydła otwarte na zewnątrz (bez kolizji albo
  CanCollide false). Ściany: wnętrze x ±12.2, z ±9.2, grubość 0.8, wys. do y = 17.
- Przeszkody w sali (klocki): kocioł r 2.05, ołtarz, stół Fabiana, stół Orvela, atanor 2.6 × 1.8, destylator r 1.6,
  kadź skraplacza (10.4, -3.7) r 1.05, beczki i skrzynie w rogu x -11..-6, z 6..9, pulpit z księgą (-4.6, 5.0).

## Efekty (cząsteczki, poza modelem)
- Dym z komina: wylot `ChimneyTop` (-8.75, 36.65, -11.25), kolor wg ostatniego wywaru (zielony / fiolet / turkus).
- Para nad kotłem (0, 9.8, -0.2); dymek z alembiku (1.2, 10.4, -5.7); iskry z atanoru (-9.4, 7.3, -6.0).
- Świetliki / drobinki nad kręgiem Orvela (6.6, 6.5, 5.6).

## Światła (8 PointLight, reszta świeci samym Neonem)
1. kocioł (wywar): (0, 11.0, -0.2), #4CCB72, zasięg 16, Brightness 2 (gra może barwić jak dym)
2. kapliczka Ysolde: (-8.8, 10.0, -0.6), #FFB35C, zasięg 12
3. stół i półki Fabiana: (2.6, 11.0, -5.2), #FFB35C, zasięg 12
4. atanor + destylator: (-8.9, 7.8, -5.2), #FF8A3A, zasięg 12
5. kryształy Orvela: (7.4, 10.2, 0.9), #8A66F0, zasięg 12
6. żar pod kotłem: (0, 7.2, -0.2), #FF7A30, zasięg 8
7. oranżeria wieżyczki: (16.5, 26.0, 12.4), #FFB35C (v3: ciepła, było #36CFC0), zasięg 22
8. krąg transmutacji: (6.6, 7.5, 5.6), #36CFC0, zasięg 8
v2: latarenki przy drzwiach i na schodach, szyld z kolbą, kinkiety i świece: tylko Neon (bez PointLight).
