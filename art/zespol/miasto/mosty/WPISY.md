# miasto.mosty v03: wpisy do plików wspólnych i dane do wstawienia

Źródło: `build.py` (bpy 5.3), wyjście `v03.glb` (5 węzłów głównych), rendery `v03_1..4.png` (v01, v02 zostają do porównania). v03 (R07, uwaga
właściciela): Most Kupiecki bez dwóch kramów na garbie; reszta wszystkich pięciu mostów jak w v02.
Uruchomienie: `python3 art/zespol/miasto/mosty/build.py --render 1,2,3,4 --samples 32` (`--lights` drukuje światła, `--parts`
trójkąty na siatkę).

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
| `city_bridge_merchant_01` | Most Kupiecki | 44 × 18 (z wykuszami 25) | 4 (Wyspa) | 3 (rynek) | 28 (mury bulwaru x = ±14) | 8 (garb) | 8 594 / 10 000 | 6 |
| `city_bridge_royal_01` | Most Królewski | 56 × 14 | 14 (wysoki brzeg) | 4 (Wyspa) | 28 (±14) | 14 | 7 880 / 8 000 | 6 |
| `city_bridge_castle_01` | Most Zamkowy | 66 × 12 (brama 19) | 14 (pod zamkiem) | 4 | 44 (±22) | 14 (wieżyczki do 42) | 7 976 / 8 000 | 6 |
| `city_bridge_mill_01` | Most Młyński | 72 × 16 (koło do -Y 13,7) | 5 | 3 | 50 (±25) | 6,5 | 7 844 / 8 000 | 6 |
| `city_bridge_mage_01` | Most Maga | 66 × 7 | 14 (brzeg stawu) | 22 (Skała Maga) | 51 (brzeg x = -28, skała x = +23) | 22 | 7 632 / 8 000 | 6 |

Odstępstwa od listy `bridges` (uklad_r5.py, B): Most Kupiecki ma 18 szerokości zamiast 14 (warunek UKLAD §6),
długości bez zmian. Profil pomostów:
- **Kupiecki** (v03): garb 4 → 8 → 3; trzy łuki (4,5 / 12 / 4,5; środkowy z wierzchołkiem na 6,0), filary
  x -9,5..-6 i 6..9,5 z wykuszami po obu stronach (ławka + latarnia w każdym), pełna attyka 1,2 (+ daszek 0,2)
  z cokołem i pilastrami, jezdnia z kostki ok. 1,5 w trzech odcieniach na ciemnej fudze (v03: bez kramów, kostka
  i pilastry także tam, gdzie stały), schody do wody po stronie -Y przy
  wschodnim przyczółku (pomost cumowniczy na z 0,45).
- **Królewski**: na wysokim brzegu podest z = 14 (x -28..-14), potem pomost opada 14 → 7,5 (x -14..18, ok. 11,5°),
  na Wyspę schodzą schody (środek, 7 stopni po 0,5) i dwie rampy po bokach (x 18..28, 7,5 → 4). Cztery posągi
  strażników na filarach (x = ±4,75, v02: skala 1,3, ok. 7 nad cokołem), chorągwie 6,1 na filarach i 8,1 na
  masztach 13,5 przy zachodnim końcu, złote słońce na zworniku środkowego łuku po obu stronach.
- **Zamkowy**: brama z dwiema okrągłymi wieżyczkami (v02: stożki łupkowe do z 42) na wysokim brzegu
  x -31,5..-26,5, mur bramy do z 27, przejazd 7,2 × 10,3 (od pomostu do wierzchołka łuku) z opuszczoną do połowy
  kratą broną w kamiennych prowadnicach; wiadukt opada stale 14 → 4 (x -22..33, ok. 10°), cztery smukłe łuki
  ostrołukowe, filary z trójkątnymi izbicami po obu stronach (do z 4,2, daszek do 6,2), blanki co 1,5.
- **Młyński**: drewniany pomost z = 6,5 (deski w trzech odcieniach) na czterech kamiennych filarach (x = ±5, ±15),
  kamienne przyczółki-rampy (zachód 5 → 6,5, wschód 6,5 → 3), poręcze ze słupów 0,6 × 0,6 co 3 z zastrzałami.
  Koło wodne osobnym węzłem `city_bridge_mill_01_anim_wheel` (v02: pivot na osi x 10, y -12,2, z 4,4 w Blenderze;
  promień 6, łopatki do 6,85; obraca się wokół lokalnej osi Y Blendera = osi północ-południe; zewnętrzna część
  łopatek ciemniejsza, wewnętrzna jaśniejsza). Nad kołem daszek z gontu na czterech słupach z zastrzałami
  (siatka `city_bridge_mill_01_daszek_kola__WoodPlanks`, NIE `dach_*`: ma nie znikać), x 2..18, y -7,7..-16,8,
  z 13,4 → 11,5. Śluza z zastawką i kołowrotem po stronie +Y między filarami -15 i -5.
