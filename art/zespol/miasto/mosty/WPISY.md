# miasto.mosty v1: wpisy do plików wspólnych i dane do wstawienia

Źródło: `build.py` (bpy 5.3), wyjście `v01.glb` (5 węzłów głównych), rendery `v01_1..4.png`.
Uruchomienie: `python3 art/zespol/miasto/mosty/build.py --render 1,2,3,4 --samples 32` (`--lights` drukuje światła).

## Układ osi (każdy most)
- W Blenderze: +X = wschód (wzdłuż mostu, zachodni koniec przy -L/2), +Y = północ (w górę rzeki, woda płynie na -Y),
  Z w górę. W GLB (Y w górę): `(x, y, z)_Blender -> (x, z, -y)_glTF`, czyli w Roblox X = wschód, Y = wysokość,
  -Z = północ.
- Punkt zerowy: środek mostu na lustrze wody (woda = 0). Węzły leżą w GLB jeden za drugim co 125 st. na osi Z
  (jak w scenie renderu); przy wstawianiu przesunąć każdy węzeł na jego pozycję z `tools/miasto/uklad_r5.py` (B):
  pivot = środek mostu, poziom wody, obrót z listy `bridges` (Młyński -5°).
- „Front” mostu nie ma jednego kierunku; strona ozdobna z kołem wodnym (Młyński) i schodami do wody (Kupiecki) to
  -Y (w dół rzeki, na południe).

## Wymiary i wysokości przyczółków (studs; woda = 0)
| Węzeł | Nazwa | Długość × szerokość | Zachód (z) | Wschód (z) | Kanał (szer. wody) | Najwyżej pomost | Trójkąty | Światła |
|---|---|---|---|---|---|---|---|---|
| `city_bridge_merchant_01` | Most Kupiecki | 44 × 18 (z wykuszami 25) | 4 (Wyspa) | 3 (rynek) | 28 (mury bulwaru x = ±14) | 6,1 (garb) | 6 344 / 10 000 | 6 |
| `city_bridge_royal_01` | Most Królewski | 56 × 14 | 14 (wysoki brzeg) | 4 (Wyspa) | 28 (±14) | 14 | 7 708 / 8 000 | 6 |
| `city_bridge_castle_01` | Most Zamkowy | 66 × 12 (brama 19) | 14 (pod zamkiem) | 4 | 44 (±22) | 14 (wieżyczki do 37) | 7 304 / 8 000 | 6 |
| `city_bridge_mill_01` | Most Młyński | 72 × 16 (koło do -Y 13,7) | 5 | 3 | 50 (±25) | 6,5 | 6 150 / 8 000 | 6 |
| `city_bridge_mage_01` | Most Maga | 66 × 7 | 14 (brzeg stawu) | 22 (Skała Maga) | 51 (brzeg x = -28, skała x = +23) | 22 | 7 276 / 8 000 | 6 |

Odstępstwa od listy `bridges` (uklad_r5.py, B): Most Kupiecki ma 18 szerokości zamiast 14 (warunek UKLAD §6),
długości bez zmian. Profil pomostów:
- **Kupiecki**: łagodny garb 4 → 6,1 → 3; trzy łuki odcinkowe (5,5 / 10 / 5,5), dwa filary z wykuszami po obu
  stronach (ławka + latarnia w każdym), dwa kramy na szczycie garbu (zwężają jezdnię do 11,6), schody do wody
  po stronie -Y przy wschodnim przyczółku (pomost cumowniczy na z 0,45).
- **Królewski**: na wysokim brzegu podest z = 14 (x -28..-14), potem pomost opada 14 → 7,5 (x -14..18, ok. 11,5°),
  na Wyspę schodzą schody (środek, 7 stopni po 0,5) i dwie rampy po bokach (x 18..28, 7,5 → 4). Cztery posągi
  strażników na filarach (x = ±4,75), cztery chorągwie na filarach i dwie na masztach przy zachodnim końcu.
- **Zamkowy**: brama z dwiema okrągłymi wieżyczkami (stożki łupkowe do z 37) na wysokim brzegu x -31,5..-26,5,
  przejazd 7,2 × 8,4; wiadukt opada stale 14 → 4 (x -22..33, ok. 10°), cztery smukłe łuki ostrołukowe, blanki.
