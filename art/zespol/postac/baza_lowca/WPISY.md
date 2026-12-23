# postac.baza_lowca: wpisy do plików wspólnych

Strój „Gajowy”: darmowy, podstawowy strój Łowcy na ciele B v3 (zastępuje `kit_hunter`). Źródła:
`tools/postac/stroje/baza_lowca.py` + `baza_lowca_paint.py` (potok i drobne części importowane z `tropiciel.py`).
Build: `--variant v3`. Rendery, GLB i mapy: `/mnt/project-files/zespol/postac/R10/baza_lowca/v3_*`.

## Rejestr strojów
- id `baza_lowca`, klasa Łowca, cena 0 (posiadany od startu). 8 warstw: Koszula, Spodnie, Kaftan, Buty, Pas, Karwasze,
  Peleryna, Kolczan. Głowa odkryta, włosów nie chowa.
- Localization: `outfit.baza_lowca.name` PL „Gajowy”, EN „Forester”; opis PL „Skórzany kaftan, zielona pelerynka
  i kołczan przy pasie. Tak zaczyna każdy łowca.”, EN „A leather coat, a green mantle and a quiver at the belt. Every
  hunter starts like this.”

## Do integracji (`roblox_b.py`)
- `glb`: `v3_baza_lowca.glb`; `maps`: `v3_atlas.png`, `v3_atlas_normal.png`, `v3_metal.png`, `v3_rough.png`.
- Sztywne: `Kolczan` (100% LowerTorso; lotki wystają za prawe ramię, jako warstwa wyszłyby z klatki). W `Karwasze`
  prawa rękawica jest odsadzoną kopią dłoni ciała B: dłoń na RightHand, mankiet na RightLowerArm.
- `Peleryna` luźna, bez kości `Cape`: pasy nad ramionami idą z UpperArm (`tropiciel.cape_w`).
- Dół kaftana i koszuli to jedna tkanina wokół obu nóg (`coat_w`): środek dzielony między nogi, bez rozcięcia z przodu.
- Kołczan leży na lędźwiach (góra ok. z 0,85, tył do y ok. 0,95): łuk na plecach na skos od prawego barku do lewego
  biodra, środek na y ok. 0,98; kusza kolbą w dół, y ok. 1,12. Tak nic się nie przecina (`v3_wlosy_bron.png`).
- Prawe ramię może iść do tyłu do ok. 55 stopni (bieg w podglądzie: 45, odstęp 0,12). Przy 60 rękawica dotyka strzał:
  sprawdzić animacje biegu i ataku w Studio.

## KARTA (wiersz)
- `postac.baza_lowca` | modelarz-postaci | `tools/postac/stroje/baza_lowca*.py`; `zespol/postac/baza_lowca-v1` | v3 |
  czeka na krytyka

## Integracja R10 (2026-12-23)
- Model bez zmian (v3). Zamach prawej ręki do tyłu: 45 stopni odstęp od strzał 0,122, 60 stopni 0,014 (22 przecięcia), 75 stopni 314 przecięć.
  Nowe ruchy umiejętności (`Data/SkillKeys`) cofają prawą rękę mocniej, ale prawie zawsze wysoko, nad strzałami (góra strzał z 1,11). Nisko
  i blisko strzał idzie tylko „Nurkuj” (`falconDive`, klatki 5–6: 50–51 stopni, ręka w dół): tam i w klipie biegu może je
  musnąć. Obejrzeć w Studio; kołczan zostaje, gdzie właściciel go zaakceptował.
