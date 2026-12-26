# swiat.ropuszy-mokradel v03 (2026-12-26, wpięte: `world_toad_mire_01`, obóz `toad_mire`)

Powód: krytyk dał v02 84 punkty. Buduje `build_v03.py`; układ, koła i skala jak w v02.

- **31 041 trójkątów**, 93 siatki w grze, największa 1364. Obrys x −63.5…79.3, y −75.8…60.8.
- **Kończyny ropuch**: obie ropuchy przy wejściu mają zgięte przednie łapy z czterema tępymi palcami (`hand`), złożone tylne nogi i długie stopy z błoną (`webfoot`); wielka ropucha kładzie rozłożone palce na wodzie. Wszystko trzyma się gruntu (`gz`).
- **Miejsce Elity**: martwa wierzba (68.7, −65.7) od pustej strony: sieć przerzucona przez konar i przybita kołkami, dwie klatki i tyczki przy pniu (`dead_willow`).
- **Skóra**: brodawki (`wart`) na brwiach, grzbiecie i policzkach, mokry, jaśniejszy ton `skora_m`.
- **Trawa przy wejściu**: bliższe tony, brzeg błota wyznaczają same ścianki murawy (`mud_line`).
- **Poprawione**: korona nasunięta na środkowy liść tronu; ości, ważka i pancerze chrząszczy leżą na gruncie; kładka kończy się na belce i słupkach w błotnym progu paszczy (`DRY`), bez pasa wody; brzuchy ropuch schodzą w ziemię; kropki siedzą na kapeluszach; kwiaty mają łodygi; lilie leżą na liściach i wodzie, nie nad nimi.
- Przestawione: latarnia kładki (31.8, 7.7), muchomory (29.4, −58.2) i (−35, −44.6).
- Koła w studach świata, przed / po: plac 25,1 / 25,1, Elita 22,0 / 22,0, wejście 34 / 34, plac do Elity 25 / 25.
- Obrazy: `v03_1` wejście, `v03_2` plac, `v03_3` miejsce Elity, `v03_4` z góry.

---

# swiat.ropuszy-mokradel v02 (2026-12-26, wpięte: `world_toad_mire_01`, obóz `toad_mire`)

Powód: v01 było za jasne i zabawkowe. Buduje `build_v02.py` (v01: `build.py`); rzeźby to pola odległości pocięte na ścianki (`sculpt`).

- **29 913 trójkątów** (v01: 29 852), 88 siatek w grze, największa 1446. Obrys x −63.5…76.1, y −73.9…60.8 (doszło miejsce Elity).
- **Znak miejsca**: wielka kamienna ropucha wrośnięta w pień; jej paszcza to wejście do sali. Bursztynowe oczy, korzenie na czole.
- **Sala**: tron z błota i liści grzybieni pod koroną z trzcin, skrzek po bokach, świecące grzyby.
- **Wejście**: dwie na wpół zapadłe kamienne ropuchy zamiast wielkich muchomorów; grzyby brązowe i rdzawe, podarte, trzy czerwone.
- **Woda** mętna, trzy głębokości, rzęsa, ciemne brzegi. **Błoto** jest w siatce murawy i strzępi się na brzegach (`mud`).
- **Ślady ropuch**: odciski łap, skrzek ze słabym blaskiem, resztki ważki i chrząszczy, ości, muszle.
- **Miejsce Elity** (50, −50): rozdeptane błoto z kałużami i wałem; dookoła daszek ze skór, sieć na stojaku, klatki, więcierz, kłoda z ościeniami.
  Od południa stoją wnyki i klatki generatora (`PoacherTraps`), więc model zostawia tam wolne.
- Kolizja: `toad_collision` (`TOAD_GEAR`, `TOAD_STONES`, `toad_gape`). `clears` i `keep` w `Data/WorldModels` obejmują sprzęt wnykarzy.
- Naprawione z v01: boki wejścia do pnia były odwrócone (w Roblox niewidoczne od środka).
- Koła w studach świata, przed / po: plac 25,1 / 25,1, Elita 20,0 / 22,0, wejście 28 / 34, plac do Elity 24 / 25.
- Obrazy: `v02_1` wejście, `v02_2` plac, `v02_3` miejsce Elity, `v02_4` z góry, `v02_5` sala, `v02_podglad_gry.jpg` arkusz z `podglad_gracza.py`.

---

