# Wpisy do plików wspólnych: swiat.osada-kultystow v04

v04 (2026-12-24, po ocenie krytyka 82). Zastępuje v03 pod tą samą nazwą `world_cult_village_01`; układ, skala, obrót,
brama, plac i krąg Elity bez zmian.

- **Znak „Zwój” usunięty** (z daleka zlewał się w plamę z ogonkiem). Wszędzie zastępuje go **Księżyc-Kaptur** (`moon`):
  sierp leżący rogami w dół i trzy iskry pod nim. Nigdy pionowo i nigdy z jedną gwiazdą (to byłby prawdziwy symbol
  religijny).
- **Znak „Łuki” usunięty** (wyglądał jak ikona Wi-Fi). Zastępuje go wymyślone **Poroże** (`antler`): krótki trzon
  rozwidlony w dwie zgięte odnogi, między nimi mały romb (słupy portalu kurhanu, płótno wieży, kamienie kręgu, płyty
  drogi). Na okrągłych tarczach (okrągłe chaty, skrzydło wieży) jest Księżyc-Kaptur, żeby nie wyszło „Y w kole”.
- Poręcz ganku chaty na palach stoi w linii słupków i ma własny słupek; źrenica Oka na sztandarach przy bramie jest
  uniesiona nad fałdy płótna.
- Amulety na szczytach domów piętrowych wiszą na desce szczytowej; czaszki w przejściu kurhanu leżą na kamieniach murku;
  zioła pod chatą na palach, tarcza domu starszego i mech na skałach dotykają swoich podpór; okno w stopie wieży świeci.
- Obie chaty-kaptury (`old_roof`): łata z desek, mech od okapu i świecące grzyby od strony kręgu Elity i bramy.
- Przednia krawędź ziemi na y −59.5 (było −60): poza linią siatki reliefu, teren gry przykrywa ją jak na bokach.
- 31 719 trójkątów, 53 siatki, obrys y −59.5…58.4.

---

# v03 (poprzednia wersja; punkty niewymienione wyżej nadal obowiązują)

v03 (2026-12-24, po ocenie krytyków 68: „dziesięć prawie jednakowych chat, brak sylwetki, brak drogi do ołtarza”).
Zastępuje v02 pod tą samą nazwą `world_cult_village_01`; **ten sam początek układu, skala 1.58, obrót, brama
(1.5, −52.5), plac (0, −24) r 16.4 i krąg Elity (37.9, 6.7) r 11.42: dane ustawienia zostają bez zmian.**

## Co się zmieniło
- **Wieża Oka** na szczycie kurhanu (dach do 41.5 w jednostkach modelu = ok. 65 st. w grze): kamienna stopa z dwoma
  płótnami, wysunięte drewniane piętro z wielkim świecącym Okiem i rogami, izba straży, wysoka krzywa czapa; na zachodzie
  skrzydło schodzące po stoku, na wschodzie okrągła wieżyczka schodowa. Zastępuje totem.
- 10 domów **sześciu rodzajów** zamiast 13 jednakowych: `tall` (piętrowy, krzywy, szczyt do frontu) 2, `round` (kamienny
  bęben pod giętym stożkiem) 2, `turf` (długi, darniowy, ze świecącymi grzybami) 2, `hood` (dawna chata-kaptur) 2,
  `stilt` (chata zielarki na palach ze schodami), `shed` (otwarta szopa świecarza). Do tego dom starszego z dwoma
  szczytami i długi dom zgromadzeń z Okiem. Miejsca: `HOUSES`, `LEADER`, `HALL` w `build.py`.
- **Droga ze świecami**: 17 płaskich płyt od bramy do kręgu, co druga ze świecącym znakiem; świece na kamieniach. Bez kolizji.
- **Znak rytualny** na ziemi w kręgu Elity (promień 9.4), pięć niskich kamieni ze świecami na obwodzie. Bez kolizji.
- Fioletowy ogień (zielony tylko w misie ołtarza i w znakach), okna `okno` fioletowe; kosze odsunięte na brzeg placu
  (±18.2, −27); ogródek przeniesiony do zachodniej uliczki (−54, −4); środek placu wydeptany.
- Zostały z v02: ziemia i jej wysokości, kurhan z portalem, krąg kamieni z ołtarzem, palisada, brama, kamienie graniczne.

