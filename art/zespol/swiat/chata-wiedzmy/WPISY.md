# Chata Wiedźmy v03 (2026-12-26): przebudowa

W grze pod tą samą nazwą `world_witch_hut_01` (umiejscowienie `witch_hut`, skala 1,4, początek układu i obrót bez zmian).
Zabawki z v02 (ślimak w czajniku, królik, ropucha, aksolotl, dynia, regał fiolek, brama z butelkami, znaki na kamieniach)
zniknęły. Została sylwetka: wygięty, omszały dach i wieżyczka pod kapeluszem.
- **Dom w wierzbie:** chata stoi na wygiętych korzeniach nad czarną wodą (pomost na 9), za nią olbrzymia martwa wierzba,
  której konary sięgają nad dach, kocioł i krąg. Kalenica podciągnięta w hak, kapelusz do 45, wierzba do 52 (w grze 73 studów).
- **Wielki kocioł** (−9,5, −13,5) w szponie z trzech korzeni: wywar kipi i ścieka rynną do kałuży na placu.
- **Plac** (−33,8, −25,7, r 18): udeptane błoto, kałuże, ścieżka z krążków pnia od drogi do kotła i kręgu. Zamykają go wejście pod
  wierzbą powaloną w rozwidlenie drugiej, łuki korzeni, zatopione wierzby i suszarnia ziół na palach; puste klatki z wikliny.
- **Krąg Trzech Sióstr** (miejsce Elity, 32, −26, r 13,6): okrągła posadzka z rowkiem na wywar i trzy zakapturzone postacie
  z omszałego kamienia (30–36 studów w grze). Środkowa leje wywar z misy do rowka, druga trzyma płomień, trzecia laskę
  z latarnią. Bez znaków i symboli.
- **Kolory akcentów:** zieleń wywaru, bursztyn światła, stłumiony fiolet kapelusza.

`v03.glb`: **31 850 trójkątów** (v02: 31 874), 56 siatek, największa ok. 8 tys. Kolizje: `SOLIDS` w `build.py` (141); specyfikacja w
`tools/kit/world_models.py` ma już tylko światła i efekty. Neon: `okno`, `ogien`, `plomyk`, `zar`, `wywar`, `eliksir_*`.

Wolne koła w świecie (v02 → v03): plac 25,3 → 26,9; Elita 19,1 → 20,6; wejście 24 → 28; plac do Elity 22 → 28.

**Teren** (`Data/Terrain/duskwood`): pod chatą zamiast wyspy jest staw (koło we `flats` z dnem −3,6 i mokradło na końcu
`marshes`, żeby nie zmienić szumu innych). Czarną wodę daje siatka `czarna_woda` tuż nad wodą terenu, bez kolizji.
`teren_v03.json` to grunt gry w tym miejscu: `build.py` stawia na nim rzeczy; po zmianie terenu trzeba go zapisać od nowa.
**Data:** `clears` w dziesięciu kołach, `keep` i `avoid` szersze wokół Sióstr i wejścia, `replacesBuilds` także dwie kępy lilii.

Obrazy: `widoki.py` (zmierzch; `--dzien` jak w podglądzie gracza), `montage.py`, `v03_gra.jpg` = `tools/swiat/podglad_gracza.py`.
Do sprawdzenia w Studio: czarna tafla przy falach terenu i jasność neonowego wywaru nocą.
Wpisy v02 i v01 poniżej są nieaktualne poza ustawieniem w świecie.

---

# swiat.chata-wiedzmy v02 (2026-12-24, po ocenie krytyka 71)

- `v02.glb` zastępuje `v01.glb` pod tą samą nazwą `world_witch_hut_01`: 31 874 trójkąty, 88 siatek (największa poniżej
  2,5 tys.). Początek układu, obrót, skala 1,4, kładka, ganek, wysepka i kocioł na swoich miejscach. Ścianek, których nie widać
  z żadnej strony, nie ma w GLB (`cull_hidden` w `build.py`).
- **Klatka zniknęła.** Człowiek z głową królika siedzi na muchomorze przy stoliku i pije herbatę. Inne nieudane eksperymenty:
  ślimak w czajniku, ropucha ze skrzydłami ćmy, aksolotl z porożem w wielkiej kolbie, dynia na nogach kraba.
- **Chata:** okrągła wieżyczka pod dachem jak zgnieciony kapelusz czarownicy, drzewo z butelkami za chatą, szprosy okien na
  ukos (bez krzyży), latarnie na słupach i poręczy zamiast na ramionach, kipiący kocioł.
- **Plac** (−33,8, −25,7, r 18) i **krąg Elity** (32, −26, r 13,6) wolne: w środku tylko płaskie płyty (do 0,2 studa nad ziemią,
  bez kolizji). Wokół placu: brama ze zrośniętych korzeni, regał fiolek, stół roboczy, rośliny; wokół Elity osiem pochylonych
  kamieni ze zmyślonymi znakami (kapelusz, ślimak, kiełek, muchomor, kociołek, kolba, ćma) i girlandy.
- **Poprawki krytyka (81):** kapelusz wieżyczki bez skrętu, z pełną wstęgą i klamrą na niej; regał bez prześwitów; świeca obok
  księgi; sęki i mech na zgięciach bramy; na placu rysunki kredą (zmyślone), plamy mikstur i liście, płaskie i bez kolizji.
- **Data/WorldModels:** `replacesBuilds` obejmuje też słupy i sprzęty obozu z generatora (`WitchPole_*`, `WitchYard_*`), bo stały
  w tych samych miejscach co nowe rzeczy modelu. `clear` 68 → 72 (brama z korzeni stoi 68 studów od środka), nowe `keep` = koła `avoid` obszaru (rzeczy na obrzeżu placu i kamienie kręgu).
