# miasto.domy-rzemieslnikow (R10): wpisy dla integracji (dyrektor-tech)

Zestaw dwóch domów rzemieślników do slotów `house:cottage:*` i `house:craft:*` (`Data/Kit`), w dwóch wersjach do
wyboru: **v1** (`v1.glb`) i **v2** (`v2.glb`). Jedno źródło: `build.py v1|v2 [render 1 2 3] [karta]` (bpy 5.3,
rendery Cycles CPU, bo Eevee w chmurze nie ma GPU/EGL).

## Wspólne
- Każdy GLB ma dwa węzły-rodzice: `city_cottage_02` (przesunięty o x −11) i `city_workshop_02` (x +5). Przesunięcie
  jest tylko w węźle rodzica; siatki dzieci są w układzie domu: środek podstawy, z = 0 = grunt / próg (próg drzwi
  z ≈ 0.35–0.4 na kamiennym stopniu), podmurówka schodzi do z −0.5 (na nierówny teren). Przy imporcie wyzeruj
  pozycję rodzica albo bierz dzieci względem niego.
- Osie: Blender (x, y, z) → GLB (x, z, −y). Front (ulica, drzwi) = Blender −Y = GLB **+Z**. Uwaga: stare domy
  Quaternius (`city_*_01`) mają front −Z, więc przy podmianie w `Data/Kit` może być potrzebny obrót 180° (`turn`).
- 1 jednostka = 1 stud, kondygnacja ≈ 6 studów (zgodnie ze slotami briefu R10: cottage w 4 × d 6 → 8 × 12,
  craft w 8 × d 8 → 16 × 16). Gra skaluje `fit = "width"` do najdłuższego boku poziomego, wymiary niżej.