## Dane
- 31 400 trójkątów, 53 siatki `kult_<materiał>` (największa 6 142), obrys x −70…67.6, y −60…58.4, z −3.5…41.5.
- Nowe materiały: `dach_f*` (fiolet), `dach_w*` (grafit) → RoofShingles; `sloma*` → Grass; `tynk_c`, `tynk_c2` →
  SmoothPlastic; `rygle` → Wood; `okno` → Neon; `popiol` → Slate.
- Kolizje i światła: `cult_collision` i wpis `world_cult_village_01` w `tools/kit/world_models.py` (osobny commit „wiring”,
  wchodzi do gry razem z importem nowego GLB). Miejsce po zmianie (world_room): plac 34.5 st. (było 30.2), Elita 22.8
  (było 17.5), przejście plac–Elita 33 (było 16); klatki zadania i wszystkie punkty dostępne.
- Efekty: dym z kaptura domu zgromadzeń, reszta jak w v02 niżej.

---

# v02 (poprzednia wersja; punkty niewymienione wyżej nadal obowiązują)

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. v02 zastępuje v01 (ta sama
nazwa modelu, większa osada po uwadze właściciela „Bardzo małe, więcej domków”).

## Kit / import (Data/WorldModels, tools/kit/world_models.py)
- Nazwa modelu: `world_cult_village_01` (bez zmian), plik `v02.glb` (Y w górę, 1 jednostka = 1 stud).
  31 041 trójkątów, 39 siatek (jedna na materiał, `kult_<materiał>`), kolory płaskie, bez tekstur.
  Znacznik `world_cult_village_01__ref` (kostka 1 stud w początku układu) jak w v01; przy `world_models.py` dodać
  `'drop': ['world_cult_village_01__ref']`.
- Początek układu = środek osady na wysokości gruntu. Front (brama w palisadzie) patrzy w glTF +Z (Blender −Y).
  Całość z ziemią: x −70…70, glTF z −60…60 (Blender y), wys. do ok. 23.7 (totem na kurhanie).
  Palisada + kamienie graniczne: elipsa 132 × 108 (półosie 66 × 54). v01 miało 70 × 60.
- Grunt jest częścią modelu (`kult_trawa`, `trawa2`, `trawa_k`, `mech`, `ziemia`, `ziemia2`): wznosi się ku kurhanowi
  (+2 na tyłach), po bokach kurhanu podniesiony taras (+1.8: chata przywódcy, dom zgromadzeń), brzegi opadają 1.2 pod
  spód. Ścieżki (ziemia): od bramy do kręgu, pierścień wokół kręgu, dwie uliczki N–S (x ≈ −40 i +40), poprzeczna
  dróżka za bramą, boczne wyjścia na zachód i wschód (y ≈ +3.5, przerwy w palisadzie ok. 9 st.).
- Kurhan (większy niż w v01): środek Blender (0, 33), promienie 17 × 14, wys. 13. Wejście: wcięcie x −3.3…3.3 od
  y 16 do 26, dno schodzi 0.9 w dół, portal na y 26, ciemny otwór `kult_mrok` (bez wnętrza).
- Nowe materiały (do tablicy `MAT`): lodyga/lisc/lisc2 → Grass (rośliny), skora → Fabric, pak/pak2 → Neon (świecące
  strąki w ogródku). Pozostałe jak w v01: trawa*/mech → Grass, ziemia* → Ground, mrok → SmoothPlastic,
  k_* → Slate, belki/deski*/drzwi → Wood, strzecha* → Grass, sztandar*/znak/sznur/pioro* → Fabric,
  kosc/wosk → SmoothPlastic, metal → Metal, Neon: runa, ogien_z, ogien_f, plomyk, wnetrze, zar.
- Bez cieni (propozycja): pioro, pioro2, sznur, kosc, plomyk, ogien_z, ogien_f, runa, znak, lodyga, lisc, lisc2, pak, pak2.

## Rozkład (Blender x, y → gra x, −z)
- Krąg z ołtarzem: środek (0, 7), kamienie na promieniu 10, kosze na 13.
- Chaty-kaptury (13): zachodnia uliczka (−52, −24), (−54, −7), (−52, 16), (−25, −4), (−27, 21), (−25, −24);
  wschodnia (52, −24), (55, −8), (53, 14), (25, −5), (26, −24); przy bramie (−19, −41), (20, −39).
- Chata przywódcy (−41, 35), drzwi na SE; dom zgromadzeń (39, 31), 11 × 19, drzwi na S, ganek na dwóch słupach.
- Ogródek dziwnych roślin (−8, −30), 11 × 8, wejście od ścieżki; suszarnie (−31, 9), (31, 9), (31, −40), (−33, −38);
  ogniska (−40, −14), (40, −15) z kłodami do siedzenia.
