# postac.lowca_nocy: wpisy do plików wspólnych i uwagi do integracji

Źródła: `tools/postac/stroje/lowca_nocy.py` (stroje, malowanie, budowa, test przebić, rendery),
`tools/postac/stroje/lowca_nocy_kit.py` (zestaw ze Strażnika Lasu: siatki z UV we wzorze, atlas, AO, scena; render
Cycles CPU 1 wątek). Ciało: `tools/postac/cialo_b.py` v3.

Uruchomienie: `/tmp/bpyenv/bin/python -I tools/postac/stroje/lowca_nocy.py --templates <szablony> --out <dir> --variant v2`
(`v1a`, `v1b`, `v2`, `v3` też; `--only check` = same liczby i test przebić, bez renderu). Aktualna wersja: **v3**.

## Chusta = akcesorium głowy (nie layered clothing)
- Warstwa `Chusta` (w GLB osobny obiekt) idzie do gry jako `Accessory` z `Handle` = MeshPart, typ akcesorium
  twarzy/szyi (`AccessoryType.Face`; w kreatorze slot „Twarz/Szyja”, nie „Włosy”). Od v3 kołnierz, fałdy, trójkąt
  i węzeł mają wagi tylko `Head`, a dwa luźne końce są skinowane do własnych kości (niżej) – MeshPart ze skinningiem
  i dwiema `Bone` w `Handle`.
- Siatka jest w układzie ciała B (Blender: +Z w górę, przód −Y, środek głowy (0, 0, 2.54)). Attachment w `Handle`
  ustawić w środku głowy i nazwać `FaceCenterAttachment` (głowa-klocek ma go w tym samym miejscu).
- Górny brzeg chusty (v3, łamany): z 2.45 na grzbiecie nosa, 2.37 po bokach, 2.44 z tyłu (oczy naklejki twarzy ok.
  z 2.6 zostają wolne). Najmniejszy odstęp od głowy 0.013 studa, więc chusta nie wchodzi w głowę.
- Węzeł z tyłu głowy (z ≈ 2.3, y ≈ 0.71) i dwa luźne końce (v3: 1.8 i 1.4 studa, w dół, lekko w lewo): fryzury
  z długim tyłem / kucykiem mogą w nie wchodzić. Proponuję: przy założonej chuście ukryć akcesoria włosów typu
  `Back` albo dać fryzurom flagę „krótkie z tyłu”.

## Końce chusty: kości `ScarfTailL` i `ScarfTailR` (v3) – jak gra ma je pochylać
- Dwie kości, rodzic `Head`, zawias w węźle: `ScarfTailL` (długi koniec, 1.8) w (0.21, 0.77, 2.26), `ScarfTailR`
  (krótki, 1.4) w (0.13, 0.78, 2.23) w układzie ciała B (Blender: +Z w górę, przód −Y; w GLB/Roblox: +Y w górę, przód
  −Z). Wagi: od węzła rosną do 1 na pierwszej ćwierci długości końca, dalej koniec idzie w całości z kością.
- W spoczynku (pochylenie 0) końce wiszą ze skosem ok. 8–9° od pleców (i 14–19° w lewo), 0.09 studa od płaszcza.
- Gra obraca obie kości wokół osi poprzecznej postaci (oś X ciała, w prawo), dodatni kąt = koniec unosi się
  od pleców do tyłu, tak samo jak `Cape` w `Logic/ClothSway`. Proponowany wzór (klient, co klatkę, wygładzony
  sprężyną jak peleryna): kąt `ScarfTailL = 7° · min(1, speed / walkSpeed)
  + 22° · clamp((speed − walkSpeed) / (runSpeed − walkSpeed), 0, 1)`, `ScarfTailR` to samo + 2° w biegu (końce się
  rozchodzą). Łącznie od pleców: spoczynek ~8°, chód ~15° (+7°), bieg ~38–39° (+29° / +31°). Do tego lekkie
  falowanie ±3° (sinus ok. 1.5 Hz, przesunięty w fazie między końcami), żeby nie stały sztywno.
- Sprawdzone w renderach i w teście przebić (chód +7°, bieg +29° / +31°): 0 przebić; najmniejszy odstęp od płaszcza,
  kuszy i bandoliera 0.141 w chodzie i 0.029 w biegu (najbliżej górnego końca łuku kuszy). Kąt ponad ~45° w biegu
  może zahaczyć o łuk kuszy – w `ClothSway` ograniczyć do 40°.

## Zmiany v3 (po krytyku v2 = 3.8)
- Podeszwy: cała podeszwa ciemny brąz #2A211B (jasny prostokąt to była podeszwa ciała prześwitująca przez podeszwę
  stroju – ta leżała 0.004 pod nią; teraz 0.02, pięta szersza, wyspa podeszwy obejmuje wszystkie ściany podeszwy).
