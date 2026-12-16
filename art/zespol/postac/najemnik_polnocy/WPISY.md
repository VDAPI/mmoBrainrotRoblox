# postac.najemnik_polnocy: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v6 (`v6_najemnik_polnocy.glb`, `v6_atlas.png`, `v6_normal.png`, `v6_mr.png`).
Źródło: `tools/postac/stroje/najemnik_polnocy.py` (+ `_geo`, `_kit`, `_paint`; zestaw z Maga Szronu v4),
`/tmp/bpyenv/bin/python -I tools/postac/stroje/najemnik_polnocy.py --templates <szablony> --out <dir> --variant v6` (v6 domyslnie).

## Import (Roblox)
- 6 warstw = 6 obiektów w GLB, każdy skinowany do szkieletu ciała B v3 (`tools/postac/cialo_b.py`), tylko kości R15
  (bez kości `Cape`), jeden materiał na warstwę, wspólny atlas 1024 + normal 1024 + MR 512 (R: sheen – pominąć,
  G: roughness, B: metalness). GLB bez głowy-szablonu (repo publiczne).
- Warstwy jako akcesoria warstwowe (trójkąty v5 w `v5_pomiary.json`): `L1_Spodnia` (tunika, rękawy, spodnie),
  `L2_Lamelka` (lamelka + 4 nabiodrki `tasset_0..3`: para z przodu, para z tyłu; v1–v4 opisywały je raz jako 6, raz
  jako 4 – prawdziwa liczba to 4, w v1–v4 wszystkie nazywały się `tasset_0.0` przez błąd w skrypcie, od v5 `tasset_0..3`), `L3_Plaszcz` (płaszcz, futrzana narzutka, kołnierz, kryza; v3: łeb wilczej skóry `pelt_head` i uszy `pelt_ear_*` na kołnierzu z tyłu), `L4_Pas`,
  `L5_Ozdoby`, `L6_Buty`. Każda < 4000.
- Warstwa luźna (`OUTFITS[..]["loose"]` w `tools/postac/roblox_b.py`): `L3_Plaszcz` (płaszcz do łydek, poniżej bioder
  ważony jak spódnica: idzie z nogami; narzutka na barkach ma wagi ramion po bokach). Tunika (`L1_Spodnia`) ma
  rozcięcie z przodu i z tyłu, nabiodrki ważone jak poły.
- Części sztywne (gdy przy integracji okaże się, że warstwowe się rozjeżdżają): w `L4_Pas` toporek (`axe_*`) i nóż
  (`knife_*`) mają stałe wagi tułowia – w grze najprościej jako Accessory na `WaistFrontAttachment` (toporek z prawej,
  nóż z lewej); w `L5_Ozdoby` zapinka-czaszka (`clasp_*`, `skull*`, `chain_clasp_*`) i naszyjnik (`neck_thong`,
  `fang_*`, `bead_*`) mają wagę `UpperTorso` = Accessory na `NeckAttachment`.
- v3, części sztywne do ewentualnego wydzielenia: łeb wilczej skóry z uszami (`pelt_head`, `pelt_ear_L/R`, waga
  `UpperTorso`) = Accessory na `NeckAttachment` przesunięty do tyłu (uszy ~0.3 studa nad kołnierzem za głową; gdy
  głowa w grze się obraca, sprawdzić czy uszy nie wchodzą w tył głowy); luźne końce owijaczy (`wrap_end_*`,
  `wrap_end_ring_*`) mają wagę `*LowerArm` (idą z przedramieniem).
- v4: łeb wilczej skóry ~1.4x większy (`pelt_head`), uszy (`pelt_ear_L/R`) ~0.45 studa nad kołnierzem, nadal
  waga `UpperTorso` (Accessory jak wyżej; przy obrocie głowy sprawdzić odstęp uszu od tyłu głowy, w spoczynku
  odsunięte o 0.04). Nowe części: `back_clump_*` (7 kęp futra na dolnej krawędzi narzutki z tyłu, wagi narzutki,
  `L3_Plaszcz`), `clasp_rim` (miedziany rant tarczy zapinki, `UpperTorso`, `L5_Ozdoby`, idzie razem z zapinką na
  `NeckAttachment`). Trójkąty v4: 11488 (L3 3468, L5 2646), 0 przebić.
- v5: `back_clump_*` usunięte. Postrzępiony brzeg narzutki z tyłu (6 kosmyków) jest częścią siatki `mantle` (bez
  nowych części, te same wagi). Nowe części: `arm_strand_0..2` (3 pasma futra z barków na ramiona, `L3_Plaszcz`;
  przy narzutce wagi narzutki, ku końcowi do 50% `LeftUpperArm`/`RightUpperArm`, idą z ramieniem). Łeb wilczej
  skóry `pelt_head` ma wymodelowany pysk (wystaje ~0.22 studa w tył i w dół, +1 rząd siatki), uszy `pelt_ear_L/R`
  ~0.1 niżej i odchylone 15° do tyłu; dalej waga `UpperTorso` (Accessory na `NeckAttachment` jak wyżej). Futro
  narzutki, kołnierza i łba cieniowane gładko (bez ostrych krawędzi w GLB). Trójkąty v5 i przebicia: patrz
  `v5_pomiary.json` (L3 3420, razem 11440, 0 przebić w spoczynku, chodzie i biegu).
- v6: `arm_strand_0..2` usunięte (ich trójkąty poszły na 2 dodatkowe rzędy siatki `mantle` na łuku barków).
  Brzeg narzutki z tyłu przecięty na nowo w tej samej siatce `mantle` (6 kosmyków 0.08–0.30, dwa w jednej kępie,
  płaska luka; kolumny siatki przesunięte na plecy, bez nowych części i wag). `pelt_head` bez zmian w siatce
  (tylko jasny kolor łba w atlasie), dalej waga `UpperTorso` (Accessory na `NeckAttachment`). Trójkąty v6: 11540
  (L3 3520, reszta jak v5), 0 przebić w spoczynku, chodzie i biegu (`v6_pomiary.json`).
- ClothSway (gdy będzie): płaszcz pochylać ok. 15° w chodzie i do 35° w biegu (poniżej pasa); narzutka i kryza bez
  ruchu.

## Światło / efekty
- Brak (strój nie świeci; bez Neon i PointLight).

## Inne
- Brak wpisów do Localization / Definitions / Config / Data (strój nie ma jeszcze id w grze). Nazwa robocza do
  katalogu strojów: pl „Najemnik Północy”, en „Northern Mercenary”; klasa Wojownik.
- Bez krwi i ran: czaszka wilka jest kością (jasna kość, ciemne oczodoły), kły naszyjnika też.
