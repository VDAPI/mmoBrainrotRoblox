# miasto.lecznica v03: wpisy dla integracji (dyrektor-tech, teren-kompozytor, programista NPC)

- **v03** (poprawki krytyka): GLB `v03.glb`, 60 siatek, **19 997 trójkątów** (limit 20 000), nadal 6 PointLight
  (te same pozycje i barwy). Korona lipy: 9 dużych mas liści (`lipa__SmoothPlastic` #8FA39A,
  `lipa_jasna__SmoothPlastic` #B8C4BE, każda z mniejszym garbem w drugim odcieniu), środki ok. z 23–31, rozpiętość
  ok. x −14..14, y −12..15 (współrzędne działki), spód ≥ 0.6 nad dachem; CanCollide = false; `lipa_blask__Neon` bez zmian (25 liści).
  Nowa siatka `deski_plamy__WoodPlanks` (#382A20: ciemne plamy na podłodze wiaty i sadza wokół ogniska kotła,
  płaskie, CanCollide = false); pod deskami ciemny spód w `sadza__Slate` (szpary). Łóżka: wezgłowie do ok. YARD + 2.8
  (kolizja bloku łóżka 2.4 × 6.2 × 2.8), skrzynia zniknęła, w jej miejscu taboret z miską (walec r 0.7, wys. 1.9,
  w (11.9, 5.3)). Z tylnej krokwi wiaty zniknęły pęki ziół.

## (v02) miasto.lecznica v02: wpisy dla integracji (dyrektor-tech, teren-kompozytor, programista NPC)

- **v02** (poprawki krytyka): GLB `v02.glb`, 59 siatek, **19 932 trójkątów** (limit 20 000), nadal 6 PointLight
  (te same pozycje; światło 4 lipy bez zmian). Nowe siatki: `okna_mieta__Neon` (#BFF5DA: 1 kwatera na 4 w obu oknach
  parteru od frontu, x −17 i −12.5), `wiazanie__Fabric` (wiązania pęków ziół), `deski__WoodPlanks`,
  `deski_jasne__WoodPlanks`, `deski_ciemne__WoodPlanks` (podłoga pod wiatą, top ≈ YARD + 0.1). Znikła `lipa_cien__SmoothPlastic`;
  `lipa_jasna` = #B8C4BE, `lipa` = #8FA39A (30 płaskich kęp w koronie, CanCollide = false), `lipa_blask__Neon` = 25 małych
  liści. Korona v02: kępy na z ≈ 17–31, nad dachem domu zawsze ≥ 1.6 nad połacią.
- GLB `v01.glb` (stan v01, dalej aktualny poza zmianami wyżej): 55 siatek, każda nazwana `<nazwa>__<MateriałRoblox>` = jedna MeshPart z jednym materiałem i kolorem.
  Budżet: **19 833 trójkątów** (limit 20 000), bez wnętrza (drzwi otwarte na ciemną sień `sien__SmoothPlastic`).
  GLB bez świateł.
- Osie: eksport glTF zamienia Blender (x, y, z) na (x, z, −y). Pozycje niżej są w układzie Blendera (1 = 1 stud, Z w górę);
  w GLB: (x, z, −y). **Front (ulica, schody, Mirela) leży w Blenderze po stronie −Y, w GLB po stronie +Z.** Przy wstawianiu
  obrócić model tak, żeby +Z GLB patrzyło na Zaułek Zielarzy.
- Działka 60 × 60 z terenem (x −30..30, y −30..30, z −9.0..36.4). Poziomy: górny taras (dom, studnia, lipa) z = 0,
  podwórze pod wiatą z = −1.4 (3 stopnie w dół przy x = 2, y −6.2..−3.0), ulica przed schodami z ≈ −7.3
  (stopa schodów y = −17.2, schody 8 stopni x 10..14). Za domem wzgórze do z ≈ +7 przy murze y = 22.
  Propozycja z planu: środek działki w (−120, −20) świata, taras na y 4 świata (wtedy ulica ok. −3.3; dopasować
  w generatorze `miasto.uklad`, krawędź terenu modelu ma się zejść z terenem miasta).
- Dom: parter x −20..−2, y 4..18 (ściany do z 9), piętro z jetty do z 17, dach 53° z kalenicą z ≈ 28.8, komin na
  zachodnim szczycie do z ≈ 33. Lipa: pień w (−0.4, 1.0), przechodzi przez otwór w daszku podcienia, korona
  (środek ok. (0, 3.5, 27), promień ok. 11, szczyt z ≈ 36) nad wschodnią częścią dachu i podwórzem.
- **NPC Lekarka Mirela: stopy w (−5.0, 2.9, 0.0)** (Blender; GLB (−5.0, 0.0, −2.9)), w progu otwartych drzwi pod
  podcieniem i koroną lipy, **patrzy w −Y Blendera** (w GLB +Z: na ulicę / schody z podwórza). Drzwi 3.6 × 6.4
  (x −6.8..−3.2, lico ściany y = 4). Wolne miejsce przed nią: y 0..4 do słupów podcienia (słupy w x −10.5, −7.8, 2.3, y 0),
  pień lipy 4.6 studa na wschód.
- Światła (≤ 6, LightBudget; v01 używa **6**), pozycje w Blenderze (x, y, z):
  1. latarnia przy drzwiach (−8.0, 2.8, 5.0): 255,186,110, zasięg 14, Brightness 1.8;
  2. ogień pod kotłem (7.8, −4.2, −0.3): 255,150,80, zasięg 14, Brightness 2.0 (migotanie ±15%);
  3. latarnia pod wiatą (11.8, 9.5, 4.4): 255,186,110, zasięg 16, Brightness 1.8;
  4. **lipa, miętowe** (0.0, 2.5, 19.5): 191,245,218 (#BFF5DA), zasięg 18, Brightness 0.8 (słabsze od ciepłych);
  5. latarnie u stóp schodów z ulicy (12.0, −17.8, −2.3): jedno światło na dwie, 255,186,110, zasięg 16, Brightness 2;
  6. latarnia chorągwi (20.8, −9.1, 9.5): 255,186,110, zasięg 12, Brightness 1.5 (oświetla znak od ulicy).
  Okna, latarnia przy studni i reszta latarni: tylko Neon.
- Neon: okna i latarnie #FFB35C, żar #FF7A30, jądro ognia #FFD08A (mały stożek), 14 małych kęp liści w koronie
  `lipa_blask__Neon` #BFF5DA (akcent; jeśli w grze świecą mocniej niż okna, zmienić na Glass albo SmoothPlastic
  w tym samym kolorze). Nic w ogniu nie jest białe.
- Efekty (robi gra, ≤ 30 klocków): para nad kotłem (ParticleEmitter w (7.4, −2.2, 1.3), biało-szara, wolna),
  dym z komina (ok. (−21.7, 11.0, 33.0)), opcjonalnie pojedyncze srebrne liście spadające z korony (ParticleEmitter
  na obszarze ok. 18 × 16 na z ≈ 22, Rate niski, kolor #E0E7E4).
- Kolizja z klocków gry (nie z siatki): taras (płyta x −24..2, y −10..22, top 0), podwórze (top −1.4), mury
  oporowe po obwodzie (wys. zgodnie z modelem, parapet 0.9), mur działowy x = 2 z przejściem y −6.2..−3.0 i 3 stopniami,
  schody z ulicy jako rampa 4 × 7.2, dom (blok 18 × 14 × 17 + dach), pień lipy (walec r 1.5, wys. 15), studnia
  (walec r 2.2, wys. 2.6), kocioł z trójnogiem (walec r 2.2), 3 łóżka (bloki 2.4 × 6.2 × 1.9, CanCollide można
  zostawić), regał (x 6..17.6, y 13.3..14.2), słupy wiaty i podcienia (0.6 × 0.6). Korona lipy, płótno wiaty, pęki ziół:
  CanCollide = false.
- Znak lecznic: chorągiew 3.6 × 6.8 (#1E2A44) z otwartą dłonią (#D8CFB8) i srebrnym liściem (#C3CBD0) na słupie
  przy górze schodów (słup (15.4, −9.1), ramię do x 21.2 na z 10.8), emblemat po obu stronach. Bez czerwonego krzyża.
- Rendery (`build.py render N`, 1..3) używają dokładnie tych 6 świateł (`GAME_LIGHTS`) + słońca/nieba; ujęcie 3 dodaje
  jedno słabe, szerokie światło pod płótnem w miejsce `Lighting.Ambient`. Postać 5.5 w progu na renderach to tylko
  zastępstwo Mireli (nie ma jej w GLB). `CAM="x,y,z,tx,ty,tz,lens"` = podgląd kontrolny.
