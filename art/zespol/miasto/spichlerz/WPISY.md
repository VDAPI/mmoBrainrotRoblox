# miasto.spichlerz (R12): wpisy dla integracji (dyrektor-tech)

Dwie wersje do wyboru przez właściciela: **v1** (`v1.glb`) wysoki miejski spichlerz kupiecki z muru pruskiego na
kamiennym parterze i **v2** (`v2.glb`) drewniany spichlerz na kamiennych grzybkach z dachem naczółkowym.
Jedno źródło: `python3 build.py 1|2 [render N]`, montaż: `python3 karta.py v1|v2`.

## Wspólne
- Siatki `spi_<część>__<MateriałRoblox>` (jedna MeshPart = jeden materiał i kolor z palety STYL.md C), bez tekstur,
  **0 PointLight** (latarnie i okna świecą tylko jako Neon `spi_okna__Neon`). Nie do wchodzenia: drzwi zamknięte,
  bryły pełne (bez ścian wewnętrznych).
- Osie: Blender (x, y, z) → GLB (x, z, −y). Front (ulica) = Blender −Y = GLB **+Z**. 1 jednostka = 1 stud.
  Środek modelu = środek działki 24 × 34, z = 0 = poziom podwórza (próg). Model zawiera cienkie podwórze
  (`spi_bruk__Cobblestone`, `spi_ziemia__Ground`, z −0.3..0.07) przed frontem.
- Działka w `Data/Town/city.luau`: `spichlerz` (granary) x = 200, z = 330, w = 24, d = 34, rot = 0. NPC
  `npcExtra.granary_keeper` (Kazimir) stoi w (200, 308), czyli 22 studa przed środkiem, poza działką od strony ulicy;
  front modelu (GLB +Z) trzeba obrócić w stronę NPC (u nas wjazd i wóz są od frontu).
- Żadnych krzyży: okna mają po dwa pionowe pręty (szczelin parteru jeden pionowy), mur pruski ma zastrzały tylko
  w skrajnych polach, pochylone do środka; drzwi mają tylko poziome okucia.

## v1 „Spichlerz Miejski”
- **6 993 trójkątów** (limit 7 000), **30 siatek**. Bounds x −11.9..11.9, y −17.0..15.8, z −0.3..41.0.
- Parter kamienny 18 × 18 (x ±9, y −4..14, z 0..7.5): stary kamień w trzech tonach, ciemny cokół, zacieki,
  mech; szczeliny okienne z kratą; brama łukowa z klińcami i kluczem (zamknięte wrota z poziomymi okuciami).
  Dwa piętra z muru pruskiego z wysunięciem (0.5 i 1.0) i belkami stropu na zewnątrz. Dach łupkowy 57°,
  kalenica z ≈ 35, wentylacyjne „wole oka” (2 na stronę) i dymnik na kalenicy (żaluzje, daszek, z do 41).
- Szczyt od ulicy: osiowo drzwi załadunkowe na każdym piętrze, na górze otwarte drzwi wyciągu z workiem.
  **Wyciąg**: daszek dwuspadowy z deskowanym szczytem (złoty snop, godło spichlerza) na trzech wspornikach
  (belka wyciągu + dwa boczne), zastrzał pod belką, bloczek, lina z dwoma workami w temblaku tuż pod progiem
  drzwi wyciągu (z ≈ 16.7..19.2, y ≈ −10.2) i lina ciągnąca do drzwi. Czyta się jak wykusz budynku, nie słup z ramieniem.
- Rampa: kamienny pomost przed bramą (x ±6.5, y −7.2..−4, wys. 1.3), schody po prawej, pochylnia z desek po
  lewej. Wóz z workami (−7.4, −10.2) tyłem do pochylni, dyszel do ulicy. Beczki (8.3, −9), worki na pomoście,
  **kot** (czarny) na worku na pomoście (−4.9, −5.9, z 3.2). Dwie latarnie stojące na wspornikach z dwoma
  ramionami po bokach bramy (x ±4.9, z 4.6).
- NPC Kazimir: proponuję stopy (3.0, −9.0, 0) przed schodami pomostu, twarzą do −Y (albo zostaje w 22 studach
  przed środkiem, jak dziś).

