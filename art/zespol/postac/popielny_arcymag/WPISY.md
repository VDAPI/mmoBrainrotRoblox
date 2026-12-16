# postac.popielny_arcymag: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v4 (`v4_popielny_arcymag.glb`, `v4_atlas.png`, `v4_normal.png`, `v4_mr.png`).
Źródło: `tools/postac/stroje/popielny_arcymag.py --variant v4` (zestaw `popielny_arcymag_geo/_kit/_paint` wywodzi się
z zestawu Maga Szronu v4; krój v4 jest własny: szata zapinana na skos lewy bark → prawe biodro, rozcięcie z prawego
przodu, pas z bandaży, asymetryczna kapa, tył w 3 językach, księga za prawym biodrem).

## Import (Roblox)
- 7 warstw = 7 obiektów w GLB, każdy skinowany do szkieletu ciała B v3 (`tools/postac/cialo_b.py`), jeden materiał na
  warstwę, wspólny atlas 1024 + normal 1024 + MR 512 (R: sheen, pominąć; G: roughness; B: metalness).
- Akcesoria warstwowe: `L1_Spodnia` (828 tr.), `L2_Szata` (2752: szata zapinana na skos), `L3_Plaszcz` (2732:
  asymetryczna kapa, druga warstwa kapy, wysoki kołnierz), `L4_Pas` (2030: pas z bandaży z węzłem, księga na 2
  łańcuchach, 2 fiolki i sakwa za lewym biodrem, 4 popielne pasy), `L5_Ozdoby` (1298: wisior, 3 zapinki-płomienie na
  skosie, karwasze, pierścienie), `L6_Buty` (1244). Razem z maską 11302 (limit 11700), każda warstwa < 4000.
- `L5_Maska` (418) to sztywna ozdoba głowy, nie ubranie warstwowe: wagi tylko `Head`. W grze jako Accessory na
  `FaceFrontAttachment`: symetryczna maska z kości na górną połowę twarzy (2 otwory na oczy, grzbiet brwi i nosa),
  2 rogi od skroni do tyłu i w górę (lewy dłuższy), cienki rzemień z tyłu. Bez wewnętrznych ścian (zwrócone do głowy),
  krawędzie mają grubość. Może kolidować z fryzurami na czoło: przy integracji ukryć maskę albo grzywkę.
- Wysoki kołnierz jest w `L3_Plaszcz` z wagą `UpperTorso` (sztywny z tułowiem).
- Księga (w `L4_Pas`) ma wagi spódnicy szaty w swoim środku (porusza się z połą); łańcuchy też.
- GLB bez głowy-szablonu (repo publiczne).

## Świecenie (tylko Neon, bez PointLight)
- Layered clothing nie ma emisji: żar jest malowany w atlasie. Hierarchia: pełny pas #FFB35C tylko na górnej
  krawędzi kołnierza i rąbku szaty; brzegi kap, przody poły i mankiety: cienkie tlenie #A2442F z przerwami co
  0.3–0.5 studa; zewnętrze kołnierza to spękany popiół z pojedynczymi punktami żaru.
- PointLight: brak (v3 miał jedno w kołnierzu; v4 usunięte).
- Neon 1: węgiel wisiora: kula Ø0.14, Color #FF8A3C, Material Neon, na lewej piersi ok. (0.40, -0.62, 1.27) względem
  środka ciała B; weld do UpperTorso.
- Neon 2: kamień na okładce księgi: kula Ø0.16, Color #FF8A3C, Material Neon, na środku płomiennej zapinki okładki
  (prawy tył biodra, ok. z = -1.1 względem środka ciała B); weld do LowerTorso (w renderach skinowany jak księga).
- W renderach Neon to emisyjne kule spoza GLB (nie liczone do trójkątów); w `v4_roblox_mapy.png` są wyłączone.

## Inne
- Brak wpisów do Localization / Definitions / Config / Data (strój nie ma jeszcze id w grze). Nazwa robocza do
  katalogu strojów: pl „Popielny Arcymag”, en „Ashen Archmage”; klasa Mag (najdroższy strój maga).
- Do `docs/zespol/postac/KARTA.md` (wiersz rzeczy): `postac.popielny_arcymag` | modelarz-postaci |
  `tools/postac/stroje/popielny_arcymag*.py`; `zespol/postac/popielny_arcymag-v4` | v4 | – | do krytyka.