# Wpisy do plików wspólnych: swiat.ropuszy-mokradel v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Dom ropuch na Żabim Oczku
(`meadows_toadmire`, 4–8, ropuchy bagienne i rysie), PLAN §10: „staw z sitowiem, kładka, liście grzybieni; ropuchy
siedzą na liściach i wskakują do wody”. Pierwsza godzina gry, więc jasno, zielono i trochę bajkowo. Postać i ropuchy na
renderach służą tylko do skali i **nie ma ich w GLB**.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **29 852 trójkątów** (limit ~30 000, największy obiekt 2112), 24 obiekty
  `mokradel_<element>` + sześcian 1 stud `world_toad_mire_01__ref` w początku sceny (nie renderować). Każdy obiekt ma
  własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu.
  - `murawa` 1404 (trawa, brzegi i dno stawu), `woda` 698, `sciezki` 207 (wygnieciona wyspa, ścieżka, ślady łap);
  - `pien` 1648 (pusty pień), `korzenie` 1512, `pedy` 446 (młody pęd na szczycie, brody mchu), `huby` 1080;
  - `sala` 1684 (omszały tron z wiankiem-koroną, świecące grzyby, skarby króla: hełm, but, garnki, monety);
  - `wierzba1` 1220, `wierzba2` 1220, `wierzba3` 1132, `wierzba4` 1176 (z hubami na pniach);
  - `liscie` 1647 (15 wielkich liści i 36 małych), `grzybienie` 1292 (19 kwiatów), `skrzek` 780 (4 kłęby);
  - `kladka` 1856 (z trzema latarniami), `czolno` 1124 (łódź łapacza żab: podbierak, kosz, słój skrzeku, latarnia);
  - `muchomory` 2112 (9 wielkich), `glazy` 1314 (omszałe skałki do 23), `szuwary` 1608, `szuwary2` 1452, `trawy` 1680,
    `kwiaty` 1240, `swietliki` 320.
- Proponowana nazwa: `world_toad_mire_01`, rola `camp`.
- Obrys: x −63.5…67.3, y −63.7…60.7 = **131 × 124 studów**. Wysokości: drzazgi pnia **44.7**, pęd na nim **50.2**, wierzby
  43 / 38 / 38 / 25, skałki 23, muchomory przy wejściu 20 i 17.
- Nowe kolory (do `KitColors`):
  - trawa i ziemia: `trawa` #6FA046, `trawa2` #5B9040, `trawa3` #86B650, `mech` #5F9A3C, `mech2` #7DB348, `wygon` #9DB45C,
    `bloto` #85724F, `bloto2` #6B5B40, `dno` #4C5138;
  - woda i liście: `woda` #4FAE9C, `woda2` #72C4A6 (płycizna), `lisc_w` #4F9A3E, `lisc_w2` #6BB24A, `lisc_z` #A6CF6A (brzeg i
    żyłki), `lisc_s` #3A7436 (spód), `platek_r` #F0A3C4, `platek_b` #F6F0E6, `srodek` #F2C343, `skrzek` #C9DCCB, `kropka` #26302C;
  - drewno: `kora` #5F4F3A, `kora2` #716047, `kora_c` #463B2D, `drewno_w` #8E6A45, `drewno_w2` #7A5A3C, `slom` #AC9468,
    `wierzba` #6A5A45, `wierzba2` #7A6850, `wit` #8DB84C, `wit2` #76A445, `wit3` #A3C75C, `deska` #9A8566, `deska2` #86735A,
    `belka` #5E4C3A, `lina` #B7A27A;
  - szuwary i kwiaty: `trzcina` #A3BC55, `trzcina2` #83A84A, `palka` #6B4227, `kwiat_z` #F2CB3D, `kwiat_f` #7E72C8;
  - grzyby: `kapelusz` #C8412F, `kapelusz2` #B2372B, `krem` #EFE4C8, `trzon` #E3D5B6, `huba` #D9A05A, `huba2` #B97A3C;
  - reszta: `skala` #84897F, `skala2` #6E746C, `zelazo` #3C3E40, `miedz` #A8743E, `zloto` #D8AE48, `siec` #CFC4A2.
- Materiały Roblox: trawa i mech Grass / LeafyGrass, kora i deski Wood / WoodPlanks, skałki Slate, liście grzybieni, kwiaty
  i kapelusze SmoothPlastic. `skrzek` przezroczystość ~0.35, `woda` ~0.3 (albo prawdziwa woda, patrz Teren).
- Neon: `swiecik` #8FF0C4 i `swiecik2` #5FD6B4 (grzyby w sali, łagodnie), `ogien` #FFB35C (latarnie), `swietlik` #F4FF8A.
- Światła (PointLight): latarnie kładki (15.9, −22.8, 7.6), (39.4, −15.1, 8.7), (26.6, 8.9, 8.3) i lampa na dziobie czółna
  #FFB35C, zasięg ~18; w sali jedno #8FF0C4 w (2, 32, 5.5), zasięg ~16.

