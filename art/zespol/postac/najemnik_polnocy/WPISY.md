# postac.najemnik_polnocy: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v2 (`v2_najemnik_polnocy.glb`, `v2_atlas.png`, `v2_normal.png`, `v2_mr.png`).
Źródło: `tools/postac/stroje/najemnik_polnocy.py` (+ `_geo`, `_kit`, `_paint`; zestaw z Maga Szronu v4),
`/tmp/bpyenv/bin/python -I tools/postac/stroje/najemnik_polnocy.py --templates <szablony> --out <dir> --variant v2`.

## Import (Roblox)
- 6 warstw = 6 obiektów w GLB, każdy skinowany do szkieletu ciała B v3 (`tools/postac/cialo_b.py`), tylko kości R15
  (bez kości `Cape`), jeden materiał na warstwę, wspólny atlas 1024 + normal 1024 + MR 512 (R: sheen – pominąć,
  G: roughness, B: metalness). GLB bez głowy-szablonu (repo publiczne).
- Warstwy jako akcesoria warstwowe (trójkąty v2 w `v2_pomiary.json`): `L1_Spodnia` (tunika, rękawy, spodnie),
  `L2_Lamelka` (lamelka + 4 nabiodrki), `L3_Plaszcz` (płaszcz, futrzana narzutka, kołnierz, kryza), `L4_Pas`,
  `L5_Ozdoby`, `L6_Buty`. Każda < 4000.
- Warstwa luźna (`OUTFITS[..]["loose"]` w `tools/postac/roblox_b.py`): `L3_Plaszcz` (płaszcz do łydek, poniżej bioder
  ważony jak spódnica: idzie z nogami; narzutka na barkach ma wagi ramion po bokach). Tunika (`L1_Spodnia`) ma
  rozcięcie z przodu i z tyłu, nabiodrki ważone jak poły.
- Części sztywne (gdy przy integracji okaże się, że warstwowe się rozjeżdżają): w `L4_Pas` toporek (`axe_*`) i nóż
  (`knife_*`) mają stałe wagi tułowia – w grze najprościej jako Accessory na `WaistFrontAttachment` (toporek z prawej,
  nóż z lewej); w `L5_Ozdoby` zapinka-czaszka (`clasp_*`, `skull*`, `chain_clasp_*`) i naszyjnik (`neck_thong`,
  `fang_*`, `bead_*`) mają wagę `UpperTorso` = Accessory na `NeckAttachment`.
- ClothSway (gdy będzie): płaszcz pochylać ok. 15° w chodzie i do 35° w biegu (poniżej pasa); narzutka i kryza bez
  ruchu.

## Światło / efekty
- Brak (strój nie świeci; bez Neon i PointLight).

## Inne
- Brak wpisów do Localization / Definitions / Config / Data (strój nie ma jeszcze id w grze). Nazwa robocza do
  katalogu strojów: pl „Najemnik Północy”, en „Northern Mercenary”; klasa Wojownik.
- Bez krwi i ran: czaszka wilka jest kością (jasna kość, ciemne oczodoły), kły naszyjnika też.
