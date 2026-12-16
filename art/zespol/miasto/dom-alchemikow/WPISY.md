# Dom Alchemików v4 „Pracownia Odkryć”: wpisy dla integracji (dyrektor-tech, wątek alchemików)

Model: `v04.glb` (z `build.py`, 34 572 trójkątów, 79 siatek + pusty węzeł `AlchemyCauldron`). 1 stud = 1 jednostka.
Środek modelu (0, 0, 0) = środek domu na poziomie ulicy. **Współrzędne niżej są już w osiach GLB/Roblox (Y w górę)**,
względem tego środka: ulica leży po stronie **+Z** (front/wejście patrzy na +Z), posadzka sali i taras: y = 6.
Przy wstawianiu na działkę „apteka” (środek (-200, 6), rot 180) obróć model frontem do ulicy. Obrys z podstawą
terenu: x -48..46.5, z -36.5..37, y -1.0..67.8 (środek obwiedni ≈ (-0.8, 33.4, 0.3): importer Roblox ustawia pivot
w środku obwiedni, więc przesuń o (0.8, -33.4, -0.3), żeby wrócić do środka domu na poziomie ulicy).
**v4 (właściciel: „Mogłaby być większa”)**: sam dom 40 × 30 (x ±20, z ±15; było 26 × 20), dwie kondygnacje: ściany do
oczepu y = 23, linia piętra y = 17. Wieża z latarnią do y ≈ 46, szczyt hełmu y ≈ 65 (kalenica dachu y ≈ 39.7).
Działka urosła: z tarasem, ogrodem i oranżerią ok. 94 × 74 (było 70 × 60), sprawdź sąsiadów na działce „apteka”.

## Części GLB (jedna siatka = jeden materiał, nazwa kończy się `__<MateriałRoblox>`)
- v4: `dach_*` (17 siatek, 4 702 trójkątów) to dach, szczyty, krokwie, belki stropowe **i całe piętro ścian powyżej
  y = 17** (tynk, belki, słupki, okna piętra z szybami, okiennice frontu, sadza pod nimi, górna część komina atanoru).
  Gdy gra chowa `dach_*` w środku, zostaje sala z galerią i ścianami do y = 17, jak w v3. Ściany piętra mają tylko
  zewnętrzną twarz (od środka i tak są schowane).
- `ChimneyTop__Brick` (nasadka komina, emiter dymu): wylot (-15.75, 47.05, -16.25), podstawa nasadki y ≈ 45.9.
- v4: nowe części `alch_`: galeria (antresola w kształcie U: podłoga, legary, słupy z mieczami, balustrada, regały
  z księgami i butelkami), kręte schody, stół roboczy, globus, oranżeria ze szklanym łącznikiem, cysterna z pompą
  (`alch_woda__Glass` #17585F), zbiornik deszczówki. Nowy kamień `alch_kamien_bciemny__Slate` #4A4845 (najciemniejsze
  ciosy murów frontu).
- v4: mury oporowe od ulicy (front tarasu, front ogródka, boki spocznika) o 1–2 tony ciemniejsze: ciosy głównie
  `kamien_ciemny` #5E5C59 i `kamien` #8E8C88 (bez jasnego), czapy z `kamien`, w dolnych rzędach sadza, mech i
  `kamien_bciemny`, więcej kęp mchu. Pozostałe mury oporowe mają większe ciosy (budżet).
- v4: krąg Orvela bez gwiazdy/heksagramu: trzy pierścienie (r 1.1, 1.8, 2.6) z runami (krótkie kreski) między nimi.

- `alch_*`: ściany (mur pruski: tynk Plaster w 2 odcieniach, belki Wood, kamienna podmurówka Slate), wnętrze,
  taras, schody, mury oporowe, teren (`alch_trawa__Grass`, `alch_trawa_ciemna__Grass`, `alch_ziemia__Ground`,
  `alch_bruk*__Cobblestone`; można zastąpić Terrain o tej samej wysokości), skały, wieżyczka, komin, rury, ogródek.
- `dach_*`: dach, listwy gontu, kalenica, szczyty (trójkąty nad ścianami), poprzeczny szczyt z okrągłym oknem,
  krokwie, belki stropowe, a od v4 także piętro ścian (wyżej). **Gra chowa wszystkie `dach_*`, gdy gracz jest
  w środku**; widoczne ściany kończą się na y = 17. Wieża i komin nie są `dach_` (stoją na zewnątrz).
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

## Kocioł Eksperymentów (`AlchemyCauldron`, v4: 6 × 6)
- Środek: **(0, 6, -0.2)**, palenisko r = 3.0 (6.0 × 6.0), brzeg kotła y = 10.3, lustro wywaru y = 10.0
  (geometria v3 przeskalowana ×1.46 w poziomie i ×1.2 w pionie wokół środka paleniska; pusty węzeł bez skali).
- Wokół mosiężny krąg w posadzce r = 4.0 (strefa interakcji / ProximityPrompt ok. 5.5 studa od środka).
- Bąble / para nad wywarem: (0, 10.4, -0.2); żar pod kotłem: (0, 6.4, -0.2).

