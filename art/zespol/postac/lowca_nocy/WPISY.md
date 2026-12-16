# postac.lowca_nocy: wpisy do plików wspólnych i uwagi do integracji

Źródła: `tools/postac/stroje/lowca_nocy.py` (stroje, malowanie, budowa, test przebić, rendery),
`tools/postac/stroje/lowca_nocy_kit.py` (zestaw ze Strażnika Lasu: siatki z UV we wzorze, atlas, AO, scena; render
Cycles CPU 1 wątek). Ciało: `tools/postac/cialo_b.py` v3.

Uruchomienie: `/tmp/bpyenv/bin/python -I tools/postac/stroje/lowca_nocy.py --templates <szablony> --out <dir> --variant v2`
(`v1a`, `v1b` też; `--only check` = same liczby i test przebić, bez renderu).

## Chusta = sztywne akcesorium głowy (nie layered clothing)
- Warstwa `Chusta` (w GLB osobny obiekt, wagi tylko `Head`) idzie do gry jako `Accessory` z `Handle` = MeshPart
  (bez skinningu), typ akcesorium twarzy/szyi (`AccessoryType.Face`; w kreatorze slot „Twarz/Szyja”, nie „Włosy”).
- Siatka jest w układzie ciała B (Blender: +Z w górę, przód −Y, środek głowy (0, 0, 2.54)). Attachment w `Handle`
  ustawić w środku głowy i nazwać `FaceCenterAttachment` (głowa-klocek ma go w tym samym miejscu).
- Górny brzeg chusty: z 2.40 z przodu, 2.47 z tyłu (oczy naklejki twarzy ok. z 2.6 zostają wolne). Najmniejszy odstęp
  od głowy 0.013 studa (v2), więc chusta nie wchodzi w głowę.
- Węzeł z tyłu głowy (z ≈ 2.3, y ≈ 0.75) i dwa luźne końce (1.5 i 1.1 studa, w lewo-w tył-w dół): fryzury
  z długim tyłem / kucykiem mogą w nie wchodzić. Proponuję: przy założonej chuście ukryć akcesoria włosów typu
  `Back` albo dać fryzurom flagę „krótkie z tyłu”.
- Końce chusty w v2 są sztywne (powiewają „na stałe”, jak na wietrze). Jeśli kiedyś mają się ruszać: dwie kości
  w `Handle` + `ClothSway` jak peleryna (poza zakresem tej rzeczy).

## Peleryna (półpłaszcz) i ClothSway
- Kość `Cape` (zawias w pasie: (0, 0.55, 0.66) w układzie ciała, rodzic `UpperTorso`), ale wagi `Cape` ma tylko część
  poniżej bioder (z < 0.30; nad nią leżą bandolier i kusza, które idą z tułowiem). `Logic/ClothSway`: pochylenie do
  18° w chodzie i do 45° w biegu (sprawdzone bez przebić w obu).
- Pas półpłaszcza nad lewym ramieniem i jego przód idą z `LeftUpperArm` (wagi do 0.95, od barku w dół), więc rękaw
  nie przebija płaszcza przy machnięciu ręką.

## Import do Roblox (v2)
- Warstwy layered: Koszula, Spodnie, Kaftan, Kubrak, Buty, Pas, Karwasze, Peleryna, Kusza (każda ≤ 4000 trójkątów);
  Chusta osobno (akcesorium, 1024 trójkąty, limit ozdoby głowy 1500). Razem 11630 (limit stroju 11700).
- `Kusza` jest w GLB jako warstwa o wagach tylko `UpperTorso` (sztywna). Można ją też dać jako `Accessory` na
  `BodyBackAttachment` (środek łoża ok. (−0.10, 0.85, 1.02) w układzie ciała) – wtedy łatwiej ją zdjąć, gdy gracz
  wyjmie kuszę do ręki.
- SurfaceAppearance (jedna na wszystkie warstwy i chustę): `v2_atlas.png` (ColorMap), `v2_atlas_normal.png`
  (NormalMap), `v2_metal.png` (MetalnessMap: 1 na srebrze i stali), `v2_rough.png` (RoughnessMap). Podgląd tylko
  z tymi czterema mapami: `v2_roblox_mapy.png`.
- GLB w repo jest bez głowy-szablonu i bez ciała (repo publiczne): tylko warstwy stroju i szkielet.

## Do rejestrów (dyrektor-tech)
- Wpis stroju w garderobie: id `lowca_nocy`, klasa Łowca, nazwa PL „Łowca Nocy”, EN „Night Hunter” (klucze
  Localization do nadania przy integracji); część „Chusta” jako osobny element garderoby (slot twarzy).
- `docs/DECYZJE.md`: „Łowca Nocy (Łowca) na ciele B v3: chusta na dolną połowę głowy to sztywne akcesorium twarzy
  (nie layered), oczy wolne (górny brzeg z ≤ 2.47); półpłaszcz z kością Cape tylko poniżej bioder.”
- `docs/zespol/postac/KARTA.md`, wiersz rzeczy: `postac.lowca_nocy` | modelarz-postaci |
  `tools/postac/stroje/lowca_nocy*.py`; `zespol/postac/lowca_nocy-vN` | v2.

## Uwaga do renderów
- Oczy na głowie w renderach to tylko podgląd naklejki twarzy (dwa ciemne owale, z 2.62), dodane, żeby było widać,
  że chusta ich nie zasłania; nie są częścią stroju ani GLB.
