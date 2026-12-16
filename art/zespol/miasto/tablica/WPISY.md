# miasto.tablica: wpisy do plików wspólnych (v2)

Model: `art/zespol/miasto/tablica/v02.glb` (Y w górę, 1 jednostka = 1 stud, 40 siatek `<część>__<MateriałRoblox>`).
Budżet: **6 950 trójkątów** (limit 6 000, podniesiony do 7 000 dla v2), **2 PointLight** (limit 2), bez tekstur.
v2 względem v1: poroże w 2 tonach kości (łopaty #CDBFA3, nasada #8C7A5E) z grubymi fazowanymi łopatami, zaokrąglona
głowa łosia nosem w dół zamiast czaszki-klocka; skóry z zarysem łap i ciemniejszym brzegiem; róg myśliwski na słupku
stojaka; gont w 3 odcieniach z ciemnym okapem; czerwona pieczęć na dużym kontrakcie. Pozycja stóp Dalibora bez zmian.
Układ modelu (glTF): front tablicy (karteczki, lampiony, schody) do **−Z** (= +Y w Blenderze), jak slot
`city_questboard_01`. Początek układu: oś tablicy, y = 0 na bruku u stopy schodów. Taras z tablicą: wierzch y = 1.5
(3 stopnie po 0.5), boki x ±5.6, z od −2.2 (przód) do +3.6 (tył). Rynek opada lekko do przodu i w stronę Dalibora
(−x, ok. 0.5 niżej); za tarasem skarpa trawy z kamieniami w górę o ok. 7.5 studa (do z ≈ +17). Poroże do y = 18.7.
Obwiednia glTF: x −21.8…11.7, y −1.5…18.7, z −8.0…8.7.

## 1. Slot i ustawienie (`src/shared/Logic/TownGen/Props.luau` → `questBoard`, `src/shared/Data/Kit.luau`)
- Model jest większy od starej tablicy (cała scena z miejscem Dalibora), więc nie pasuje do `fit = "height", size = 8.3`.
  W `Data/Kit.luau` nie ma trybu „bez skalowania”, więc skala 1:1 przez wysokość obwiedni (bruk → czubek poroża,
  z fundamentami −1.5…18.7 = 20.2):
  ```lua
  ["prop:questBoard"] = { fit = "height", size = 20.2, default = { fixed("city_questboard_01", 0) } }, -- miasto.tablica v2: whole place incl. Dalibor's spot, 1:1
  ```
  Jeśli `beginProp` sadza obwiednię na gruncie (dół = −1.5), przesunięcie pionowe w `bp:beginProp("prop:questBoard", 0, 0, -0.1, …)`
  zmień na `-1.5`, żeby y = 0 modelu wypadło na bruku.
- Pivot = punkt `city.npcs.questboard` (28, −68), `facing = 180` bez zmian. Wtedy punkt modelu glTF (x, y, z) leży
  w świecie w `(28 − x, h + y, −68 − z)`.
- Stare klocki w `questBoard` (słupy, deska, daszek, karteczki, Neon latarni) znikają razem ze slotem; `bp:light(3.4, 6, −1.6, …)`
  zastępują 2 światła z p. 3.

## 2. Łowczy Dalibor (`src/shared/Data/Town/npcExtra.luau` → `huntmaster`)
- **Stopy Dalibora (v2 bez zmian): w modelu glTF `(−12.0, −0.61, −4.0)`** (Blender `(−12, 4, −0.61)`), na ubitej ziemi przed
  pniem, tyłem do stojaka ze skórami. W v2 model nie ma żadnej figury w tym miejscu (zastępczy NPC z renderów v1
  usunięty), więc NPC z gry stoi na pustym placu ubitej ziemi. Przy pivocie z p. 1 to świat **(40, −64)**, czyli obecny spot: bez zmiany
  `x`, `z`. Wysokość: bruk z `TownTerrain` (model zakłada tam bruk ok. 0.6 poniżej stopy schodów tablicy).
- `facing = 200` może zostać (patrzy na rynek, lekko w stronę tablicy).

## 3. Światła (2 PointLight, kolor 255,186,110), pozycje w układzie modelu glTF
| Światło | Pozycja (x, y, z) | Brightness / Range |
|---|---|---|
| lampion lewy (od strony Dalibora, prawy patrząc z rynku) | (−5.15, 8.05, −2.15) | 1.4 / 16 |
| lampion prawy | (5.15, 8.05, −2.15) | 1.4 / 16 |
Neon: `okna__Neon` (#FFB35C, szkło obu lampionów). Brak ognia i dymu.

## 4. Kolizja
- Taras, schody i murki z klocków gry (taras 11.2 × 5.8 na wys. 1.5, 3 stopnie po 0.5, głęb. 0.9, szer. 4.2), słupy
  tablicy (0.75 × 0.75, x ±4, z +0.95), pień (r 1.1, wys. 1.6), beczka (r 0.8, wys. 2), stojak ze skórami (2 słupki).
- Siatki dekoracyjne bez kolizji: karteczki, poroże, gont, skóry, lina, trawa, kamienie skarpy (`CanCollide = false`).
- Skarpa za tarasem to w modelu tylko kamienie i kępki; sam grunt (wzniesienie ~7.5 studa za tablicą, spadek rynku
  do przodu i w lewo) musi dać `TownTerrain` / `miasto.uklad`, inaczej tylny krawężnik tarasu zawiśnie nad bruki.

## 5. docs (SESJE / DECYZJE / PROGRESS)
- DECYZJE: „Tablica pod Porożem (miasto.tablica v2) zastępuje slot `city_questboard_01`: cała scena (taras, tablica
  z porożem łosia, 2 lampiony, miejsce Łowczego Dalibora) w skali 1:1, pivot w punkcie `npcs.questboard`.”
- SESJE: „miasto.tablica v2: art/zespol/miasto/tablica/ (build.py, v02.glb, v02_1..3.png, WPISY.md); poprawki krytyka v1:
  poroże 2 tony + głowa łosia, skóry z łapami, róg na stojaku, gont 3 odcienie, pieczęć.”