## NPC (stopy na posadzce y = 6; kierunek = LookVector w osiach modelu)
| NPC | id | stopy (x, y, z) | patrzy | stanowisko |
|---|---|---|---|---|
| Ysolde (błogosławieństwa) | `alchemist` | (-17.0, 6.0, -0.6) | (1, 0, 0) do kotła | kapliczka ze słońcem i świecami za nią (ściana x = -19.2), ołtarz z runami 2.3 przed nią (x -15.45..-13.95) |
| Fabian (mikstury, eliksiry, oleje) | `alchemist_distiller` | (2.6, 6.0, -12.6) | (0, 0, 1) do kotła | pod galerią (sufit y = 13.8); stół z alembikiem 1.5 przed nim (z -11.4..-10.0), półki z butelkami za nim, destylator (16.6, -7.1), atanor (-16.4, -12.4) |
| Orvel (kamienie, przemiany) | `alchemist_transmuter` | (17.0, 6.0, 0.9) | (-1, 0, 0) do kotła | stół z kryształami 2.3 przed nim (x 13.9..15.5), półka wiecznych kamieni za nim; krąg runiczny na posadzce (12.6, 6.0, 7.4), r = 2.6 |
Każde wolne pole 3 × 3 wokół stóp (dywan r 2.4–2.6 pod NPC). Zastępuje to tymczasowe pozycje przed apteką z
`docs/zespol/alchemia/WDROZENIE.md` (alchemist z = 22 itd.) po wstawieniu modelu.

## Droga gracza i kolizja (klockami gry)
- Ulica y = 0 dla z > 32.5. Schody 8.8 szer. (x ±4.4): bieg 1 z ulicy (z 32.5 → 28.5, 4 stopnie po 0.75) na
  spocznik y = 3 (z 28.5..26), bieg 2 (z 26 → 22) na taras y = 6. Kolizja: WedgePart na bieg, klocek na spocznik.
- Taras / dziedziniec x -24..40, z -20..22, y = 6, z attyką 0.9 od ulicy; ogródek ziołowy wyżej (y = 7.5) x -40..-24,
  z -15..22, wejście 2 stopniami przy z ≈ 2..5.5. Z tyłu (z = -20) mur oporowy trzyma zbocze.
- Drzwi: ściana frontowa z = 14.2..15, otwór x -3.2..3.2, y 6..14.6, skrzydła otwarte na zewnątrz (bez kolizji albo
  CanCollide false). Ściany: wnętrze x ±19.2, z ±14.2, grubość 0.8, wys. do y = 17 (wyżej `dach_`).
- Galeria (podłoga y = 14.2, spód y = 13.4): pas przy tylnej ścianie z -14.2..-11.0 (x ±19.2) i dwa boczne x ±(16.2..19.2),
  z -11.0..-5.0; balustrada 1.35. Kręte schody: środek (10.5, -9.0), r = 2.0, 12 stopni po 0.68, ostatni stopień
  wchodzi na galerię od strony z = -11 (przerwa w balustradzie x 9.5..11.6). Słupy galerii 0.5 × 0.5 przy z = -10.85
  (x -12, -6.5, 7.6, 13) i przy x = ±16.4 (z -5, -10.85).
- Przeszkody w sali (klocki): kocioł r 3.0, ołtarz, stół Fabiana, stół Orvela, atanor 2.6 × 2.6, destylator r 1.6,
  kadź skraplacza (17.4, -3.7) r 1.05, kręte schody r 2.0, globus (6.5, -6.0) r 0.8, stół roboczy x 7..15, z 11.8..13.4,
  pulpit z księgą (-7.0, 7.5), beczki i skrzynie w rogu x -19..-12, z 9..14.
- Oranżeria (bez wejścia do środka; kolizja jednym klockiem): x 26..37, z -15..1, y 6..18; łącznik x 20..26, z -8.6..-5.

## Efekty (cząsteczki, poza modelem)
- Dym z komina: wylot `ChimneyTop` (-15.75, 47.05, -16.25), kolor wg ostatniego wywaru (zielony / fiolet / turkus).
- Para nad kotłem (0, 10.4, -0.2); dymek z alembiku (1.2, 10.4, -10.7); iskry z atanoru (-16.4, 7.3, -11.0).
- Świetliki / drobinki nad kręgiem Orvela (12.6, 6.5, 7.4).

## Światła (8 PointLight, reszta świeci samym Neonem)
1. kocioł (wywar): (0, 12.5, -0.2), #4CCB72, zasięg 20, Brightness 2 (gra może barwić jak dym)
2. kapliczka Ysolde: (-15.8, 10.0, -0.6), #FFB35C, zasięg 14
3. stół i półki Fabiana: (2.6, 11.0, -10.2), #FFB35C, zasięg 14
4. atanor: (-15.9, 7.8, -10.2), #FF8A3A, zasięg 12
5. kryształy Orvela: (14.4, 10.2, 0.9), #8A66F0, zasięg 12
6. żar pod kotłem: (0, 7.4, -0.2), #FF7A30, zasięg 10
7. latarnia wieży: (24.2, 41.9, 17.4), #FFB35C, zasięg 26
8. krąg runiczny: (12.6, 7.5, 7.4), #36CFC0, zasięg 8
Latarenki przy drzwiach i na schodach, szyld z kolbą, kinkiety, świece, lampka na galerii, oranżeria: tylko Neon.
