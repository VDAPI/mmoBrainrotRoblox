# postac.baza_lowca: wpisy do plików wspólnych

Strój „Gajowy”: darmowy, podstawowy strój Łowcy na ciele B v3 (zastępuje `kit_hunter`). Źródła:
`tools/postac/stroje/baza_lowca.py` + `baza_lowca_paint.py` (potok i drobne części importowane z `tropiciel.py`).
Build: `--variant v2`. Rendery, GLB i mapy: `/mnt/project-files/zespol/postac/R10/baza_lowca/v2_*`.

## Rejestr strojów
- id `baza_lowca`, klasa Łowca, cena 0 (posiadany od startu). 8 warstw: Koszula, Spodnie, Kaftan, Buty, Pas, Karwasze,
  Peleryna, Kolczan. Głowa odkryta, włosów nie chowa.
- Localization: `outfit.baza_lowca.name` PL „Gajowy”, EN „Forester”; opis PL „Skórzany kaftan, zielona pelerynka
  i kołczan przy pasie. Tak zaczyna każdy łowca.”, EN „A leather coat, a green mantle and a quiver at the belt. Every
  hunter starts like this.”

## Do integracji (`roblox_b.py`)
- `glb`: `v2_baza_lowca.glb`; `maps`: `v2_atlas.png`, `v2_atlas_normal.png`, `v2_metal.png`, `v2_rough.png`.
- Sztywne: `Kolczan` (100% LowerTorso; lotki wystają za prawe ramię, jako warstwa wyszłyby z klatki). W `Karwasze`
  prawa rękawica jest odsadzoną kopią dłoni ciała B: dłoń na RightHand, mankiet na RightLowerArm.
- `Peleryna` luźna, bez kości `Cape`: pasy nad ramionami idą z UpperArm (`tropiciel.cape_w`).
- Dół kaftana i koszuli to jedna tkanina wokół obu nóg (`coat_w`): środek dzielony między nogi, bez rozcięcia z przodu.
- Kołczan leży na lędźwiach (góra ok. z 0,9): broń na plecach musi kończyć się wyżej albo iść na skos nad nim.

## KARTA (wiersz)
- `postac.baza_lowca` | modelarz-postaci | `tools/postac/stroje/baza_lowca*.py`; `zespol/postac/baza_lowca-v1` | v2 |
  czeka na krytyka
