# Ruiny Smoczej Świątyni – wpisy

## v02 (2026-12-24, po krytyce 72/100: goły śnieg na placach, urwana droga, czarny kafel)
- **Droga procesyjna** od głównej drogi (y −96,6, idzie po skarpie) do schodów: kręgosłup z jasnych kręgów, od niego skośne
  płyty-żebra, krawężniki, świecące rysy pazurów; trzy pary kamiennych żeber (jedno ułamane) i dwie strażnice (szyje smoków na
  cokołach, y −79).
- **Miejsce Elity** (−28, −62): okrągły dziedziniec z medalionem zwiniętego wyrma, dookoła kamienny wyrm wynurzający się ze
  śniegu, wzniesiony łeb z kołnierzem patrzy na wejście od drogi; niskie misy zimnego ognia, wbite włócznie.
- **Plac pomiotów** (28, −62): bruk w smoczą łuskę pod zaspami, mur z płaskorzeźbami i stela z rogami od wschodu.
- **Sylwetka**: dwa wielkie rogi za salą (lewy ułamany), najwyższy punkt 77.
- **Czarny kafel**: dwa odcinki gzymsu miały w lewym przednim narożniku ten sam wierzch na jednej płaszczyźnie (z = 9,15). Odcinki
  teraz się stykają, nie nachodzą. Tak samo ostatni stopień i posadzka oraz luźne ciosy ścian.
- `tube` przenosi ramę wzdłuż osi: w v01 pierścienie przeskakiwały przy pionie i część ścian żeber, rogów i szponów była
  odwrócona do środka. Sigil bez poprzeczek (bez podobieństwa do krzyża).
- 30 097 trójkątów, 33 siatki (największa `Swiatynia_zebro` 4 151), obrys −52…51 × −97…47. Nowe siatki: `Swiatynia_dz_<materiał>`.
- `teren.json`: grunt gry wokół miejsca w studach sztuki (zrzut `world_audit terrain=` nad nową podstawą); bruk i zaspy na nim leżą.
  Po zmianie `flats` albo `at` zrobić go od nowa.
- Zmiany w danych (zatwierdzenie „wiring”): `ground.sink` 0,3 → −0,05 (bruk leży na śniegu; model 0,53 studa wyżej), `camp.gate`
  (0, −58) → (0, −64) (między parami żeber), `clears` dróżki (0, −82) r 18, ozdoba `zebra` na (−66, −50). Skala, `at`, `rot`, kręgi
  placu i Elity, `door`, kotwica zadania bez zmian.
- Bruk i cienkie zaspy bez kolizji (najwyżej 0,55 nad śniegiem w sztuce). Rendery: `build.py [--cams 1,2,3,4]`, `montage.py v02`.

### Druga runda (2026-12-25, po niezależnej krytyce 84/100)
- **Smoki przy schodach**: ciało wisiało ok. 1,5 studa nad cokołem. Pierwszy zwój leży teraz w płycie (0,3), drugi na nim; grubszy
  ogon, łapy leżą na płycie, pazury na jej krawędzi, skrzydła wychodzą z grzbietu.
- **Smok bez głowy**: szyja wygięta do przodu z jasnym, postrzępionym przełomem; głowa leży pyskiem ku drodze i placowi, z oczodołem
  i rozwartą paszczą (nowa kolizja).
- **Wielkie rogi**: wyrastają pionowo z głębi bloku (cięcie 3 jednostki pod wierzchem), kamienny kołnierz i śnieg dookoła.
- **Plac pomiotów od południowego wschodu**: łuski docięte do łuku, połamany krawężnik, zapadnięte płyty, pochylony kamień ze znakiem,
  ułamane żebro i niski kręgosłup w śniegu na skarpie.
- **Znak**: zamiast pierścienia z daszkami (przypominał runy) smok z profilu: łeb z okiem, rogami i kłem, ciało zwinięte w spiralę.
  Ten sam kształt wszędzie (`sigil`), także na proporcach i w kręgu podwyższenia (były tam znaki podobne do run).
- **Kontrola styku**: `build.py --styk` wypisuje grupy części bez podparcia, odkryte cięcia rur i prześwity pod bryłami. Poprawione
  dzięki niej: ciosy górnej warstwy platformy, wyrostki filara, sople w paszczach i pod skrzydłem, grzebienie głów, bębny na
  posadzce, odłamek skrzydła za platformą, końce żeber w kalenicy, szyje strażnic i rogi steli, łapy wyrma, rysy pazurów.
  Zostają tylko blaski leżące 0,1 nad śniegiem (rowek medalionu Elity, jedna rysa).
- 30 097 trójkątów, 33 siatki; koła 25,6 / 24,8, plac do Elity 18 bez zmian, najszersze wejście 27 (było 31: kamień i żebro stoją przy
  końcach murów od skarpy). Ozdoba `kolumna` przesunięta (42 → 46, −56,5) od leżącej głowy.

### Trzecia runda (2026-12-25, po krytyce 87/100: trzy poprawki)
- **Kołnierze wielkich rogów** były szersze od bloków (promień 5,0 przy połowie boku 4,32). Promień 4,15, brzeg leży cały na wierzchu
  bloku ze wszystkich czterech stron obu rogów.
- **Przełom szyi** (`fracture`; też kark leżącej głowy): zamiast gładkiej misy ukośnie złamany kamień, brzeg w nierównych zębach
  z wyłamaniami, wnętrze płytkie, z dużych łamanych płaszczyzn.
