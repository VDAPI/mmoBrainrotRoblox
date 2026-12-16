# postac.wydmowy_biegacz: wpisy do plików wspólnych

Strój „Wydmowy Biegacz” (klasa Łowca), ciało B v3. Źródło: `tools/postac/stroje/wydmowy_biegacz.py`
(+ `wydmowy_biegacz_kit.py`), wariant wybrany `v2` (z v1a; v1b z oszczepami odrzucony: oszczepy chowają się za głową
w kamerze gracza).

## Rejestr strojów (Data, wardrobe)
- id `wydmowy_biegacz`, klasa `Lowca`, warstwy: Koszula, Spodnie, Kaftan, Kamizelka, Buty, Karwasze, Pas, Szarfy, Luk
  (warstwy ubioru, skin na kości R15), Zawoj (akcesorium głowy, patrz niżej).
- Localization: `outfit.wydmowy_biegacz.name` PL „Wydmowy Biegacz”, EN „Dune Runner”; opis PL „Lekki strój biegacza
  pustyni: zawój z długim końcem, trzy szarfy w pasie i łuk refleksyjny.”, EN „Light desert runner's garb: a turban
  with a long tail, three waist sashes and a recurve bow.”

## Zawój = akcesorium głowy (sztywne)
- Mesh `Zawoj` (1308 tris, limit 1500) jako Accessory z MeshPart `Handle`, skin na `Head`; attachment `HatAttachment`
  (środek czapy nad głową, odstęp od szablonu głowy min. 0,052 studa). Bez emisji i sheen.
- Długi koniec zawoju na kości `TurbanTailL` (rodzic Head, zawias przy lewym tyle głowy z 2,72): kołysanie jak
  ClothSway: chód +7°, bieg +29°, limit ok. 40° od pleców. Zmierzone kąty od pleców: spoczynek 10,7°, chód 17,7°,
  bieg 39,7°.
- Zakrywa włosy: przy włosach-akcesoriach (Hair) trzeba je chować albo zgniatać, inaczej przebiją czapę.

## Szarfy
- Trzy końce szarf (z węzła na lewym biodrze) ważone na kość `Cape` (zawias (0; 0,55; 0,66), rodzic UpperTorso),
  wagi od z 0,30 w dół: chód 18°, bieg 45° (ta sama krzywa co peleryny ClothSway). Końce krótsze (do z -0,55), żeby
  nie łapały stopy w biegu.

## Materiały (SurfaceAppearance)
- Jeden atlas 1024: `ColorMap` (v2_atlas.png), `NormalMap` (v2_atlas_normal.png), `MetalnessMap` 512
  (v2_metal.png, metal tylko brąz/miedź), `RoughnessMap` 512 (v2_rough.png). Wypełnienie atlasu 94,8%.
- GLB `v2_wydmowy_biegacz.glb`: tylko meshe stroju + szkielet `Armature_B`, bez ciała i bez głowy z szablonu.

## Ciało B (dla `docs/DECYZJE.md`)
- Ręce ciała B wiszą ok. 0,14 studa od bioder: wszystko w pasie (szarfy, sakwa, bukłak, sztylet) jest przy bokach
  cienkie i odsunięte do przodu/tyłu; karwasz, bransolety i opaski są otwarte od wewnątrz (penannular).
- Zostaje 8 wierzchołków pachy (z 1,19-1,27, x ±0,78-0,83) w chodzie/biegu: Kaftan/ramię ciała przez Kamizelkę, to
  styk ramienia z tułowiem ciała B, zakryty rękawem (dozwolony wyjątek z briefu).

## KARTA (wiersz)
- `wydmowy_biegacz` | Łowca | v2 | 10562/11700 tris (max warstwa 1680/4000, zawój 1308/1500) | atlas 1024 + normal
  + MR 512 | przebicia: 8 wierzch. pachy | zespol/postac/wydmowy_biegacz-v2