## v2 „Spichlerz na Grzybkach”
- **4 505 trójkątów** (limit 7 000), **27 siatek**. Bounds x −11.8..11.8, y −16.8..17.0, z −0.3..23.4.
- Drewniana bryła 16 × 21 (x ±8, y −7..14) na 12 kamiennych grzybkach (3 × 4), podłoga z 3.0, ściana do z 12.5:
  szare, spłowiałe deski z ciemnymi listwami, oczep i podwalina, ciemniejszy pas przy podłodze, mech.
  Dach naczółkowy z gontu (#4B3A35), kalenica z ≈ 22.7, głęboki naczółek od ulicy (2.6) nakrywa wyciąg; w obu
  szczytach dymnik (trójkątny otwór z żaluzjami pod naczółkiem).
- Wyciąg: belka przez szczyt z policzkami i zastrzałem, bloczek pod naczółkiem; lina **napięta pionowo** od bloczka
  do worka stojącego na pomoście (nic nie wisi w powietrzu), druga lina do otwartego luku z workiem.
- Pomost załadunkowy na wysokości podłogi (x ±3.4, y −11.3..−7), pochylnia z desek w prawo (do x 10.6),
  schodki w lewo, latarnia stojąca na słupku narożnym pomostu, latarnia na wsporniku przy drzwiach.
  Worki i **kot** na worku na pomoście (−2.2, −9.8, z 4.8), beczki między grzybkami i przy pochylni, wóz z workami
  (−7.6, −10.0).
- NPC Kazimir: proponuję stopy (0.0, −13.5, 0) przed pomostem, twarzą do −Y.

## Do importu (laptop właściciela)
- Pliki: `art/zespol/miasto/spichlerz/v1.glb` albo `v2.glb` (po wyborze) → nazwa importu np.
  `city_granary_01.glb` w `art/zespol/miasto/do_importu/` (robi to integracja; ta gałąź nie rusza `do_importu`).

## v3 „Spichlerz Miejski” po uwagach krytyka (R12)
- Źródło: `python3 build.py 3 [render N]` (ta sama funkcja co v1, gałęzie `V3`), montaż `python3 karta.py v3`.
- **6 685 trójkątów** (cel ≤ 6 700, limit 7 000), **32 siatki**. Bounds x −11.9..11.9, y −17.2..15.8, z −0.3..41.0.
  Nowe siatki: `spi_kamien_omszaly__Slate` (#676246), `spi_zacieki_kamien__Slate` (#4A4842), `spi_kot_rudy__Fabric`
  (#6B3519), `spi_kot_rudy_jasny__Fabric` (#9A5E35). Bez `spi_zacieki__Plaster`-owych zacieków na kamieniu (te są
  teraz ciemne, kamienne).
- Okna: na froncie świecą tylko 4 rzeczy: 2 latarnie przy wrotach parteru, 1 okno na 1. piętrze (lewe), lampa
  w głębi otwartych drzwi wyciągu w szczycie. Reszta frontu i tylny szczyt: zamknięte jednoskrzydłowe okiennice
  (dwie poziome listwy, bez szwu, więc bez krzyża), wole oko w szczycie to ciemna szczelina. Boki pięter 1–2:
  po 3 wąskie szczeliny wentylacyjne 0.4 × 1.5 na piętro. Parter: szczeliny z kratą, po jednej świecącej na
  bokach (przednia połowa), tył ciemny. Na drzwiach załadunkowych nie ma już świecącej szpary.
- Kamień: baza #76736D (2 tony ciemniej niż v1), cokół 1.5 studa #625F59, ok. 18% bloków brązowo-zielonych,
  pionowe ciemne zacieki od szczelin parteru i spod latarń / wysunięcia do cokołu.
- Wyciąg: temblak z dwoma workami podciągnięty do progu drzwi wyciągu (dół worków ≈ próg), pod daszkiem.
- Rampa: 5 worków na pomoście przy wrotach (3 z lewej, 2 z prawej). Wóz (−6.0, −10.4), czyli 3 study w lewo od
  krawędzi wrót, tyłem do pomostu; **kot** ciemnorudy, ok. 1.2 studa, siedzi na górnym worku na wozie, ogon zwisa
  z worka na bok wozu. Beczki: 3 (bez leżącej).
- NPC Kazimir jak w v1: stopy (3.0, −9.0, 0) przed schodami pomostu, twarzą do −Y.