- Siatki `<cot|ws>_<część>__<MateriałRoblox>`, jedna barwa na siatkę, bez tekstur, 0 świateł (okna i latarnie tylko
  Neon `okna__Neon` #FFB35C). Dachówka `ClayRoofTiles` #8E4A35 / #6F3B2C, gont `RoofShingles` #5A4335 / #463A33
  (z palety `Logic/TownGen/Palette`), reszta z `docs/wyglad/STYL.md`.
- Bez krzyży: okna mają tylko pionowe szczebliny, belki muru pruskiego bez skrzyżowania na środku ściany, zastrzały
  pojedyncze (brak X). Szyld: deska z toporem ciesielskim (ukośny trzonek, bez jelca).
- Domy nie są do wchodzenia: drzwi i brama zamknięte, bryła jest zamknięta (brak ścian w środku). Kolizja w grze:
  wystarczy prostopadłościan bryły + słupy daszków; rekwizyty (ławka, beczki, koło, kozioł) mogą być CanCollide=false.

## v1: mur pruski
- **city_cottage_02**: 1 918 trójkątów (limit 3 000), 14 siatek (limit 14). Bounds x −4.05..4.03, y −6.0..6.05,
  z −0.5..11.7 (≈ 8.1 × 12.05 × 12.2 nad gruntem). Bryła 6.35 × 7.6 (x −3.4..2.95, y −3.0..4.6), ściany do z 5,
  strzecha 50° grubości 0.95 z zapadniętą kalenicą, wałek kalenicy z kołkami, zawinięte okapy i krawędzie szczytów,
  2 stopnie warstw, mech; facjata z oświetlonym okienkiem nad drzwiami. Front: ławka, drzwi (próg z 0.4), latarenka,
  okno nad stosem drewna pod okapem (polana czołami do ulicy). Bok +x: szczyt z okienkiem poddasza, płotek sztachetowy
  z grządką (kapusta, kwiaty) x 3.1..3.95, y −5.85..3.4. Komin kamienny na tylnej połaci.
- **city_workshop_02**: 2 658 trójkątów, 14 siatek. Bounds x −8.31..8.31, y −8.24..8.27, z −0.5..14.5.
  Hala 15.2 × 10.2 (x ±7.6, y −2.4..7.8), szczytem do ulicy, ściany do z 5.8, dach 42° z czerwonej dachówki
  z listwami, mchem i deskami wiatrowymi. Brama na deskach x −6.6..−0.8 (5.8 × 5.0, dwa skrzydła z zastrzałami Z,
  okucia), drzwi strychu, okienko w szczycie, belka wciągarki z bloczkiem. Daszek stanowiska (dachówka) x −0.2..8,
  y −2.4..−7.8 na dwóch słupach z mieczami; pod nim stół z imadłem, kozioł z deską i piłą, 3 beczki, deski oparte
  o ścianę, koło od wozu, wisząca latarenka (Neon). Szyld z toporem na wysięgniku z lewego narożnika (x −7.25,
  z 6.55, wystaje 2.6 w −Y). Komin x 4.3, y 5.2 do z ≈ 14.5.

## v2: kamień polny i drewno, gont z mchem
- **city_cottage_02**: 2 100 trójkątów, 14 siatek. Bounds x −4.17..4.04, y −5.89..6.19, z −0.5..11.05.
  Bryła 5.8 × 8.4 (x ±2.9, y −2.8..5.6): kamień polny do z 2.6 (ciemne tło + wystające kamienie), wyżej deski
  z listwami, szczyt do ulicy, gont 56° z mchem; lewa połać zjeżdża nisko (do z ≈ 3.1) na 3 słupach i kryje stos
  drewna (czoła polan w −X). Front: drzwi z kamiennym nadprożem, ławka, latarenka, okno, okno poddasza
  z okiennicami. Grządka z płotem plecionym w prawym przednim narożniku (x 1.2..3.95, y −5.8..−1.2). Komin na
  kalenicy z tyłu.
- **city_workshop_02**: 2 992 trójkąty, 14 siatek. Bounds x −8.27..8.45, y −7.5..8.02, z −0.5..12.8.
  Hala 8.6 × 8.6 (x −7.2..1.4, y −1.2..7.4), okapem do ulicy, kamień do z 3 i deski do z 6, gont 50° z mchem,
  facjata wciągarki z drzwiami strychu nad bramą. Brama x −5.6..−0.6 w łuku z klińców (większy zwornik), kamienne
  węgary. Zewnętrzny komin kamienny na lewym szczycie (x −8.2..−7.2). Szopa-dobudówka x 1.4..8, y −5.3..7.4
  (pulpitowy dach gontowy na słupach): z przodu otwarte stanowisko (stół z imadłem, kozioł z piłą, 3 beczki, deski,
  wisząca latarenka), z tyłu obite deskami składowisko polan czołami do ulicy. Koło od wozu przy bramie, szyld
  z toporem na wysięgniku ze słupa szopy (x 1.7, y −5.1, z 4.7).

## Budżet (zmierzone vs brief R10)
| wersja | dom | trójkąty (≤ 3000) | siatki (≤ 14) | PointLight (0) |
|---|---|---|---|---|
| v1 | city_cottage_02 | 1 918 | 14 | 0 |
| v1 | city_workshop_02 | 2 658 | 14 | 0 |
| v2 | city_cottage_02 | 2 100 | 14 | 0 |
| v2 | city_workshop_02 | 2 992 | 14 | 0 |

## Rendery
`v1_1..3.png`, `v1_karta.jpg`, `v2_1..3.png`, `v2_karta.jpg` (1 = 3/4 z przodu z oczu gracza, 2 = tył / bok,
3 = z góry jak kamera gry). Kopie w `/mnt/project-files/zespol/miasto/R10/domy-rzemieslnikow/`.

## v3: v1 dopracowana po uwagach krytyka (R10)
Ten sam układ i wymiary co v1, `build.py v3` (gałąź kodu v1 z flagą `V3`).
- **city_cottage_02**: 2 184 trójkąty, 14 siatek. Bounds x −4.07..4.03, y −6.0..6.05, z −0.5..12.48. Ściany do z 5.8
  (było 5.0), przedni okap na z ≈ 5.0 (był ≈ 3.4), tylny ≈ 4.6, więc ściany frontu są odsłonięte. Strzecha #8A7350
  (była #A68A58), kalenica #574A37, każda połać z 3 warstw z grubymi czołami (uskoki). Wałek kalenicy bez kołków:
  5 opasek owiniętych wokół wałka + dwie cienkie leszczynowe listwy u jego stóp. Tynk chaty jaśniejszy #E4DAC3,
  drzwi z jasnych desek #6E5038 (wyższe, 3.95), ławka głębsza z cebrzykiem. Mech: pasy ~1.4 × 0.34 wzdłuż okapu
  i pod kalenicą zamiast owali.
- **city_workshop_02**: 2 828 trójkątów, 14 siatek. Bounds jak v1. Mech jako pasy wzdłuż listew (przy okapie i pod
  kalenicą). Szyld 2.0 × 1.5 z toporem o 50% większym, ostrze #9A9A9A. Wciągarka bez liny przez cały szczyt: belka,
  bloczek i krótka zwinięta lina z hakiem nad ryglem, nic na osi frontu nie tworzy krzyża ani „T”.

| wersja | dom | trójkąty (≤ 3000) | siatki (≤ 14) | PointLight (0) |
|---|---|---|---|---|
| v3 | city_cottage_02 | 2 184 | 14 | 0 |
| v3 | city_workshop_02 | 2 828 | 14 | 0 |

Rendery `v3_1..3.png`, `v3_karta.jpg` (kopie w `/mnt/project-files/zespol/miasto/R10/domy-rzemieslnikow/`).