- **Kit:** `chata_szklo` przezroczyste 0,6; płomyki świec to `chata_plomyk` (Neon bez światła); 18 świateł, 44 kolizje
  (`SOLIDS` w `build.py` oraz pudełka chaty w specyfikacji).
- **Do sprawdzenia w Studio:** jak widać aksolotla przez szkło, jasność neonowych fiolek nocą.
- Nieaktualne z v01 poniżej: klatka, zadanie „uwolnij”, latarnie na ramionach.

---

# Wpisy do plików wspólnych: swiat.chata-wiedzmy v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Kit / import (Data/WorldModels, tools/kit)
- Nazwa modelu: `world_witch_hut_01` (propozycja), plik `v01.glb` (Y w górę, 1 jednostka = 1 stud).
  14 478 trójkątów, 54 siatki (jedna na materiał, `chata_<materiał>`), kolory płaskie, bez tekstur.
- Początek układu = poziom wody pod środkiem chaty. Chata stoi na palach (pomost na wys. 6, kalenica ok. 24.5,
  komin 29.3). Front (ganek, schody, wysepka, kładka) patrzy w glTF +Z (Blender −Y); kładka kończy się na brzegu
  w glTF z ≈ +64 (Blender y −64), x ≈ −5. Wysepka błotna (siatki `chata_bloto*`, `chata_trawa`) ma płaski wierzch
  na wys. 1.1, środek glTF (0.5, 1.1, 17); teren-kompozytor może ją zastąpić terenem Mud/Grass.
- Pale i trzciny schodzą do −3 pod wodę – woda = woda terenu Roblox (styl C #17585F), nie ma jej w GLB.
- Emisyjne (Neon, osobne siatki): `okno` (okrągłe okno i okna boczne), `wnetrze` (uchylone drzwi), `ogien`
  (latarnie, żar), `plomien`, `wywar` (kocioł + bąble), `eliksir_z/_f/_n/_b/_r` (fiolki: zielone, fioletowe,
  turkusowe, bursztynowe, różowe), `grzyb_sw` (świecące grzyby), `oczy` (oczy sowy).
- Nowe kolory: deski #7A5C40/#6A4E36/#8C6E4E, belki #4A3424, dach (mech) #5C6E3A, listwy #43532C, podbitka
  #4A3828, mech #7C9A48, porost #8FA36A, kość #E4DAC0, kamień #8A847A/#4E4B47/#9C9486, błoto #5A4A38/#4A3D2F.

## Efekty (programista)
- **Dym z komina**: ParticleEmitter w wylocie komina, glTF ≈ (8.5, 27.3, −6.8) (Blender `SMOKE_BASE` (8.7, 6.8, 29.1) minus ok. 1.8 w dół, drukowany w build.py),
  kolor #B4CCA8 (zielonkawy), Transparency 0.4→1, Size 1→3.5, Speed 2–3, Rate 4, wiatr w +X. Kłęby na renderach
  to tylko zastępstwo (`c_smoke`, nie ma ich w GLB).
- Kocioł: opcjonalnie ParticleEmitter bąbli/pary nad `chata_wywar`, kolor #7CFF5A, mały.

## Światła (PointLight), Blender (x, y, z) → gra (x, z, −y)
- Ciepłe #FFA352: uchylone drzwi (0.2, −2.0, 9.5) zasięg 12; okrągłe okno (0.5, −2.6, 18.6) 10; okna boczne
  (7.7, 2.4, 11.6), (−7.2, 5.1, 11.4), (−3.3, 10.5, 11.7) 8; latarnie ganku (−7.9, −6.8, 10.1), (4.6, −6.5, 9.7) 16;
  latarnia klatki (8.4, −19.0, 6.7) 14; latarnia na końcu kładki (−1.7, −23.6, 2.5) 14; latarnia na krzywym słupie
  (−9.2, −42.2, 8.9) 18; latarnia przy brzegu (−9.6, −54.4, 5.8) 18.
- Ogień pod kotłem #FF8030 (−5.6, −15.5, 2.0) zasięg 20; zielona poświata wywaru #73FF59 (−5.6, −15.5, 6.0) 14.
- Słabe kolorowe: półki z fiolkami (−3.8, −3.0, 9.7) zielona, (4.1, −3.0, 9.7) fioletowa, zasięg 8.
- Pełna lista: wydruk `LIGHTS` na końcu `build.py`.

## Kolizje
- Pomost chaty: pudełko x −8.4…8.4, glTF z −10.4…6.6 (Blender y −6.6…10.4), wierzch na 6. Ściany chaty
  pudełko 12×10 do wys. 15, drzwi to dekoracja (bez wnętrza).
- Schody ganku: rampa 3.6 szer. z pomostu (6) na wysepkę (1.1), Blender y −7…−12.5.
- Kładka: szer. 4, wierzch ok. 1.35, przebieg Blender (−5,−64)→(−6.5,−50)→(−1.5,−38)→(0.8,−30)→(0.5,−23.5);
  dwie deski brakują (dziury na 1 stud – do przeskoczenia, nie pułapka).
- Kocioł, klatka (3.8×3.8, wys. 6.6), pieniek: proste pudełka; trzciny, zioła, kości, dym bez kolizji.

## Do zadań (opcjonalnie)
- Klatka z „nieudanym eksperymentem” (człowiek z głową królika) – naturalny NPC/zadanie „uwolnij”, zamek
  z przodu klatki; jeden pręt odgięty.

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R05: Chata Wiedźmy (Wiedźmie Moczary, Mroczny Bór) v01 (Blender, 14 478 trójkątów, wys. 29),
  czeka na krytyka i kartę; montaż `zespol/swiat/R05/chata-wiedzmy/v01_montaz.png`.