- **Maga**: z brzegu stawu (14) pomost wznosi się łukiem do 20 nad wodą (pięć łuków po 8,6, filary 1,4), cztery
  stopnie na skałę (22), brama runiczna z dwoma obeliskami (x 29). Runy #7FB8FF na balustradzie (v02: przerywane
  znaki 0,8 co 2 na kamiennej poręczy, romby na cokole po obu stronach), Neon słabszy, żeby kolor nie bielał.
  Obeliski bramy 9 + szpic (kryształy na z 34,7), łuk bramy do z 35,6. Pomost z płyt z ciemnymi fugami.

## Teren pod mosty (dla `teren-kompozytor` / `TownTerrain`)
- Woda na z = 0, mury bulwaru w liniach kanału z tabeli; brzegi na wysokościach „zachód / wschód”.
- Przyczółki i ich masyw sięgają z = -3 (pod dno); część mostu na lądzie (podest Królewskiego, brama Zamkowego,
  końcówka Maga na skale) jest pełnym blokiem do z = -3: teren może przez nią przechodzić.
- Kupiecki: miejsce na schody do wody przy wschodnim murze, strona -Y (x 12..14, y -9..-17).
- Młyński: koryto pod kołem (x 3..17, y -9..-21) bez wokseli wody wyżej niż z = 0,5, żeby łopatki były widoczne;
  dwa zewnętrzne słupy daszka stoją w wodzie (x 3 i 17, y -15,6).

## Światła (PointLight; empties `<węzeł>_light_NN`, współrzędne Blendera względem pivotu)
Ciepłe: kolor 255,186,110, Range 20, Brightness 2,2. Most Maga: 127,184,255 (#7FB8FF), Range 18–20, Brightness 1,2–1,3
(v02: niżej niż w v01, żeby runy nie bielały).
- Kupiecki: wykusze (-7,8, ±11,4, 12,7) i (7,8, ±11,4, 12,3); pylony rynku (21,1, ±8,6, 6,6).
- Królewski: latarnie na postumentach (4,8, ±4,9, 10,9); pylony Wyspy (27,2, ±6,4, 7,6); słupy na podeście (-21, ±5,8, 20).
- Zamkowy: wieżyczki filarów (-10,5, ±4,2, 13,0) i (10,5, ±4,2, 9,1); brama (-25,4, ±4,6, 19,1).
- Młyński: pylony przyczółków (-24,1, -8,1, 10,1), (24,1, 8,1, 10,1); słupy (-10, ±6,6, 9,6), (10, 6,6, 9,6),
  nad kołem (10, -9,1, 9,6).
- Maga: kryształy na filarach (-18,3, 3,2, 20,4), (-8,3, -3,2, 22,2), (1,7, 3,2, 24,0), (11,7, -3,2, 25,2);
  obeliski bramy (29, ±3, 34,7).

## Materiały i nazwy
- Siatki `<węzeł>_<część>__<MateriałRoblox>`, jedna siatka = jeden materiał (Slate, Cobblestone, Limestone dla
  posągów, Wood, WoodPlanks, Fabric, SmoothPlastic, Neon dla szkła latarni i run, Grass dla mchu). Brak tekstur.
- v02: klińce łuków osobnymi blokami `stone_v` / `stone_v2` (ton ciemniej niż ciosy ścian), ciosy ścian i filarów
  w warstwach ok. 1,5 w dwóch odcieniach Slate z wpuszczoną fugą (`joint`), mech (Grass) na 0,5–1,3 filarów przy
  wodzie z jęzorami do ok. 2, sadza (`soot`, Slate #2A2725) pod / nad każdą latarnią. Kostka Kupieckiego:
  `cob_a/b/c` (Cobblestone). Żadna siatka mostów nie nazywa się `dach_*`.
- Kolory z `docs/wyglad/STYL.md`; jedyny nowy kolor to runy #7FB8FF z briefu.

## Wpisy do plików wspólnych (do przeniesienia przez Producenta)
- `docs/DECYZJE.md`: „miasto.mosty v1: Most Kupiecki 44 × 18 (zamiast 14 w `bridges`), z wykuszami 25; pozostałe
  mosty w wymiarach z układu B. Woda w mieście na z = 0, brzegi 3 / 4 / 14, Skała Maga 22.”
- `docs/zespol/miasto/KARTA.md` (budżety): „Most: ≤ 8 000 trójkątów (Kupiecki ≤ 10 000), ≤ 6 PointLight.”
- `docs/DECYZJE.md` (v02): „miasto.mosty v02: garb Kupieckiego 8 (łuk środkowy 12), przejazd bramy Zamkowego 10,3,
  koło Młyńskiego promień 6 pod daszkiem z gontu (`daszek_kola__WoodPlanks`, nie znika jak dach wnętrza).”
- Koło Młyńskiego wymaga skryptu obrotu (np. tag `SpinY` w kliencie, ok. 0,25 obr./s); brak w kodzie.
- `docs/DECYZJE.md` (v03): „miasto.mosty v03: Most Kupiecki bez kramów na garbie (uwaga właściciela R07: sam most);
  na ich miejscu kostka i dwa pilastry attyki. Pozostałe mosty bez zmian.”