- Brama: dwa kamienie ze znakami i sznur z amuletami na (1.5, −52.5), dwa wysokie słupy z czaszkami na końcach palisady.

## Kolory (nowe w v02)
- Łodyga #4F5E36, liście #4A3656 (fiolet) i #2F4A3A, skóra #7A6550; Neon: strąki #C8FF7A i #D08CFF.
- Reszta jak v01 (drewno #3A2A20, strzecha #5A5C46, kamień #6E7072, sztandar #33243F, znaki #9DFF8A, ogień #5CFF3A/#A050FF).

## Światła (PointLight), Blender (x, y, z) → gra (x, z, −y)
- Kosze (7) zielone #80FF59 zasięg 22 + słabsze fioletowe #B366FF zasięg 14: krąg (±10, −1.4, 5.7), (±10, 15.4, 5.7);
  podwórze przed kręgiem (−9, −24, 4.2), (6, −24, 4.4); przed chatą przywódcy (−30.5, 26.8, 7.5).
- Ogniska (2): zielone zasięg 16, (−40, −14, 1), (40, −15, 1.5). Misa na ołtarzu: zielone zasięg 18, (2.2, 7.9, 4.7).
- Drzwi chat (13): fioletowe zasięg 10 (pełna lista: wydruk `LIGHTS` z `build.py`); przywódca i dom zgromadzeń:
  fioletowe zasięg 14, (−35.6, 30.8, 5.6), (37.1, 20.1, 4.6).
- Portal kurhanu: fioletowe zasięg 12, (0, 24.8, 1.1). Totem: zielone zasięg 10, (0, 31, 19.4).
- Brama: zielone zasięg 10, (1.5, −54.5, 2.6). Ogródek: blado-zielone zasięg 12, (−8, −30, 2.5).
- Świece: kilkanaście małych (zasięg 6); w grze wystarczy 4–6. To dużo świateł: w grze proponuję zostawić kosze,
  ogniska, portal i 5–6 drzwi najbliżej ścieżek, resztę drzwi zastąpić samym Neonem.

## Efekty (programista)
- Kosze i ogniska: ParticleEmitter płomieni zielone→fioletowe (jak w v01), Rate 12 kosze / 8 ogniska.
- Ogródek: bardzo słabe zielone drobinki nad strąkami (Rate 2), opcjonalnie.
- Portal: słaba fioletowa mgiełka (Rate 2). Dym z kapturów na dachu domu zgromadzeń: szary, Rate 3.

## Kolizje
- Palisada: łańcuch pudełek wzdłuż elipsy 66 × 54 (grub. 1.2, wys. 5), przerwy przy bramie (|x − 1.5| < 7.2) i po
  bokach (y 0…8). Za kurhanem 11 kamieni granicznych: pudełka ok. 2.5 × 1.4, wys. 4–7 (przejścia między nimi zostają).
- Kurhan: elipsoida/kliny jak w v01, wcięcie wejścia przejezdne (szer. 6.6).
- Chaty: pudełko ok. 8 × 9 do wys. 3 + klin dachu; przywódca 10 × 11; dom zgromadzeń 12 × 20.
- Kamienie kręgu, ołtarz, kosze jak w v01. Suszarnie: pudełko 5.6 × 2, wys. 3.3. Ogródek: płotek jako 4 cienkie
  pudełka wys. 1.6 z przerwą od wschodu. Rośliny, sztandary, amulety, świece: bez kolizji.

## Zachowanie / NPC (balansista, programista)
- Kultyści przy rytuale w kręgu (promień 4–6 od (0, 7)); przywódca (elita) przy swojej chacie (−38, 30);
  po 2–3 przy ogniskach w uliczkach; patrol: brama → podwórze → pierścień → uliczki.
- Otwarte miejsca dla potworów: podwórze między bramą a kręgiem (ok. 25 × 30), obie uliczki, pierścień wokół kręgu.
- Wejście do kurhanu – miejsce na zadanie/loch (jak v01).

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R08: Osada Kultystów v02 (Blender, 31 041 trójkątów, ok. 132 × 108 w palisadzie): 13 chat,
  dom zgromadzeń, chata przywódcy, suszarnie, ogródek dziwnych roślin, palisada z bramą i kamienie graniczne;
  montaż `zespol/swiat/R08/osada-kultystow/v02_montaz.png`.
