# postac.pani_nocy: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v2 (`v2_pani_nocy.glb`, `v2_atlas.png`, `v2_normal.png`, `v2_mr.png`, `v2_maska.png`).
Źródło: `tools/postac/stroje/pani_nocy.py --variant v2`, `pani_nocy_paint.py` (malowanie), `pani_nocy_kit.py` (sylwetka
kobiety, włosy, broń, siodło, pomiary). Część geometrii i malowania importowana z `wladca_nocy*.py`, `uczen_akademii*.py`,
`wedrowiec.py`, `zelazny_lord_kit.py`: ich zmiana zmienia ten strój.

## Wybór wariantu
- v1a: dwa złożone skrzydła rozcięte pośrodku, najdłuższe ostrza po bokach. v1b: jeden płaszcz z najdłuższym ostrzem pośrodku.
- Wybrano v1a: sylwetka skrzydeł czyta się z kamery gracza, każda połowa idzie za swoją nogą, buty nie wchodzą w środek.
- v2: jaśniejsze karminowe szkło w oknach i ciemny rąbek (na bruku ginęła czerń), płaszcz kładziony na sylwetce kobiety, łagodne
  przejście wag (skrzydło unosi się łukiem zamiast się składać), drobniejsza koronka, okrągłe róże, lusterko i klucze na spódnicy.
- Obrazy `v1a_*` i `v1b_*` to próby kierunku, sprzed poprawek wspólnych części. `CFG` w kodzie: v2 = v1a.

## Import (Roblox)
- Model i wagi na `cialo_b`, kobieta przez `roblox_k.py` (k3) z tego samego GLB. Bez `cage_skip` i bez wycinania „box”.
- Wspólny atlas 1024 + normal 1024 + MR 512. GLB zawiera części ciała poglądowego `Body_*` (bez głowy): nie importować.
- Warstwy: `L1_Spod` 528, `L2_Gorset` 2188, `L3_Spodnica` 1328, `L4_Plaszcz` 2228, `L5_Kolnierz` 978, `L6_Buty` 1020,
  `L7_Ozdoby` 1705. Razem 9975 (limit 11700, warstwa 4000).
- BEZ kości `Cape*` i bez kołysania. Wagi płaszcza i obu spódnic przechodzą z `UpperTorso` przez `LowerTorso` na udo (i częściowo
  łydkę) swojej strony: nie zastępować ich samym `UpperTorso`, bo buty przejdą przez materiał. Lewa i prawa połowa są osobne.
- Sztywne (`rigid`): `L5_Kolnierz` (tylko `UpperTorso`). Luźne (`loose`): brak.
- Wpis `roblox_b.py`: `"pani_nocy": {"glb": "v2_pani_nocy.glb", "maps": {"color": "v2_atlas.png", "normal": "v2_normal.png",
  "mr": "v2_mr.png"}, "layers": 7, "loose": [], "fit": "strict", "rigid": ["L5_Kolnierz"], "hair": "keep"}` (kształt sprawdzić z tabelą).

## Fryzury kobiece (sprawdzone wszystkie 12, `v2_wlosy.png`; liczby = pary trójkątów)
- 0 przecięć: `hair_k_bob`, `hair_k_crown`, `hair_k_highpony`, `hair_k_chignon`, `hair_k_lowpony`, `hair_k_pixie`.
- Zostają, drobne styki: `hair_k_twinbraids` (9), `hair_k_sidebraid` (13), `hair_k_halfup` (65, końce pasm pod włosami, przy klamrze).
- Do zamiany: `hair_k_curls` (262, kołnierz ginie w lokach), `hair_k_fringe` (205, włosy przez kołnierz), `hair_k_waves`
  (113, pasmo z przodu przez kołnierz i różę).
- `HeadB.OUTFIT_STYLES` potrzebuje reguły zamiany, np. `pani_nocy = { swap = { hair_k_curls = "hair_k_crown",
  hair_k_fringe = "hair_k_chignon", hair_k_waves = "hair_k_crown" } }`.
- Włosy za łopatki (kitki, półupięcie) zasłaniają górę rozety; okna i ostrza płaszcza zostają widoczne.

## Broń i siodło (`v2_bron.png`, bryły zastępcze, nie modele z gry)
- Miecz dwuręczny i kostur: 0 przecięć. Buzdygan: głowica zagłębia się w fałdę płaszcza (30 par w spoczynku, 8 w biegu).
  Łuk i kołczan: 0 w spoczynku, w biegu róg kołczanu w uniesionym skrzydle (28).
- Broń musi wisieć ok. 1,0-1,15 studa za osią tułowia. W siodle skrzydła schodzą po bokach wierzchowca.

## Barwienia
- `v2_maska.png` (biały = kolor główny): czarny aksamit płaszcza, gorsetu, rękawów i spódnicy. Karmin, szkło, srebro, koronka, skóra i
  złoto bez zmian. Przeliczenie: `atlas * (1 - m) + atlas * (nowy / #36343B) * m`.

## Świecenie
- Brak (bez Neon i PointLight).

## Inne
- Nazwa: pl „Pani Nocy”, en „Lady of the Night”. Wspólna dla wszystkich klas, kobieta; para dla `wladca_nocy`
  (`outfit_lc_nightlord_black`): kupno jednego daje oba.
- `docs/zespol/postac/KARTA.md`: `postac.pani_nocy` | modelarz-postaci | `tools/postac/stroje/pani_nocy.py`;
  `zespol/postac/pani_nocy-v1` | v2 | podpis: płaszcz ze skrzydeł nietoperza z karminowymi oknami gotyckimi między srebrnymi żebrami
  i srebrną rozetą | do krytyka.
- Pomiary na kobiecie: 0 przecięć między częściami stroju oraz tkanin z ciałem w spoczynku, chodzie i biegu (oba kroki).
  Zostaje po 1-2 wierzchołki górnego brzegu nogawic wewnątrz `LowerTorso` (w ciele, pod częścią siedzeniową, niewidoczne).
