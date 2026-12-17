# Iglica Wyrmów v02 – wpisy do plików wspólnych (do przeniesienia przez Producenta)

## Co się zmieniło względem v01 i dlaczego (ocena v01: 44/100, „fix hard”)
- v01 był abstrakcyjnym lodowym kolcem na schodkowym cokole („tort”), wszystko ciemnoniebieskie – nie mówił,
  że mieszkają tu wyrmy. Wzorem były oceny 100 (Wiatrak, Spalony Bród, Strażnicy): jeden czytelny, znajomy temat,
  ręcznie „zrobione” detale, ciepłe światła na chłodnym zmierzchu, skala przez postać i bramę.
- Teraz temat jest jeden i czytelny z przełęczy: **szkielet pradawnego wyrma owinięty wokół skalnej turni**.
  Ogon leży na śniegu u stóp, kręgosłup (ok. 95 kręgów z kolcami) idzie spiralą w górę, żebra wiszą łukami nad
  ścieżką, skrzydła z kości z **lodowymi błonami** (osobny, półprzezroczysty, lekko świecący materiał) rozpięte za
  szczytem, **czaszka z rogami i otwartą paszczą** leży na wierzchołku i ryczy w stronę przełęczy (z drogi widać
  ją z profilu), oczy świecą lodem.
- Podstawa naturalna: turnia z nieregularnym obrysem, wychodnie skalne, boczne odłamy turni, głazy i zaspy
  przechodzące w śnieg; zero schodków/pięter. Skała ciepła szaro-brązowa (nie granat), kość w kolorze kości
  słoniowej, śnieg na półkach – kontrast ciepłe/zimne jak w stylu C.
- Wspinaczka: spiralna ścieżka z płyt (z = 0 → 128, szer. ok. 19 studów, ok. 13°) z drewnianą poręczą,
  odcinkiem drewnianej kładki na wspornikach i **latarniami co ~32°** (ciepłe światło), sople pod półką.
- Wejście: **zrujnowana brama** na przedpolu (jeden słup cały z kamienną głową wyrma i granatowym sztandarem z
  wymyślonym sigilem „oko wyrma”, drugi złamany, łuk w połowie zawalony, kliny na śniegu), dwa paleniska,
  kamień drogowy z lodowym sigilem, dróżka z płyt do początku ścieżki.
- Koniec ścieżki: **półka z gniazdem** (pierścień z gałęzi, wyściółka i porzucone łuski, 3 jaja, stare kości,
  lodowe kryształy, palenisko); żebra wyrma wiszą nad gniazdem.
- Sigile tylko wymyślone, bez symboli religijnych; bez krwi.

## Model
- `art/zespol/swiat/iglica-wyrmow/v02.glb` (jeszcze NIE w `do_wgrania`, czeka na ocenę).
- Źródło: `build.py` (`/tmp/bpyenv/bin/python build.py` → GLB + 3 rendery; `--no-render` tylko GLB;
  `--shot3 gniazdo` zamienia ujęcie 3 na gniazdo), montaż `montage.py v02` (python3 + PIL) → `v02_montaz.png`.
- Skala 1 j. = 1 stud, Y w górę. Środek podstawy w (0,0,0); śnieg wokół na ok. Y = −3, skała sięga do Y = −40
  (wkopać w teren). Wysokość ok. 332 (szczyt skały 256, czaszka/rogi/skrzydła do 332), obrys ok. 364 × 376
  (z bocznymi turniami i skrzydłami).
- 17 215 trójkątów (limit 20 000), 18 siatek = 18 materiałów (każda < 5k tri, mieści się w MeshPart).

## Materiały → Roblox (propozycja)
| siatka | kolor | Roblox |
|---|---|---|
| Iglica_skala / Iglica_skala_ciemna | #7B726A / #5C554F | Slate / Rock |
| Iglica_snieg | #E2E8F0 | Snow / SmoothPlastic |
| Iglica_kosc / Iglica_kosc_ciemna | #D8CBAA / #A39374 | SmoothPlastic (kość) |
| Iglica_lod (błony skrzydeł, sople) | #8ECDE8 | Glass/Ice, Transparency 0.4, lekko świecący |
| Iglica_lod_blask (oczy, kryształy, sigil kamienia) | #9FE6FF | Neon |
| Iglica_bruk (płyty ścieżki) / Iglica_kamien (brama) | #6F675F / #968D81 | Cobblestone / Slate |
| Iglica_drewno / Iglica_drewno_jasne | #3E2B1E / #6E4F35 | Wood / WoodPlanks |
| Iglica_lampa / Iglica_ogien | #FFC977 / #FFB35C | Neon + PointLight (Range 20–24, Brightness 1.4, 255,170,100) |
| Iglica_zelazo | #2A292B | Metal |
| Iglica_plotno (sztandar) | #1E2A44 | Fabric |
| Iglica_jajo / Iglica_luska / Iglica_gniazdo | #CFE1E8 / #4D7C93 / #5A4330 | SmoothPlastic / Metal (Reflectance 0.1) / Wood |

