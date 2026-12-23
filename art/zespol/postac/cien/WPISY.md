# postac.cien: wpisy do plików wspólnych i uwagi do integracji

Wersja do integracji: **v2** (`tools/postac/stroje/cien.py --variant v2` + `cien_kit.py`; broń i fryzury:
`cien_wlosy.py`). Ciało: `tools/postac/cialo_b.py` v3. Rendery i GLB: `/mnt/project-files/zespol/postac/R13/cien/`.

## Strój
Przerobiony stary skin `outfit_lc_shade_night` (każda klasa, 500 Odłamków). Id, źródło i nazwy zostają. Podpis: spiczasty
kaptur załamany nad karkiem i długi śliwkowy szal z dwoma postrzępionymi końcami. Ze starego stroju zostają: ciemny
kaptur, fioletowe owijki i pas, skrzyżowane pasy na piersi. Bez peleryny i chusty na twarzy (to ma Łowca Nocy).

## Warianty
- **v1a** kaptur ze szpicem zwisającym nad karkiem, węzeł szala na karku. Wybrany.
- **v1b** szeroki kaptur opadający na bok, węzeł na lewym barku. Z kamery gracza kaptur jest gładką kopułą. Odpadł.
- **v2** = v1a z plisami zbiegającymi się w szpic, zagięciem w poprzek, dopasowanymi butami i pasami nad kurtą. Rendery
  v1a powstały przed tymi zmianami; dziś `--variant v1a` daje te same bryły co v2.

## Import (Roblox)
- 7 warstw, jeden atlas 1024 + normal 1024 + MR 512 (G szorstkość, B metal). GLB zawiera części ciała poglądowego
  `Body_*` (bez głowy): nie importować.
- **`L3_Kaptur`: sztywna ozdoba głowy** (`rigid`, wagi tylko `Head`, `HatAttachment`), poniżej limitu 1500 trójkątów.
- **`L4_Szal`**: dwa zwoje i węzeł mają wagi `UpperTorso`; końce to osobne części na kościach `SzalL1-3` i `SzalR1-3`.
  Do gry: `extract` każdego końca (3 kości = jedna część) + `swing` z zawiasem na górze, jak koniec chusty Łowcy Nocy.
  Zawiasy w układzie ciała B: lewy (0,20, 0,72, 1,74), prawy (0,06, 0,72, 1,74). Z jednym zawiasem koniec nie wygnie się
  tak jak na renderze; fala i plisy są w samej geometrii.
- `L2_Kurta`: warstwa luźna (`loose`), dół rozcięty z przodu. Folgi na prawym barku mają wagi `UpperTorso` + `RightUpperArm`.
- **Włosy**: kaptur chowa całą fryzurę (jak hełm Żelaznego Lorda), ukryć też inne ozdoby głowy. Twarz odsłonięta do brwi.
  Lamówka kaptura jest 0,18 studa przed twarzą, środek kaptura co najmniej ok. 0,02 od głowy.
- Broń na plecach leży w y 0,98: w spoczynku nie tnie końców szala. W biegu końce unoszą się i mogą ją przeciąć.
  Szpic kaptura sięga y 1,27 na wysokości z 2,6-3,1: broń trzymana pionowo pośrodku pleców wejdzie w niego.

## Barwienia (`v2_maska.png`, 1024)
Białe = śliwkowa tkanina: szal, owijki, szarfa, podszewka kurty, rękojeść sztyletu (baza #624C74). Reszta bez zmian. Stare
kolory `shade_ash`, `shade_crimson`, `shade_forest` da się z niej zrobić.

## Rejestry
- `Data/Cosmetics`: `outfit_lc_shade_night` dostaje `{ bodyB = "cien" }`; brief podaje cenę 500, w kodzie jest dziś 1200: do rozstrzygnięcia.
- `OUTFITS` w `tools/postac/roblox_b.py`: `glb`, `maps`, `layers`, `rigid`, `extract`, `swing` jak wyżej.
- Localization: bez nowych kluczy. Ikona `kosmetyki/outfit_lc_shade_night` do ponownego renderu.
- Neon / PointLight: brak.
- `docs/zespol/postac/KARTA.md`: `postac.cien` | modelarz-postaci | `tools/postac/stroje/cien.py`; `zespol/postac/cien-v1`
  | v2 | – | do krytyka.

## v3 (szlif przy integracji R13, 2026-12-23; wariant domyślny, v2 odtwarza `--variant v2`)
- Krawędź kaptura 0,13 wyżej, spokojniejszy obrys, 0,065 od głowy, matowa wełna z widocznym splotem, marszczenia pod szpicem. Śliwka
  #54425F (było #624C74), owijki o ton ciemniejsze od szala. Pasy na plecach 0,028 bliżej ciała. Oba końce szala schodzą na prawo, po
  jednej stronie broni. 10 431 trójkątów (jak v2).
- Zawiasy końców: lewy (0,16, 0,72, 1,74), prawy (0,06, 0,72, 1,74); w grze każdy koniec to jedna część, `amp` 0,75 i 0,85.
- 6 punktów luźnych końców owijek poza klatką, do 0,22 studa. Włosy: `hood`, `hair = "none"`. Cena 500. Maska: `v3_maska.png`.
