# postac.popielny_arcymag: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v2 (`v2_popielny_arcymag.glb`, `v2_atlas.png`, `v2_normal.png`, `v2_mr.png`).
Źródło: `tools/postac/stroje/popielny_arcymag.py --variant v2` (zestaw `popielny_arcymag_geo/_kit/_paint` to kopia zestawu Maga Szronu v4).

## Import (Roblox)
- 7 warstw = 7 obiektów w GLB, każdy skinowany do szkieletu ciała B v3 (`tools/postac/cialo_b.py`), jeden materiał na
  warstwę, wspólny atlas 1024 + normal 1024 + MR 512 (R: sheen, pominąć; G: roughness; B: metalness).
- Akcesoria warstwowe: `L1_Spodnia` (828 tr.), `L2_Szata` (2652), `L3_Plaszcz` (2732: kapa popielna, druga warstwa
  kapy z sadzy, wysoki kołnierz), `L4_Pas` (1916: pasy, księga, fiolki, sakwa, popielne pasy), `L5_Ozdoby` (1268),
  `L6_Buty` (1244). Razem 11342 (limit 11700).
- `L5_Maska` (702) to sztywna ozdoba głowy, nie ubranie warstwowe: wagi tylko `Head`. W grze jako Accessory na
  `FaceFrontAttachment` (półmaska z kości: czoło z 5 rogami, grzbiet nosa, osłony policzków, rzemień z klamrą i dwoma
  końcami z tyłu). Oczy wolne (czoło od z≈2.80, osłony policzków od |x|≈0.40). Może kolidować z fryzurami
  zasłaniającymi czoło: przy integracji ukryć maskę albo grzywkę.
- Wysoki kołnierz jest w `L3_Plaszcz` z wagą `UpperTorso` (sztywny z tułowiem). Głowa przy skręcie szyi może zahaczać
  o przednie końce kołnierza (odstęp od głowy 0.06 w spoczynku).
- GLB bez głowy-szablonu (repo publiczne).

## Świecenie żaru (opcjonalnie, w grze)
- Layered clothing nie ma emisji: żar jest malowany w atlasie (gradient #FFD58E → #FFB35C → #A2442F → sadza na
  rąbkach, mankietach rękawów, brzegach kap, górnej krawędzi kołnierza, wypalone dziury, żarzące się pęknięcia).
- Wisior z węglem: mała część Neon (kolor #FF8A3C, Transparency 0.3, kula Ø0.12 wewnątrz węgla, ok. 0.15 studa pod
  zaczepem) + PointLight (Color #FF9A4A, Brightness 0.7, Range 5, Shadows off). W renderach to światło jest włączone.
- Kołnierz (opcjonalnie, mocniejszy podpis z kamery zza pleców): PointLight w środku kołnierza za głową, ok. 0.5
  studa nad barkami (Color #FF8A3C, Brightness 0.4, Range 4, Shadows off). Bez Neonu (zasłaniałby głowę).
- Księga i kamienie zapinek: bez światła (za dużo punktów; wystarczy malowany kamień).

## Inne
- Brak wpisów do Localization / Definitions / Config / Data (strój nie ma jeszcze id w grze). Nazwa robocza do
  katalogu strojów: pl „Popielny Arcymag”, en „Ashen Archmage”; klasa Mag (najdroższy strój maga).
- Do `docs/zespol/postac/KARTA.md` (wiersz rzeczy): `postac.popielny_arcymag` | modelarz-postaci |
  `tools/postac/stroje/popielny_arcymag*.py`; `zespol/postac/popielny_arcymag-v2` | v2 | – | do krytyka.