- **Znaki przy wejściu**: z czterech na cokołach strażnic świeci jeden (przód lewej). Trzy zgasły (`posag`), przedni prawy ma rozbity łeb
  (`sigil(keep=…)`), więc prowadzi bursztynowy znak nad jajem.
- 30 063 trójkąty, 33 siatki (największa 4 095); koła, wejście i kolizja bez zmian.

# v01 (2026-12-17)

## Co to jest
- Lodowe Szczyty (lvl 80–90), punkt z PLAN.md §9. Pradawne smocze sanktuarium (własna architektura, bez
  symboli religijnych, bez krwi): schody (12 stopni) strzeżone przez dwa zwinięte kamienne smoki na cokołach
  (prawy bez głowy – głowa leży na wpół zasypana przed cokołem), kolumnada z filarów jak ułożone kręgi
  kręgosłupa (2 złamane, przewrócone bębny i złamane nadproże na posadzce), wielka sala ze sklepieniem z żeber
  jak klatka piersiowa smoka (lewa strona i przód kalenicy zawalone, kręgi i odłamek żebra na posadzce),
  tylna ściana = pierś smoka z kamienną głową i skrzydłami (lewe złamane), na środku trzystopniowe podwyższenie
  z brązową kołyską szponów i ogromnym pękniętym kryształowym jajem świecącym bursztynem.
- Światło: ciepły bursztyn jaja, run w kręgu, pęknięć w posadzce i dużego sigilu we wnęce kontra 6 palenisk
  z biało-niebieskim ogniem; wymyślony sigil „zwinięty wyrm” (pierścień, kręgosłup, rogi) lekko świeci lodem.

## Model
- `art/zespol/swiat/smocza-swiatynia/v01.glb` (jeszcze NIE w `do_wgrania`, czeka na ocenę).
- Źródło: `build.py` (`/tmp/bpyenv/bin/python build.py` → GLB + 3 rendery; `--no-render` tylko GLB;
  `--pct 50 --samples 12` podgląd), montaż `python3 montage.py v01` → `v01_montaz.png`.
- Skala 1 j. = 1 stud, Y w górę. (0,0,0) = śnieg przed schodami; posadzka platformy na Y = 9. Wejście od −Z
  Roblox (−Y Blendera), tylna ściana na +Z. Wysokość 68 (rogi głowy), obrys ok. 76 × 82 (platforma 68 × 52
  + schody i dróżka z drogowskazami do −64).
- 18 865 trójkątów (limit 20 000), 20 siatek = 20 materiałów (największa `zebro` ok. 3,8k tri, < 5k).

## Materiały → Roblox (propozycja)
| siatka | kolor | Roblox |
|---|---|---|
| Swiatynia_kamien / _ciemny / _jasny | #857A6E / #5E554C / #AC9F8A | Slate / Slate / Limestone |
| Swiatynia_posadzka | #6F675E | Slate |
| Swiatynia_zebro / _zebro_ciemne (filary, żebra, kalenica) | #D9CDB4 / #9E9078 | Limestone / SmoothPlastic |
| Swiatynia_posag / _posag_ciemny | #828A8A / #5F6362 | Slate |
| Swiatynia_snieg | #E4EAF2 | Snow |
| Swiatynia_lod (sople) | #8ECDE8 | Glass/Ice, Transparency 0.35 |
| Swiatynia_braz (kołyska, obręcze) / _zloto / _zelazo | #4F8A78 / #B48C46 / #2A292B | Metal |
| Swiatynia_plotno (proporce) | #6E2433 | Fabric |
| Swiatynia_ogien_zimny | #9FD4FF | Neon + PointLight (Range 18, Brightness 1.2, 160,210,255) |
| Swiatynia_sigil_lod | #A8E8FF | Neon, Transparency 0.3 (ma tylko „lekko” świecić) |
| Swiatynia_sigil_bursztyn / _pekniecie | #FFC060 / #FFD27A | Neon |
| Swiatynia_jajo_rdzen | #FFA010 | Neon + PointLight w jaju (Range 40, Brightness 2, 255,150,40) |
| Swiatynia_krysztal (skorupa, odłamki) | #C8700E | Glass, Transparency 0.45 |

## Rozgrywka / kolizja
- Chodliwe: dróżka i schody (szer. 22) → posadzka (Y 9) → aleja płyt do podwyższenia (2 stopnie od frontu,
  górny poziom Y 12.2) → jajo (do ok. Y 24). Pod żebrami wolne min. ~20 studów.
- Kolizja: platforma, schody, cokoły, filary, murki, ściana, podwyższenie → Box/Hull albo niewidzialne Party;
  żebra, kalenica, skrzydła, głowa, sople, ogień, sigile, proporce → CanCollide=false (nad głowami).
- Jajo jako cel (boss/zdarzenie): ProximityPrompt przy podwyższeniu; spawny strażników przy posągach i w kolumnadzie.

## Docs (do PROGRESS / DECYZJE)
- 2026-12-17 swiat.smocza-swiatynia v1: ruiny Smoczej Świątyni (Lodowe Szczyty), 18 865 tri, wys. 68;
  kręgi-filary, żebra-sklepienie, posągi zwiniętych smoków, bursztynowe jajo; sigile własne, bez krwi.