## Rozgrywka / kolizja
- Wejście: brama na przedpolu w kierunku −104° (w Blenderze ok. (−32, −128, 0) → w Roblox po imporcie oś −Y
  Blendera = +Z Roblox; sprawdzić orientację przy wstawianiu), dróżka 19 studów do turni.
- Chodliwe: przedpole + dróżka, spiralna ścieżka 1,35 obrotu z Y = 0 do Y = 128 (szer. ok. 19, kładka drewniana na
  ~Y 70–80), półka gniazda na końcu (ok. 40 × 45). Żebra wiszą min. ~9 studów nad ścieżką (nie blokują).
- Kolizja: skała, ścieżka, kładka, brama → PreciseConvexDecomposition albo niewidzialne Party (półki z segmentów);
  kości, lód, poręcze, latarnie, sztandar → CanCollide=false.
- Spawny: frost wyrmy przy gnieździe i na przedpolu; gracz wchodzi przez bramę od strony przełęczy.

## Docs (do PROGRESS / DECYZJE)
- 2026-12-17 swiat.iglica-wyrmow v2: punkt orientacyjny Lodowych Szczytów przerobiony po ocenie 44 – szkielet wyrma
  na turni, ścieżka z latarniami, zrujnowana brama, gniazdo z jajami; 17 215 tri; sigile własne, bez krwi.

---

# Iglica Wyrmów v01 – wpisy do plików wspólnych (do przeniesienia przez Producenta)

## Model
- `art/zespol/swiat/iglica-wyrmow/v01.glb` (kopia: `/mnt/project-files/zespol/swiat/R03/do_wgrania/iglica_wyrmow_v01.glb`)
- Źródło: `build.py` (`/tmp/bpyenv/bin/python build.py` → GLB + 3 rendery; `--no-render` tylko GLB), montaż `montage.py` (python3 + PIL).
- Skala 1 j. = 1 stud, Y w górę. Środek podstawy w (0,0,0); półka bazowa na Y=40, cokół sięga do Y=-40 (wkopać w teren
  na szczycie turni). Wysokość ok. 336 (skała do 300, lodowa korona do 336), obrys ok. 220 × 225.
- 14 986 trójkątów, 9 siatek = 9 materiałów (jedna siatka na materiał, każda < 4k tri, więc mieści się w limicie MeshPart).

## Materiały → Roblox (propozycja)
| siatka | kolor | Roblox |
|---|---|---|
| Iglica_skala | #434954 | Slate |
| Iglica_skala_jasna | #5E6672 | Slate |
| Iglica_snieg | #DCE5F0 | Snow / SmoothPlastic |
| Iglica_lod (żebra, sople, kryształy) | #A9DDF0 | Ice albo Glass, Transparency 0.15 |
| Iglica_lod_blask (żyły, korona, sigile) | #8FE3FF | Neon (to „półświecący” lód) |
| Iglica_luska | #3D7390 | SmoothPlastic, Reflectance 0.1 |
| Iglica_jajo | #CCD8E2 | SmoothPlastic |
| Iglica_ogien | #FFB35C | Neon + PointLight (Range 24, Brightness 1.4, kolor 255,170,100) |
| Iglica_zelazo | #2A292B | Metal |

## Rozgrywka / kolizja
- Chodliwe: półka bazowa (szer. 26–30), niższy taras cokołu (~14), spiralna ścieżka 1,2 obrotu z Y=40 do Y=150
  (szer. ≥ 12 na płatach, szerzej w bruzdach, nachylenie ok. 20°), półka gniazda na końcu ścieżki (Y≈150, ok. 66 × 47).
  Dwie wyższe półki gniazd (Y≈96 i Y≈212) – tylko z powietrza / dla wyrmów.
- Kolizja: `Iglica_skala`, `Iglica_skala_jasna`, `Iglica_snieg` → CollisionFidelity PreciseConvexDecomposition;
  albo prościej: niewidzialne Party (półka, rampa z segmentów, półka gniazda). Reszta (lód, łuski, ogień) CanCollide=false.
- Miejsca na spawny: frost wyrmy na trzech półkach gniazd; gracze wchodzą przez dwa monolity z żagwiami od strony
  przełęczy (kąt −100°, oś −Y w Blenderze = +Z w Roblox po imporcie, sprawdzić orientację przy wstawianiu).

## Docs (do PROGRESS / DECYZJE)
- 2026-12-17 swiat.iglica-wyrmow v1: punkt orientacyjny Lodowych Szczytów, karta R03; sigile własne („oko wyrma”:
  migdał z źrenicą, rogi, trzy pazury, skrzydła), bez prawdziwych symboli religijnych; bez krwi.