- Końce chusty dłuższe o 0.3, wiszą 0.09 od płaszcza, na kościach (sekcja wyżej); trójkąty wzięte z Pasa
  (2368 → 1964: mniej segmentów pasa, sakw, fiolek, noża i bandoliera).
- Chusta: łamany górny brzeg (nos 2.45, boki 2.37, tył 2.44), wałek brzegu gruby z tyłu, cienki z przodu; zamiast
  trzech równych pasów dwie skośne fałdy różnej grubości (szeroka płaska wysoko po lewej, wąska gruba nisko).
- Srebro #C9CED6 tylko na wąskim połysku, reszta ciemniej do #6E737A na krawędziach, metal 1, szorstkość 0.35;
  stal i oksydowana stal łuku tak samo (bez bieli); nity i guzy malowane na skórze szare z ciemnym obrysem;
  fiolki ok. 30% mniej nasycone.
- Bandolier 0.17 (było 0.13), skóra #7A5A3C; 7 noży ze stalowymi ostrzami (bez pochew), 2 na odcinku pleców.
- Rękawy: pikowanie w romby nad łokciem, szew z przodu, owalna łata na łokciu ze srebrnym ściegiem i przetarciem,
  zmarszczki w zgięciu, cień nad mankietem. Granat płaszcza ciemniejszy (#27334C).

## Peleryna (półpłaszcz) i ClothSway
- Kość `Cape` (zawias w pasie: (0, 0.55, 0.66) w układzie ciała, rodzic `UpperTorso`), ale wagi `Cape` ma tylko część
  poniżej bioder (z < 0.30; nad nią leżą bandolier i kusza, które idą z tułowiem). `Logic/ClothSway`: pochylenie do
  18° w chodzie i do 45° w biegu (sprawdzone bez przebić w obu).
- Pas półpłaszcza nad lewym ramieniem i jego przód idą z `LeftUpperArm` (wagi do 0.95, od barku w dół), więc rękaw
  nie przebija płaszcza przy machnięciu ręką.

## Import do Roblox (v3)
- Warstwy layered: Koszula, Spodnie, Kaftan, Kubrak, Buty, Pas, Karwasze, Peleryna, Kusza (każda ≤ 4000 trójkątów);
  Chusta osobno (akcesorium, 1164 trójkąty, limit ozdoby głowy 1500). Razem 11366 (limit stroju 11700).
- `Kusza` jest w GLB jako warstwa o wagach tylko `UpperTorso` (sztywna). Można ją też dać jako `Accessory` na
  `BodyBackAttachment` (środek łoża ok. (−0.10, 0.85, 1.02) w układzie ciała) – wtedy łatwiej ją zdjąć, gdy gracz
  wyjmie kuszę do ręki.
- SurfaceAppearance (jedna na wszystkie warstwy i chustę): `v3_atlas.png` (ColorMap), `v3_atlas_normal.png`
  (NormalMap), `v3_metal.png` (MetalnessMap: 1 na srebrze i stali), `v3_rough.png` (RoughnessMap; srebro 0.35).
  Podgląd tylko z tymi czterema mapami: `v3_roblox_mapy.png`. Srebro w atlasie ma kolor #C9CED6 z ciemniejszymi
  krawędziami (#6E737A) i nigdzie nie jest jaśniejsze – połysk daje metaliczność.
- GLB w repo jest bez głowy-szablonu i bez ciała (repo publiczne): tylko warstwy stroju i szkielet.

## Do rejestrów (dyrektor-tech)
- Wpis stroju w garderobie: id `lowca_nocy`, klasa Łowca, nazwa PL „Łowca Nocy”, EN „Night Hunter” (klucze
  Localization do nadania przy integracji); część „Chusta” jako osobny element garderoby (slot twarzy).
- `docs/DECYZJE.md`: „Łowca Nocy (Łowca) na ciele B v3: chusta na dolną połowę głowy to sztywne akcesorium twarzy
  (nie layered), oczy wolne (górny brzeg z ≤ 2.47); półpłaszcz z kością Cape tylko poniżej bioder.”
- `docs/zespol/postac/KARTA.md`, wiersz rzeczy: `postac.lowca_nocy` | modelarz-postaci |
  `tools/postac/stroje/lowca_nocy*.py`; `zespol/postac/lowca_nocy-vN` | v3.
- `docs/DECYZJE.md` (v3): „Łowca Nocy: końce chusty na dwóch kościach `ScarfTailL/R` (rodzic Head), gra pochyla je
  z prędkością jak pelerynę (chód ~15°, bieg ~38° od pleców, limit 40°).”

## Uwaga do renderów
- Oczy na głowie w renderach to tylko podgląd naklejki twarzy (dwa ciemne owale, z 2.62), dodane, żeby było widać,
  że chusta ich nie zasłania; nie są częścią stroju ani GLB.
