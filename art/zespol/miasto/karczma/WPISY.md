# miasto.karczma v02: wpisy dla integracji (dyrektor-tech)

- GLB `v02.glb`: 61 siatek, każda nazwana `<nazwa>__<MateriałRoblox>` = jedna MeshPart z jednym materiałem i kolorem.
  Budżet: 23 705 trójkątów (limit Producenta dla v2: ≤ 24 000), wnętrze i zewnętrze razem; GLB bez świateł.
- **Osie (poprawka do v01)**: eksport glTF zamienia Blender (x, y, z) na (x, z, −y). Wejście (Blender −Y) leży w GLB
  po stronie **+Z** (v01 pisało „−Z”, to był błąd opisu; geometria się nie zmieniła). Pozycje niżej są w układzie
  Blendera (1 = 1 stud, Z w górę); w GLB: (x, z, −y).
- **Siatki `dach_*` (chowane, gdy gracz jest w środku)**: dach, gont, listwy, okap, belki dachu i stropu, szczyty,
  strop nad salą (z = 18), lukarny, a od v02 także **całe piętro powyżej stropu parteru (z > 10)**: ściany piętra
  (`dach_szczyt__Plaster` od zewnątrz, `dach_tynk_sala__Plaster` od środka), ich szkielet (`dach_belki__Wood`), okna,
  okiennice, skrzynki z kwiatami (`dach_kwiaty*`, `dach_liscie*`, `dach_meble__Wood`), dwie latarnie ścienne piętra
  (`dach_metal`, `dach_swiatlo__Neon`) i plama brudu na wschodnim piętrze. Zostają (nie `dach_`): antresola z balustradą,
  kandelabry, belki wiązarów na z ≈ 9.6, wysunięte belki stropu parteru (z 9.05–10.35) i komin.
  Gra powinna chować prefiks `dach_` (wszystkie siatki zaczynające się od `dach_`), nie listę nazw.
- Wymiary i układ bez zmian względem v01: dom 28 × 21 (parter), piętro 29.6 × 22.6, dach 50°, kalenica z ≈ 31.0,
  komin (nowy, smuklejszy trzon 2.4 × 3.2) do z ≈ 36.6 + kominki 1.2. Model z terenem 54 × 51 (x −27..27,
  y −27..24), z −8.0..37.8. Podłoga sali z = 0, taras z = −0.2, ulica z ≈ −7.2 (przed schodami y ≈ −23).
- Drzwi: otwór 3.6 × 6.4 (środek x = 0, y = −7.5), skrzydła otwarte do środka. Sala 26 × 19, antresola z = 10.6
  (y 6.5..12.5), schody wzdłuż zachodniej ściany (x −13..−10.5, y −5.5..6.5).
- **Nowe przy wejściu (v02)**: słup szyldu na murku tarasu (−4.5, −13.65, podstawa z ≈ 1.0, słup do z 11.1, kamienny
  smok na szczycie), ramię nad schodami na z = 10.2 do x = 2.4, szyld 3.2 × 2.1 (x −1.8..1.4, z 7.35..9.45, płaszczyzna
  XZ, czytelny z ulicy i z tarasu), latarnia na końcu ramienia (2.25, −13.65, z 8.1–9.05). Prześwit nad schodami
  ≥ 7 studów. Beczki i kufle: (−3.7, −8.7) i (−5.0, −10.1) stojące, (3.9, −8.8) beczka-stolik wys. 3.0, beczka leżąca
  na kozłach (5.4, −10.5).
- Kolizja z klocków gry (nie z siatki), jak w v01: podłoga, 4 ściany parteru (grubość 1, wys. 10, otwory drzwi i okien
  zamknięte), ściany piętra (zostają w kolizji, choć siatka się chowa), antresola (płyta 26 × 6 na z 10.2–10.6
  + balustrada 3.3), schody jako rampa 2.5 × 12, lada (7.2 × 1.6 × 3.6), kominek (blok 2.6 × 9 × 5.7 przy x 11..13.4,
  y −3..6), taras i schody frontowe (10 stopni po 0.68), mury oporowe. Nowe: słup szyldu (1.5 × 1.5 × 10.5 w
  (−4.5, −13.65)) i 3 stojące beczki przy drzwiach (walce r 0.9). Meble poza ladą i sceną mogą mieć CanCollide = false.
  Uwaga: w ścianie wschodniej jest teraz prawdziwy otwór paleniska (y −1..4, z do 4.6), ale za nim stoi komin, więc
  klocek kolizji kominka z v01 wystarcza.
- **NPC karczmarz Wacław**: stopy w (−6.4, 6.4, 0) (Blender; GLB (−6.4, 0, −6.4)), stoi za szynkwasem (lada y 3.8..5.5,
  x −10..−2.8), patrzy w **−Y Blendera** (w stronę lady i drzwi; w GLB +Z). Wolne miejsce za ladą: y 5.5..6.4 do słupów
  antresoli (x −10.4 i −2.4), dalej beczki i kredens. Bard bez zmian: scena (10.5, 10.6, 1.0), twarzą do −Y.
- Światła (≤ 8, LightBudget; v02 używa **7**), PointLight 255,186,110, pozycje w Blenderze (x, y, z):
  1. kominek (10.0, 1.5, 2.6): kolor 255,150,80, zasięg 20, Brightness 2.5 (v01: 3; przeniesione 0.8 dalej od paleniska,
     żeby nie bieliło cegieł);
  2. kandelabr zachodni (−3.5, −1.6, 7.5): zasięg 18;
  3. kandelabr wschodni (3.5, 1.4, 7.5): zasięg 18;
  4. lada (−6.4, 4.1, 5.0): zasięg 12;
  5. latarnie przy drzwiach (0, −8.7, 5.4): jedno światło na obie, zasięg 16;
  6. latarnie u stóp schodów (0, −22.5, −0.9): zasięg 16;
  7. **nowe: latarnia szyldu** (2.25, −14.45, 8.5): zasięg 14, Brightness 2 (oświetla szyld od ulicy).
  Świece, okna, scena barda i latarnie wewnątrz: tylko Neon.
- Neon (v02): okna i latarnie #FFB35C, żar paleniska `zar__Neon` #FF7A30, jądro ognia `ogien__Neon` #FFD08A (mały stożek).
  Nic w ogniu nie jest białe.
- Animacja (opcjonalnie, ≤ 30 klocków efektów): ogień w kominku (Fire/ParticleEmitter w (13.35, 1.5, 0.6)), migotanie
  Brightness światła 1 (±15%) i 7 (±8%), dym z komina (ParticleEmitter w (16.0, 2.6, 37.4), robi go gra; model nie ma
  kul dymu).
- Rendery (`build.py render N`) używają dokładnie tych 7 świateł (`GAME_LIGHTS`) + słońca/wypełnienia nieba; w ujęciach
  wnętrza jedno słabe, szerokie światło zastępuje `Lighting.Ambient`. Ujęcie 4 = kamera gry z ukrytymi `dach_*`
  (sala i antresola widoczne z góry, ściany piętra schowane). `CAM="x,y,z,tx,ty,tz,lens"` = podgląd kontrolny.
