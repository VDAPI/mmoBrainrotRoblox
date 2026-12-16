# postac.uczen_akademii: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v2 (`v2_uczen_akademii.glb`, `v2_atlas.png`, `v2_normal.png`, `v2_mr.png`).
Źródło: `tools/postac/stroje/uczen_akademii.py --variant v2` (zestaw `uczen_akademii_geo/_kit/_paint` to zestaw
Popielnego Arcymaga v4; w `_kit` dodane tylko parametry `tgt`/`dist` w `closeup_render` dla zbliżenia pleców).

## Wybór wariantu
- v1a (bordo + pergamin + brąz + mosiądz, kwadratowa klapa kołnierza z herbem na plecach) wybrany zamiast v1b
  (butelkowa zieleń, zaokrąglony szpic kołnierza): zieleń za blisko Strażnika Lasu i lasów na mapie, klapa z herbem
  dodaje drugi znak czytelny z tyłu.
- v2 = v1a + poprawki z własnej oceny (rubryka §5): zwoje dłuższe i rozłożone wachlarzem nad lewym barkiem
  (z kamery 1x wychodzą poza obrys), tuba na mapy z ciemnej skóry dla kontrastu, pas torby jako czysta przekątna
  przez pierś (v1 łamał się w zygzak), większa plakietka, kliny spódnicy widoczne, 0 przebić.

## Import (Roblox)
- 7 obiektów w GLB, każdy skinowany do szkieletu ciała B v3 (`tools/postac/cialo_b.py`), jeden materiał na warstwę,
  wspólny atlas 1024 + normal 1024 + MR 512 (R: sheen, pominąć; G: roughness; B: metalness).
- Akcesoria warstwowe: `L1_Spodnia` (792 tr.), `L2_Szata` (2240), `L3_Plaszcz` (3172), `L4_Pas` (1857),
  `L5_Ozdoby` (172), `L6_Buty` (952). Razem z piórem 9285 (limit 11700), każda warstwa < 4000.
- `L5_Pioro` (100) to sztywna ozdoba głowy, nie ubranie warstwowe: wagi tylko `Head`. W grze jako Accessory na
  `RightEarAttachment` (albo `HairAttachment` z przesunięciem): pióro wsunięte za prawe ucho (ok. 165° od przodu, na
  wysokości 2.40 względem środka ciała B), stosina przy głowie, chorągiewka 0.70 studa w górę i do tyłu. Może
  kolidować z fryzurami zakrywającymi uszy: przy integracji przesunąć o grubość fryzury albo ukryć przy hełmach.
- Torba ze zwojami (w `L4_Pas`) jest sztywna z `UpperTorso` (wszystkie wierzchołki wagą 1): zwoje sięgają do ok.
  z 3.0 (wysokość czubka głowy) po lewej stronie głowy. Jeśli w grze warstwa ma za duży zasięg klatki, można ją
  wydzielić jako osobne Accessory na `BodyBackAttachment` (bez zmiany kształtu; GLB ma ją w `L4_Pas`).
- Pas torby (`strap_main`) idzie przez lewy bark (wagi `UpperTorso`), od pasa w dół `UpperTorso`/`LowerTorso`.
- Kołnierz C (stójka) wagą `UpperTorso`; kapa A i kołnierz B tą samą funkcją wag (barki częściowo z ramieniem), więc
  nie rozjeżdżają się w ruchu.
- GLB bez głowy-szablonu (repo publiczne).

## Świecenie
- Brak (bez Neon, bez PointLight). Ciepły akcent to malowany lak pieczęci i wstążki (#A2442F) oraz mosiądz.

## Inne
- Brak wpisów do Localization / Definitions / Config / Data (strój nie ma jeszcze id w grze). Nazwa robocza do
  katalogu strojów: pl „Uczeń Akademii”, en „Academy Student”; klasa Mag, strój startowy.
- Do `docs/zespol/postac/KARTA.md` (wiersz rzeczy): `postac.uczen_akademii` | modelarz-postaci |
  `tools/postac/stroje/uczen_akademii*.py`; `zespol/postac/uczen_akademii-v1` | v2 | – | do krytyka.
