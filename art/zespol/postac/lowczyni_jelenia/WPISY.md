# postac.lowczyni_jelenia: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v3 (`v3_lowczyni_jelenia.glb`, `v3_atlas.png`, `v3_normal.png`, `v3_mr.png`, `v3_maska.png`).
Źródło: `tools/postac/stroje/lowczyni_jelenia.py --variant v3`, `lowczyni_jelenia_paint.py` (malowanie), `lowczyni_jelenia_kit.py`
(sylwetka kobiety, włosy, broń, siodło). Część geometrii i malowania importowana z `uczen_akademii*.py`, `wedrowiec.py`,
`wilcza_skora.py`, `wladca_nocy*.py`, `zimowe_swieto.py`: ich zmiana zmienia ten strój.

## Wybór wariantu
- v1a: poroże na wieńcu z kory i jarzębiny. v1b: poroże na rzeźbionym jarzmie na barkach, na głowie sam wieniec.
- Wybrano v1a: z kamery gracza poroże stoi czysto nad głową; w v1b chowało się za głową i czytało jak uszy.
- v2: węższy płaszcz i rękawy, grubsze poroże bez przewężeń, lustro jako jasne serce (brązowy ogonek robił z niego pierścień),
  guziki z poroża zamiast kołka, krótszy tył spódnicy (łydka przechodziła przez nią w biegu), nogawki kryją kolano w siodle,
  góra rękawa trzyma się barku (przy strzale wychodziła przez płaszcz na łopatkach).
- v3 (szlif po krytyku): tył baskiny jednym prostym kawałkiem w płytkie V, niżej o ok. 0,17, bez tłoczeń; połowy spódnicy zachodzą na siebie
  z tyłu (lewa na prawą); poły z przodu bliżej ud, jasna podszewka; rękojeść noża trzyma się pasa, pochwa zgina się z udem; zioła na łodyżkach;
  cholewa zachodzi na but, but malowany od nowa; lewy rękaw do nadgarstka; karczek płaszcza wyżej o 0,075; spodnie nie wychodzą przez spódnicę.
- `--variant v1a|v1b` daje dziś układ poroża na poprawionej reszcie; obrazy `v1a_*`, `v1b_*` są sprzed poprawek.

## Import (Roblox)
- Model i wagi na `cialo_b`, kobieta przez `roblox_k.py` (k3) z tego samego GLB. Bez `cage_skip` i bez wycinania „box”.
- Wspólny atlas 1024 + normal 1024 + MR 512. GLB zawiera części ciała poglądowego `Body_*` (bez głowy): nie importować.
- Warstwy: `L1_Spodnia` 1364, `L2_Kaftan` 1400, `L3_Spodnica` 1168, `L4_Skora` 2064, `L5_Pas` 1201, `L6_Buty` 1432, `L7_Rece` 834,
  `L8_Wieniec` 2168. Razem 11631 (limit 11700).
- Sztywne (`rigid`): `L8_Wieniec` (tylko `Head`).
- Luźne (`loose`): `L3_Spodnica`, `L4_Skora` (wiszą obok ciała). Bez kości `Cape`: płaszcz idzie z `UpperTorso` i ramionami, poły
  spódnicy z udami; `ClothSway` niepotrzebny.
- `L5_Pas` obejmuje pas, nóż z poroża, sakwę z ziołami, jarzębinę, kościane wisiorki i naszyjnik.
- Broń na plecach (łuk 4,1, długi łuk 5,1, ciężka kusza, kołczan): 0 par z płaszczem i porożem w spoczynku, chodzie i biegu
  (`v3_bron.png`; broń zastępcza w wymiarach z gry).
- Poroże wystaje ok. 1,7 studa nad wieniec i ma ok. 3 studs rozpiętości: sprawdzić plakietkę z nazwą nad głową i kadr portretu.

## Wpis `OUTFITS` (`tools/postac/roblox_b.py`)
```python
    "lowczyni_jelenia": {
        "glb": "v3_lowczyni_jelenia.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Spodnia", "L2_Kaftan", "L3_Spodnica", "L4_Skora", "L5_Pas", "L6_Buty", "L7_Rece"],
        "loose": ["L3_Spodnica", "L4_Skora"],
        "fit": "strict",
        # the wreath with the antlers: rigid on the head (Head weights only); it lies on the hair, no "hood"
        "rigid": ["L8_Wieniec"],
    },
```
- Sprawdzony na kopii narzędzi: `roblox_k.py --outfits lowczyni_jelenia` daje 7 warstw i część sztywną, 0 punktów poza klatką w każdej warstwie.
- Zawiasy (`swing`), `glow`, `extract`, `cage_skip`, `hood`: brak. Nic w stroju się nie kołysze; wisiorki poroża są sztywne z wieńcem.

## Fryzury kobiece (sprawdzone wszystkie 12, `v3_wlosy.png`)
- Wieniec leży na włosach: przy żadnej nie ma łysego paska, nie ukrywać fryzur. Obowiązkowych zamian: brak.
- Zalecana zamiana: `hair_k_highpony` na `hair_k_lowpony` (kitka opada przez tylną jarzębinę i liście wieńca, 134 pary). `HeadB.OUTFIT_STYLES`
  zna dziś tylko `only` i `never` (ukrywa włosy), zamiana wymaga nowej reguły; bez niej fryzurę zostawić.
- `hair_k_halfup`, `hair_k_curls`, `hair_k_waves` stykają się z włosem płaszcza (149, 53 i 44 pary), z kamery niewidoczne;
  `hair_k_fringe` i `hair_k_waves` zasłaniają pręgę na plecach. Podpis (poroże) zostaje.

## Barwienia
- `v3_maska.png` (biały = kolor główny): wełna spódnicy. Skóra jelonka, kaftan, len, poroże i czerwona nić bez zmian.
  Przeliczenie: `atlas * (1 - m) + atlas * (nowy / #54432F) * m`.

## Świecenie
- Brak (bez Neon i PointLight).

## Inne
- Nazwa: pl „Łowczyni Jelenia”, en „Stag Huntress” (klucz `cosmetic.outfit_b_lowczyni_jelenia` w `pl.luau` i `en.luau`, dziś go nie ma). Klasa Łowca, kobieta, ok. 1500.
- `docs/zespol/postac/KARTA.md`: `postac.lowczyni_jelenia` | modelarz-postaci | `tools/postac/stroje/lowczyni_jelenia.py`;
  `zespol/postac/lowczyni_jelenia-v1` | v3 | podpis: jasne poroże owinięte czerwoną nicią na wieńcu z kory i jarzębiny, krótki płaszcz
  z cętkowanej skóry jelonka z jasnym lustrem | do krytyka.
- Znane styki (`v3_pomiary.json`): ciało i buty przez spódnicę, baskinę i płaszcz: 0 punktów w spoczynku, chodzie, biegu i siodle.
  Punkty stroju w ciele na kobiecie: 27 / 26 / 33 / 33 (spoczynek, chód, bieg, drugi krok), siodło 92; ukryte (pachy pod płaszczem,
  krocze, wnętrze butów). Nóż: 0. Karwasz dotyka pasa (8 par) i baskiny (16 par) w spoczynku, rękawiczka pasa (4 pary), za ręką.
  Skóra lewego przedramienia: 14 promieni w drugim kroku biegu, 10 przy strzale (v2: 75 i 72).
  Przy naciągniętym łuku na lewym barku płaszcza widać wąską szparę w futrze (była też w v2).
