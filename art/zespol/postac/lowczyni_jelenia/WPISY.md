# postac.lowczyni_jelenia: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v2 (`v2_lowczyni_jelenia.glb`, `v2_atlas.png`, `v2_normal.png`, `v2_mr.png`, `v2_maska.png`).
Źródło: `tools/postac/stroje/lowczyni_jelenia.py --variant v2`, `lowczyni_jelenia_paint.py` (malowanie), `lowczyni_jelenia_kit.py`
(sylwetka kobiety, włosy, broń, siodło). Część geometrii i malowania importowana z `uczen_akademii*.py`, `wedrowiec.py`,
`wilcza_skora.py`, `wladca_nocy*.py`, `zimowe_swieto.py`: ich zmiana zmienia ten strój.

## Wybór wariantu
- v1a: poroże na wieńcu z kory i jarzębiny. v1b: poroże na rzeźbionym jarzmie na barkach, na głowie sam wieniec.
- Wybrano v1a: z kamery gracza poroże stoi czysto nad głową; w v1b chowało się za głową i czytało jak uszy.
- v2: węższy płaszcz i rękawy, grubsze poroże bez przewężeń, lustro jako jasne serce (brązowy ogonek robił z niego pierścień),
  guziki z poroża zamiast kołka, krótszy tył spódnicy (łydka przechodziła przez nią w biegu), nogawki kryją kolano w siodle,
  góra rękawa trzyma się barku (przy strzale wychodziła przez płaszcz na łopatkach).
- `--variant v1a|v1b` daje dziś układ poroża na poprawionej reszcie; obrazy `v1a_*`, `v1b_*` są sprzed poprawek.

## Import (Roblox)
- Model i wagi na `cialo_b`, kobieta przez `roblox_k.py` (k3) z tego samego GLB. Bez `cage_skip` i bez wycinania „box”.
- Wspólny atlas 1024 + normal 1024 + MR 512. GLB zawiera części ciała poglądowego `Body_*` (bez głowy): nie importować.
- Warstwy: `L1_Spodnia` 1364, `L2_Kaftan` 1400, `L3_Spodnica` 1168, `L4_Skora` 2064, `L5_Pas` 1171, `L6_Buty` 1376, `L7_Rece` 834,
  `L8_Wieniec` 2168. Razem 11545 (limit 11700).
- Sztywne (`rigid`): `L8_Wieniec` (tylko `Head`).
- Luźne (`loose`): `L3_Spodnica`, `L4_Skora` (wiszą obok ciała). Bez kości `Cape`: płaszcz idzie z `UpperTorso` i ramionami, poły
  spódnicy z udami; `ClothSway` niepotrzebny.
- `L5_Pas` obejmuje pas, nóż z poroża, sakwę z ziołami, jarzębinę, kościane wisiorki i naszyjnik.
- Broń na plecach (łuk 4,1, długi łuk 5,1, ciężka kusza, kołczan): 0 par z płaszczem i porożem w spoczynku, chodzie i biegu
  (`v2_bron.png`; broń zastępcza w wymiarach z gry).
- Poroże wystaje ok. 1,7 studa nad wieniec i ma ok. 3 studs rozpiętości: sprawdzić plakietkę z nazwą nad głową i kadr portretu.

## Fryzury kobiece (sprawdzone wszystkie 12, `v2_wlosy.png`)
- Wieniec leży na włosach: przy żadnej nie ma łysego paska, nie ukrywać fryzur. Obowiązkowych zamian: brak.
- Zalecana zamiana: `hair_k_highpony` na `hair_k_lowpony` (kitka opada przez tylną jarzębinę i liście wieńca, 134 pary).
- `hair_k_halfup`, `hair_k_curls`, `hair_k_waves` wchodzą końcami we włos płaszcza (149, 44 i 44 pary), z kamery niewidoczne;
  `hair_k_fringe` i `hair_k_waves` zasłaniają pręgę na plecach. Podpis (poroże) zostaje.

## Barwienia
- `v2_maska.png` (biały = kolor główny): wełna spódnicy. Skóra jelonka, kaftan, len, poroże i czerwona nić bez zmian.
  Przeliczenie: `atlas * (1 - m) + atlas * (nowy / #54432F) * m`.

## Świecenie
- Brak (bez Neon i PointLight).

## Inne
- Nazwa: pl „Łowczyni Jelenia”, en „Stag Huntress”. Klasa Łowca, kobieta, ok. 1500.
- `docs/zespol/postac/KARTA.md`: `postac.lowczyni_jelenia` | modelarz-postaci | `tools/postac/stroje/lowczyni_jelenia.py`;
  `zespol/postac/lowczyni_jelenia-v1` | v2 | podpis: jasne poroże owinięte czerwoną nicią na wieńcu z kory i jarzębiny, krótki płaszcz
  z cętkowanej skóry jelonka z jasnym lustrem | do krytyka.
- Znane styki (`v2_pomiary.json`): ciało i buty przez spódnicę, baskinę i płaszcz: 0 punktów w spoczynku, chodzie, biegu i siodle.
  Punkty stroju w ciele na kobiecie: 25 / 25 / 31, ukryte (pachy pod płaszczem, krocze, wnętrze butów).
  W siodle rękojeść noża wchodzi w biodro. Karwasz dotyka pasa i baskiny w spoczynku (po 8 par, za ręką).