## Układ (Blender x, y, z; gra = x, z, −y)
- **Wyspa ropuch (plac)**: środek (0, −24), r 15.5 płasko i pusto (sprawdzone promieniami), poziom 0.5. Woda otacza ją z
  trzech stron, od południa łączy ją z lądem sucha szyja.
- **Wejście**: prosta (0, −24) → między dwoma wielkimi muchomorami (−14, −50.5) i (14.2, −49) → (0, −62.5). Pas |x| ≤ 6 jest wolny.
- **Staw**: podkowa, lustro **−1.0**, dno −2.3, czyli 1.3 głębokości: wszędzie da się brodzić, brzeg opada na ok. 2 studach.
- **Sala Króla Ropuch**: pień (2, 29), promień ~12 (wnętrze 9.4), wejście od (2, 15) szerokie na ~12 u dołu, wys. ~11,
  góra otwarta (wpada zmierzch). Podłoga ~0.7, tron (2.3, 34.6). Król siada na tronie pyskiem do placu.
- **Liście do skakania**: z wyspy (0, −8) przez (−3.5, −3.6) i (−6.2, 6.6) na próg sali; przerwy 0.4–1.7 studa. Dalej
  na zachód (−17, 1.5), (−28.5, 6.5), (−38, 17). Średnice 7.6–12, wierzch na −0.6 (0.4 nad wodą).
- **Kładka** (szer. ~4.4, pokład 0.7–1.8): (14.2, −19) → (22.5, −14) → (32.5, −18.5) → (41, −10.5) → (37.5, 1) → (28.5, 4.5) →
  (20.5, 6.6) → (10.2, 13.2) przy progu. Dwie spróchniałe deski to krótkie przerwy, lina z jednej strony.
- **Schody z hub**: z grzbietu prawego korzenia (0°, z ~10) siedem hub co ~3.4 studa w górę do 24.2 przy niskiej krawędzi
  złamania (~23.7). Mały sekret dla ciekawskich.
- Czółno (−27, −13); największe wierzby (−51, 9) i (50.5, 8.5), kolejna za pniem (31, 47), mniejsza z przodu (−47.5, −36).

## Ustawienie w grze
- **at = { x = −330, z = 636 }, rot = 90** (front, Blender −Y, na zachód, ku punktowi przybycia). Południowo-wschodni brzeg
  mokradeł, za Żabim Oczkiem. Punkt modelu (x, y) → mapa (−330 + y, 636 + x): wyjście (−394, 636), plac (−354, 636), pień
  (−301, 638). Obrys na mapie: x −394…−269, z 572…703.
- Sprawdzone skryptem na `MeadowsTerrain`, `Areas/meadows`, `MeadowsGen` i `WorldModels` (odległości od początku modelu):
  - **Przystań Rybaka** (−520, 444): 270; koło `avoid` domu rybaka kończy się 216 od środka; Wit 272, Mistrz Wędkarski 276;
  - **Żabie Oczko**: brzegi kół jeziora 89, 117 i 134 od środka, czyli staw i łowiska zostają nietknięte;
  - **przybycie** `arrive` (−456, 632): 126 od środka, 62 od wyjścia, patrzy prosto na bramę z muchomorów;
  - **Obóz Wnykarzy** (−608, 368): 386; jaskinia przemytników 402; Obóz Bandytów 699;
  - najbliższa droga 347 (do przystani), strumień 215 (ujście do stawu), kotwica `net_shore` 277, respawny jeszcze dalej.
- Propozycja wpisu w `Data/WorldModels`: `ground = { y = 0 }` (lustro modelu −1 = `lakeLevel`), `clear = 78`,
  `camp = { area = "meadows_toadmire", kind = "swampToad", plaza = {{0, −24, 15}}, gate = {0, −49}, door = {0, −66} }`,
  `sites = { "toadHall" }`, `deck` ok. 1.9 (kładka i liście to podłogi, nie ściany).
- W `Data/Areas/meadows`: `SITES.toadHall = { x = −330, z = 636, rot = 90 }` i koło `avoid` r 74 (nie obejmuje `arrive`).
- W `Data/MeadowsGrounds` (`meadows_toadmire`): `camp = { kind = "swampToad", sizes = SMALL, at = "toadHall", dx = −24, dz = 0 }`.
- Uwaga na zadania: grupa obozowa stawiana jest pierwsza, więc Ropuszy Król (`side_toads`, `packLeader`) stanąłby tutaj; to
  pasuje. Podpowiedź Wita `meadows.toadmire` (−630, 430) prowadzi na zachód: sprawdzić, czy przy niej nadal stoi grupa, i
  ewentualnie dodać dla Króla osobny punkt `meadows.toadHall` (−380, 636).
