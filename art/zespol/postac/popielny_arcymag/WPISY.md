# postac.popielny_arcymag: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v3 (`v3_popielny_arcymag.glb`, `v3_atlas.png`, `v3_normal.png`, `v3_mr.png`).
Źródło: `tools/postac/stroje/popielny_arcymag.py --variant v3` (zestaw `popielny_arcymag_geo/_kit/_paint` wywodzi się
z zestawu Maga Szronu v4; krój v3 jest własny: asymetryczna kapa, tył szaty w 3 językach, księga za prawym biodrem).

## Import (Roblox)
- 7 warstw = 7 obiektów w GLB, każdy skinowany do szkieletu ciała B v3 (`tools/postac/cialo_b.py`), jeden materiał na
  warstwę, wspólny atlas 1024 + normal 1024 + MR 512 (R: sheen, pominąć; G: roughness; B: metalness).
- Akcesoria warstwowe: `L1_Spodnia` (828 tr.), `L2_Szata` (2652), `L3_Plaszcz` (2732: asymetryczna kapa popielna,
  druga warstwa kapy z sadzy, wysoki kołnierz), `L4_Pas` (2190: pasy, księga z łańcuchami, fiolki, sakwa, 4 popielne
  pasy), `L5_Ozdoby` (1268), `L6_Buty` (1244). Razem z maską 11606 (limit 11700), każda warstwa < 4000.
- `L5_Maska` (692) to sztywna ozdoba głowy, nie ubranie warstwowe: wagi tylko `Head`. W grze jako Accessory na
  `FaceFrontAttachment` (półmaska z kości: czoło z 3 dużymi i 2 małymi rogami, grzbiet nosa, osłony policzków,
  jeden cienki rzemień z okrągłą klamrą z tyłu). Oczy wolne. Może kolidować z fryzurami zasłaniającymi czoło: przy
  integracji ukryć maskę albo grzywkę.
- Wysoki kołnierz jest w `L3_Plaszcz` z wagą `UpperTorso` (sztywny z tułowiem).
- Księga (w `L4_Pas`) ma wagi spódnicy szaty w swoim środku (porusza się z połą, nie z pasem); łańcuchy też.
- GLB bez głowy-szablonu (repo publiczne).

## Świecenie (Neon + jedno PointLight)
- Layered clothing nie ma emisji: żar jest malowany w atlasie. Hierarchia: najszerszy i najjaśniejszy pas żaru na
  górnej krawędzi kołnierza i dolnym rąbku szaty (głębokość 0.24 studa); mankiety i brzegi kap ok. 45% węższe i
  z przerwami.
- PointLight (jedyne w stroju): w kołnierzu za głową, ok. (0, 0.40, 2.12) względem środka ciała B (ok. 0.4 studa nad
  barkami), Color #FF8A3C, Brightness 0.4, Range 4, Shadows off. Część-nośnik bez Neonu (zasłaniałaby głowę),
  przyspawana do UpperTorso.
- Neon 1: węgiel wisiora: kula Ø0.14, Color #FF8A3C, Material Neon, ok. 0.17 studa pod zaczepem wisiora, z przodu
  węgla; weld do UpperTorso. Bez światła.
- Neon 2: kamień na okładce księgi: kula Ø0.10, Color #FF8A3C, Material Neon, na środku płomiennej zapinki okładki
  (tył prawego biodra, ok. 0.8 studa pod pasem); weld do LowerTorso (w renderach skinowany jak księga). Bez światła.
- W renderach Neon to emisyjne kule spoza GLB (nie liczone do trójkątów); w `v3_roblox_mapy.png` są wyłączone.

## Inne
- Brak wpisów do Localization / Definitions / Config / Data (strój nie ma jeszcze id w grze). Nazwa robocza do
  katalogu strojów: pl „Popielny Arcymag”, en „Ashen Archmage”; klasa Mag (najdroższy strój maga).
- Do `docs/zespol/postac/KARTA.md` (wiersz rzeczy): `postac.popielny_arcymag` | modelarz-postaci |
  `tools/postac/stroje/popielny_arcymag*.py`; `zespol/postac/popielny_arcymag-v3` | v3 | – | do krytyka.
