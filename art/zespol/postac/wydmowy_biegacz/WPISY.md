# postac.wydmowy_biegacz: wpisy do plików wspólnych

Strój „Wydmowy Biegacz” (klasa Łowca), ciało B v3. Źródło: `tools/postac/stroje/wydmowy_biegacz.py`
(+ `wydmowy_biegacz_kit.py`), wersja `v3` (z v2 <- v1a; v1b z oszczepami odrzucony: oszczepy chowają się za głową
w kamerze gracza). Build: `--variant v3`.

## Rejestr strojów (Data, wardrobe)
- id `wydmowy_biegacz`, klasa `Lowca`, 7 warstw (WrapLayer, skin na kości R15): Spodnie, Kaftan (z mankietami dawnej
  Koszuli), Kamizelka, Buty, Pas (szarfa przez pierś, naszyjnik, sakwa, sztylet, bukłak + dawne Karwasze: karwasz,
  owijacz nadgarstka, opaski), Szarfy, Luk; Zawoj = akcesorium głowy (patrz niżej). v3: z 9 do 7 warstw.
- Localization: `outfit.wydmowy_biegacz.name` PL „Wydmowy Biegacz”, EN „Dune Runner”; opis PL „Lekki strój biegacza
  pustyni: zawój z długim końcem, trzy szarfy w pasie i łuk refleksyjny.”, EN „Light desert runner's garb: a turban
  with a long tail, three waist sashes and a recurve bow.”

## Zawój = akcesorium głowy (sztywne)
- Mesh `Zawoj` (1444 tris, limit 1500) jako Accessory z MeshPart `Handle`, skin na `Head`; attachment `HatAttachment`
  (środek czapy nad głową, odstęp od szablonu głowy min. 0,04 studa). Bez emisji i sheen. v3: szeroki (2,01) i niski
  (wierzch pasm 3,42; z piórem 3,48), 4 spiralne pasma przez wierzch, ciemnoochrowy wałek przy głowie.
- Długi koniec zawoju (2,2 studa, 3 zagięte segmenty) na kości `TurbanTailL` (rodzic Head, zawias z tyłu-lewej czapy
  (0,52; 0,77; 2,72)): w spoczynku odchylony 19° w bok ku lewemu barkowi (segmenty 32°/20°/2°), koniec przy
  (1,22; 0,91; 0,69), za ramieniem i poza linią barków z kamery gracza. Kołysanie jak ClothSway (pitch do tyłu): chód
  +7°, bieg +29°, limit ok. 40° od pleców. Kąty od pleców: spoczynek 3,3°, chód 10,3°, bieg 32,3°. Jedna kość
  (zagięcia w meshu); gdyby gra miała łańcuch ClothSway, mesh da się rozpiąć na 3 kości.
- Zakrywa włosy: przy włosach-akcesoriach (Hair) trzeba je chować albo zgniatać, inaczej przebiją czapę.

## Szarfy
- Trzy końce szarf (z węzła na lewym biodrze) ważone na kość `Cape` (zawias (0; 0,55; 0,66), rodzic UpperTorso),
  wagi od z 0,30 w dół: chód 18°, bieg 45° (ta sama krzywa co peleryny ClothSway). Końce krótsze (do z -0,55), żeby
  nie łapały stopy w biegu.

## Materiały (SurfaceAppearance)
- Jeden atlas 1024: `ColorMap` (v3_atlas.png), `NormalMap` (v3_atlas_normal.png), `MetalnessMap` 512
  (v3_metal.png, metal tylko brąz/miedź), `RoughnessMap` 512 (v3_rough.png). Wypełnienie atlasu ok. 95%.
- GLB `v3_wydmowy_biegacz.glb`: tylko meshe stroju + szkielet `Armature_B`, bez ciała i bez głowy z szablonu.

## Łuk (v3)
- Łuk sztywny na `UpperTorso`, przechylony mocniej (od lewego biodra z 0,30 do prawego barku): górna kościana
  końcówka przy (-1,05; 0,60; 2,35), ok. 0,25 studa nad prawym barkiem w kamerze gracza; nie dotyka zawoju
  (dół czapy z boku z 2,71).

## Ciało B (dla `docs/DECYZJE.md`)
- Ręce ciała B wiszą ok. 0,14 studa od bioder: wszystko w pasie (szarfy, sakwa, bukłak, sztylet) jest przy bokach
  cienkie i odsunięte do przodu/tyłu; karwasz, bransolety i opaski są otwarte od wewnątrz (penannular).
- Zostaje 8 wierzchołków pachy (z 1,19-1,27, x ±0,78-0,83) w chodzie/biegu: Kaftan/ramię ciała przez Kamizelkę, to
  styk ramienia z tułowiem ciała B, zakryty rękawem (dozwolony wyjątek z briefu).

## KARTA (wiersz)
- `wydmowy_biegacz` | Łowca | v3 | 10986/11700 tris (7 warstw, max warstwa Pas 2362/4000, zawój 1444/1500) | atlas
  1024 + normal + MR 512 | przebicia: 8 wierzch. pachy | zespol/postac/wydmowy_biegacz-v3