- `tests/worldmodels.spec` liczy obozy: trzeba dopisać ten obóz.

## Co zastępuje
- W promieniu 78 nie ma nazwanego budynku generatora poza **`Ground_toadstools_meadows_toadmire_1`** (−255, 619), 77 od
  środka: do `replacesBuilds`. **`Ground_toadstools_meadows_toadmire_5`** (−408, 613) stoi 14 studów od wyjścia i może zostać.
- Pojedyncze drzewa z `Trees_-3_4` i `Trees_-3_5` w promieniu `clear` znikną same.
- `MeadowsGen/Grounds` sceny `reeds`, `toadStones`, `toadstools` (małe) zostają na brzegach; `toadstools` można zmniejszyć z 5 do 3.
- `MeadowsGen/Dressing` `BOARDWALKS` i `Landmarks.lilies`, `SunkenWagon`: bez zmian, stoją przy Żabim Oczku.

## Teren
- Teraz grunt pod modelem ma od −2 do 7.7 (średnio 1.9): z przodu mokradło na −1…1, z tyłu (wschód) stok 7–8. Trzeba
  `flat` w `Data/Terrain/meadows`: `{ x = −330, z = 636, r = 64, blend = 24, y = −0.4 }`; stok wschodni zostaje jako naturalne tło za skałkami.
- Pad pod trawą modelu: `{ x = 0, y = 0, rIn = 60, rOut = 72, h = −0.4, material = "Grass" }`. Krawędź murawy schodzi do
  −0.7, więc szew chowa się w terenie.
- **Otwory** (staw jest zamodelowany z dnem −2.3), pięć elips `{ x, y, rx, ry }`, każda `depth = 2.6`, `edge = 0`:
  (0, 6, 41, 13.5), (−31, 20, 18, 16), (36.5, −14, 17, 20), (−36, −16, 16, 19), (33, 21, 16, 13). Zachodzą lekko pod wyspę i
  pień, ale tam podłogą jest `murawa` modelu.
- Zamiast siatki `woda` można wlać w otwory prawdziwą wodę terenu do −1 (ten sam poziom co jezioro); wtedy `woda` pominąć.
- **Ścieżka** od wyjścia (−394, 636) do przybycia (−456, 632): grunt −1.1…0.5, w jednym miejscu (x −438) stoi woda.
  Podnieść pas szerokości 10 do ~0.3 (kępy, `Mud`/`Ground`), resztę mokradła zostawić.

## Kolizje
- `murawa`: dokładna siatka (po niej się chodzi i brodzi). `woda`, `sciezki`: bez kolizji.
- `pien`: pudełka po obwodzie (ok. 10 segmentów po 36°, z przerwą na wejście), nie Hull, bo zatkałby salę. `korzenie`: Hull na segment.
- `liscie`: 15 walców wys. 0.4 z wierzchem na −0.6 (pozycje i promienie w `PADS` w `build.py`); 36 małych bez kolizji.
- `kladka`: pudełka na odcinki pokładu (pozycje w `BRIDGE`), paliki i lina bez kolizji. `huby` na schodach: 7 płaskich walców.
- Pnie wierzb: walce r ~2.4 z pochyleniem. Trzony muchomorów: walce r ~1.6. Skałki: Hull. Czółno: jedno pudełko.
- Bez kolizji: witki, korony, szuwary, trawy, kwiaty, `grzybienie`, `skrzek`, `swietliki`, grzyby w sali, monety.

## Pomysły na zachowanie (opcjonalnie)
- Ropuchy siedzą na wielkich liściach i wskakują do wody, gdy gracz podejdzie; wieczorem rechot z sali.
- `swietliki` lepiej zastąpić cząsteczkami (`ParticleEmitter`, 3–4 punkty nad wodą); siatka zostaje jako zapas.

## Bezpieczeństwo treści
- Bez krzyży i symboli religijnych, bez krwi i kości. Żadna latarnia nie wisi na ramieniu: wszystkie stoją na słupkach.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Mokradło Ropuch v01 (Blender, 29 852 trójkątów, 24 obiekty, 131 × 124 st., pień 44.7, z pędem 50.2),
  montaż `v01_montaz.png`, czeka na kartę odbioru.