- **Młyński**: drewniany pomost z = 6,5 na czterech kamiennych filarach (x = ±5, ±15), kamienne przyczółki-rampy
  (zachód 5 → 6,5, wschód 6,5 → 3). Koło wodne osobnym węzłem `city_bridge_mill_01_anim_wheel` (pivot na osi:
  x 10, y -11,4, z 3,4 w Blenderze; promień 4,6; obraca się wokół lokalnej osi Y Blendera = osi północ-południe),
  śluza z zastawką i kołowrotem po stronie +Y między filarami -15 i -5.
- **Maga**: z brzegu stawu (14) pomost wznosi się łukiem do 20 nad wodą (pięć łuków po 8,6, filary 1,4), cztery
  stopnie na skałę (22), brama runiczna z dwoma obeliskami (x 29). Runy #7FB8FF na balustradzie (świecąca linia
  na poręczy, romby na cokole po obu stronach).

## Teren pod mosty (dla `teren-kompozytor` / `TownTerrain`)
- Woda na z = 0, mury bulwaru w liniach kanału z tabeli; brzegi na wysokościach „zachód / wschód”.
- Przyczółki i ich masyw sięgają z = -3 (pod dno); część mostu na lądzie (podest Królewskiego, brama Zamkowego,
  końcówka Maga na skale) jest pełnym blokiem do z = -3: teren może przez nią przechodzić.
- Kupiecki: miejsce na schody do wody przy wschodnim murze, strona -Y (x 12..14, y -9..-17).
- Młyński: koryto pod kołem (x 4..16, y -8..-17) bez wokseli wody wyżej niż z = 0,5, żeby łopatki były widoczne.

## Światła (PointLight; empties `<węzeł>_light_NN`, współrzędne Blendera względem pivotu)
Ciepłe: kolor 255,186,110, Range 20, Brightness 2,2. Most Maga: 127,184,255 (#7FB8FF), Range 18–20, Brightness 1,6–1,8.
- Kupiecki: wykusze (-6,8, ±11,6, 11,4) i (6,8, ±11,6, 11,1); pylony rynku (21,1, ±8,6, 6,6).
- Królewski: latarnie na postumentach (4,8, ±4,9, 10,9); pylony Wyspy (27,2, ±6,4, 7,6); słupy na podeście (-21, ±5,8, 20).
- Zamkowy: wieżyczki filarów (-10,5, ±4,2, 13,0) i (10,5, ±4,2, 9,1); brama (-25,4, ±4,5, 18,4).
- Młyński: pylony przyczółków (-24,1, -8,1, 10,1), (24,1, 8,1, 10,1); słupy (-10, ±6,6, 9,6), (10, 6,6, 9,6),
  nad kołem (10, -9,1, 9,6).
- Maga: kryształy na filarach (-18,3, 3,2, 20,4), (-8,3, -3,2, 22,2), (1,7, 3,2, 24,0), (11,7, -3,2, 25,2);
  obeliski bramy (29, ±3, 30,6).

## Materiały i nazwy
- Siatki `<węzeł>_<część>__<MateriałRoblox>`, jedna siatka = jeden materiał (Slate, Cobblestone, Limestone dla
  posągów, Wood, WoodPlanks, Fabric, SmoothPlastic, Neon dla szkła latarni i run, Grass dla mchu). Brak tekstur.
- Kolory z `docs/wyglad/STYL.md`; jedyny nowy kolor to runy #7FB8FF z briefu.

## Wpisy do plików wspólnych (do przeniesienia przez Producenta)
- `docs/DECYZJE.md`: „miasto.mosty v1: Most Kupiecki 44 × 18 (zamiast 14 w `bridges`), z wykuszami 25; pozostałe
  mosty w wymiarach z układu B. Woda w mieście na z = 0, brzegi 3 / 4 / 14, Skała Maga 22.”
- `docs/zespol/miasto/KARTA.md` (budżety): „Most: ≤ 8 000 trójkątów (Kupiecki ≤ 10 000), ≤ 6 PointLight.”
- Koło Młyńskiego wymaga skryptu obrotu (np. tag `SpinY` w kliencie, ok. 0,25 obr./s); brak w kodzie.
