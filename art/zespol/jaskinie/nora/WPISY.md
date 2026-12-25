# jaskinie.nora v2: wpisy do integracji

## Pliki
- `build.py <view.json>` (bpy) → 28 GLB `cave_den_*`, `feet.json`; `place.py <view.json>` → `place.json`; `light.json`; `montage.py`.
- `vault_*` (5 modeli) to korzenie stropu zrobione pod konkretną salę z eksportu stropu: stoją w środku sali, `rot` 0, y = 0. **Po każdej
  zmianie terenu tej mapy**: eksport (`caveview.luau`) → `build.py` → `place.py`. Reszta modeli jest zwykła (początek = podłoga).
- Skały zestawu mają `paint` (paleta `granat`); `"lod": "fine"`: `litter`, `floorroots`, `ferns`, `antlers`, `fungi_02`, `bed`, głazy
  i stalagmity zestawu, co drugi `wallroots`.

## Teren: `CaveShapes.byMap.duskwood_den` (zmienione w tej gałęzi)
- bez mchu z szumu, malowane pasy błota / trawy / skały; wyższe sale 2, 3, 5; 4 nowe nisze poza rdzeniami (kamień księżycowy × 2, gniazdo,
  szkielet), większa nisza źródła, 6 półek ziemi.
- **Dziura w stropie Sali Księżyca przeniesiona** ze środka sali nad kamień: `skyhole` (181, −98), r 12. Środek sali jest wolny do walki.
- **Odświeżyć `tests/fixtures/caveShapes.luau`**: `lune run tools/maps/fixture_caveshapes.luau` (plik spoza briefu, więc nie ruszany). Do tego czasu
  pada jeden test („matches the frozen shapes”); po odświeżeniu 69/69 (sprawdzone i cofnięte).

## Inne pliki do poprawy przy wstawianiu
- `Data/Ambience` (punkty dźwięku `duskwood_den`): BEES (25, −49) → (82, 10); wiatr z dziury (134, −70) → (181, −98).
- `Data/Maps` → `LIGHT.caveDen` i kolory terenu mapy z `light.json` (w granicach testu).
- `tests/PerfBudgets` `duskwood_den.lowParts` 230: modeli bez `fine` jest 192 siatek (v1: 252); z rudami i ramą wyjścia mieści się
  w limicie albo tuż nad nim, sprawdzić przy wstawianiu.

## Co zastępuje które buildy (`CaveDress/Den`)
| Nowe | Zamiast |
|---|---|
| vault_threshold / feeding / bear / moon / wet, wallroots, door | Roots_1–4, korzenie-słupy z FeedingPit |
| camp | HuntersBivouac |
| beast, wagon, comblet, claws, bed (sala 2) | FeedingPit |
| nest, taproot, bed (sala 3) | GreatDen, DenBed_1–4, FallenTrunk |
| moonstone, wolf, beam, phase_01–03, antlers | MoonChamber, MoonTrophies |
| spring, fungi, ferns | WetDen |

Zostają: RootArch (rama wyjścia), OreVeins, życie (`Kit.life`: krople, nietoperze). `Kit.lifeAt … dustBeam` z MoonChamber przenieść na nowy
snop (244, −132). **Sekret W22**: stary „frost rune” (trzy przecięte kreski) w
`src/shared/Logic/CaveDress/Den.luau` ok. linii 362 (`MoonChamber`) znika razem ze starym buildem i nie wolno go przenosić, bo układ kresek
przypomina historyczną runę Hagal. Nowy, wymyślony znak: **pojedynczy sopel pod wygiętym łukiem**, wyryty na ciemnej stronie kamienia (część
`rock_d` w `moonstone`). Taki sam znak powinien dostać Kamień Księżycowy w Wilczych Zagajnikach (komentarz w kodzie mówi, że to ten sam motyw);
to plik innego obszaru, nie ruszany. Drugi sekret: róg myśliwski na
kamieniu przy źródle (część `bark` w `spring`).

## Kolizje
- `vault_*`: **bez kolizji** (jedna siatka na całą salę). Pnie przy ścianach dostają niewidzialne walce z pola `posts` w `place.json`
  (`[x, z, promień]` w studiach gry, wysokość 16).
- Pełne (Hull/Box): skały, `claws`, `phase_*`, `moonstone`, `wagon`, `nest`, `door` (dwa słupy po bokach, nie Hull całości), `spring`, `camp` (skrzynia, płótno).
- Bez kolizji: `wolf`, `beam`, `litter`, `floorroots`, `ferns`, `wallroots`, `antlers`, `bed`, `comblet`, kapelusze grzybów, woda, ogień.
- `beast`: żebra i kręgosłup bez kolizji; **czaszka pełna**: niewidzialny Box ok. 11 × 14 × 9 studów (szer. × dł. × wys.) w punkcie modelu
  (−18, −1, 3), obrót −24° (przed skalą z `place.json`), kły bez kolizji.
- `nest`: kolizja z niskiego wału (Box / Hull części `bark`, `bark_l`), sześć wystających pni i skóry (`fur`, `pelt`) bez kolizji.
- Woda (`water`, `foam`): tag `waterfall` / `foam`; `honey`, `moon_g`, `moon_s`, `gill`: tag `glow`; `fire`: tag ognia.

## Ryzyka
- `beam` to 3 przezroczyste stożki (0,13): przy słabym sprzęcie zostawić jeden.
- `wallroots` i korzenie stropu wchodzą w skałę do 3 st.; w grze strop z wokseli jest grubszy o ok. 1–2 st., więc końce schowają się bardziej.

# Poprawki po zrzutach z gry (2026-12-24)
- **Skąd „świecący ekran”**: tag `waterfall` (`TownFx`) kładzie na całą siatkę jeden szeroki jasny pas zwrócony do kamery. Woda (`water`) nie ma już
  tagu; płyną tylko dwa wąskie pasy (`fall`, `fall2`). Zmiana w `tools/kit/cave_models.py` (`FX`, `CLEAR`, tylko klucze `den:`).
- **Sala 5**: `spring` od nowa: trzy progi z mokrych bloków, ciemna woda, jaśniejsze pasy, piana na progach, łuk z korzeni ok. 12 st. przed ścianą, skala
  1,9 × 1,4 × 1,65; światła 2,6 / 1,4 → 1,5 / 0,8. Róg myśliwski (sekret W22) na kamieniu po prawej u stóp łuku. Zdjęte grzyby przy obu
  wejściach, głazy przy południowo-zachodniej ścianie. `CaveShapes`: sala `h` 23 → 32, nisza źródła r 15 → 24, h 20 → 32, staw r 10 → 14.
- **Sala 2**: `beast` od nowa: osobne kręgi, żebra jako klingi, dwa ułamane, trzy z przerwą, pęknięcia; kość `#847B66` (o 30 % ciemniej) + jaśniejsza i
  ciemna, Limestone; światło 1,5 → 0,7. Nad salą (i nad salą 5) `crown`: spód pnia, z którego wychodzą korzenie stropu.
- **Sala 4**: biała bryła to kapelusz `fungi_02` (skala 1,2) przy wejściu: przesunięty pod ścianę za plecy gracza. Kapelusze ciemne, z jasnym,
  postrzępionym brzegiem i brodawkami. Wilk, snop i kamień bez zmian (kamień: tylko korzenie wokół niego).
- **Korzenie** (`root()`): 3–5 skręconych włókien w 2 tonach, ciemne bruzdy. `wallroots` i korzenie stropu bez `top` mają cienki koniec głęboko w skale.
- Liczby: 379 siatek (221 bez `fine`), 59 710 trójkątów unikalnych, światła ≤ 40. `tests/fixtures/caveShapes.luau` odświeżony.
- **Do importu**: `do_importu/cave_pack_den_01.glb` od nowa.

# Druga runda po uwagach krytyka (2026-12-24)
- **Sala 5**: kaskada to jeden szeroki strumień i kilka cienkich, między nimi naga skała i głazy; pasma 1:4 zwężają się i zanikają; trzy bliskie
  tony (`#2C5564`, `#416E7D`, `#578795`, różnica jasności o połowę mniejsza). `fall` i `fall2` (tag `waterfall`) to nadal po jednym wąskim paśmie. Na stawie
  płaskie, postrzępione płaty piany. **Kratka na tafli była błędem podglądu**: `caveview.py` kładł kafle wody na zakładkę 1,2 st.; poprawione, w grze jej nie ma.
- **Sala 3**: `nest` 2,05 × 1,6 × 1,85, 6 st. bliżej; nisza za nim r 17 → 30, h 27 → 40 (`CaveShapes`, `tests/fixtures/caveShapes.luau` odświeżony);
  pień w stropie krótszy mniej więcej o połowę.
- **Sala 2**: czaszka `beast` od nowa (drapieżnik: klinowy pysk, głębokie oczodoły, kły zamiast ciosów, bez „uszu”), bryły kolizji w
  `tools/kit/cave_models.py` przesunięte (zastępują opis `beast` w „Kolizje”); szkielet dalej od korzenia. Pęki korzonków we wszystkich salach
  wyrastają z najbliższego grubego korzenia.
- **Sala 4**: wąski sierp, bez kraterów i bez korzenia nad kamieniem; dwa grube korzenie z prawej wyrastają ze słupa przy wilku. Wilk bez zmian.
- Liczby: 378 siatek (220 bez `fine`), 59 302 trójkąty unikalne.

# Trzecia runda po nowych zrzutach (2026-12-24)
- **Sala 5**: źródło przeniesione z azymutu 90 na 122 st. (oś obu wejść): `CaveShapes` nisza (−112, 115) r 24 → (−137, 104) r 31, h 44, staw (−137, 105) r 15,
  pas trawy i półka ziemi za nim; `spring` 2,6 × 1,5 × 2,2 (było 1,9 × 1,4 × 1,65); żebra stropu 80 i 170 st. zamiast 124 i 178. Najbliższe
  grzyby ponad 60 st. od źródła. **Białe i niebieskie prostokąty w grze** to snop `waterfall` (`TownFx`) kładziony na całą szerokość siatki `fall`:
  teraz `fall`, `fall2` to dwie nitki po ok. 1,8 st. Woda: zaokrąglone, zwężające się strumienie, trzy bliskie tony (`water`, `water_l`, `water_s`).
  `Data/Ambience`: dźwięk kropel za stawem. Obraz mapy sali (`mapy/duskwood_den`) pokazuje jeszcze stary staw.
- **Sala 2**: zimna lampa szkieletu przed środek żeber, 0,7 → 1,6 (ta sama, nie nowa); pas jasnego piasku przed szkieletem (`paint` Sand, kolor `Sand` w
  `light.json`).
- **Sala 3**: skóry przy gnieździe `#A08A6B` → `#6E5C46`.
- Do importu: `do_importu/cave_pack_den_01.glb` od nowa.

# Czwarta runda: tylko źródło w sali 5 (2026-12-24)
- Woda to jedna ciągła powierzchnia od górnej półki do stawu (trzy progi, ok. 1/3 szerokości skały pod łukiem), podzielona wzdłuż spływu na pasma w trzech
  bliskich tonach (`water` `#385964`, `water_l` `#446670`, `water_s` `#52747E`), ściany zwrócone do sali. Niska piana u podstawy, drobna na progach.
  `water` bez przezroczystości (wpis `den:water` zdjęty z `CLEAR`). `fall`, `fall2`: nadal dwie wąskie nitki z tagiem `waterfall`.
- Skały źródła mają własne, ciemne, szarobrązowe kolory `rock_b` `#443C35` i `rock_bd` `#2C2722`; zamiast rzędów bloków głazy po bokach.
- Liczby: 369 siatek (217 bez `fine`), 59 919 trójkątów unikalnych. Do importu: `do_importu/cave_pack_den_01.glb` od nowa.

## R09 (druga strona sal): sale 1 i 3
- **Goła rama z belek** to był `RootArch` ze starego generatora (`Logic/CaveDress/Den.luau`), tak samo jak `CryptGate` w Krypcie: dopisany do listy zastąpionych klocków w
  `tools/kit/cave_models.py`. Wokół malowanego łuku wyjścia (−284,85; 0) stoi teraz `door` (korzenie, 1,26 × 1,15 × 1,32), którego góra wchodzi w strop.
- **Sala 1, `packden`** (nowy, 9 siatek), nora watahy na wprost wejścia: płyta skalna na głazach, korzenie, ciemny otwór z dwoma wilkami w środku, na płycie leży szary wilk i patrzy na wejście;
  kości i zrzucone poroże. `pawprints` (płaskie, 0,13 st., `fine`): trop łap od wyjścia do nory. Zdjęte: kolumna; głaz z pazurami przestawiony, grzyby przestawione.
- **Sala 3, `oldbear`** (nowy, 9 siatek), stary niedźwiedź śpiący pod złamanym pniem, na grzbiecie mech i paproć, przed nosem plaster miodu; głos `BEAR_BREATH` był w sali już wcześniej.
  `CaveShapes`: nowa nisza na końcu listy (−28; −6,3) r 19 h 30, dzięki niej kolizja jest poza rdzeniem sali. Korzeń stropu z azymutu 182 zdjęty, głaz z pazurami (170) też.
  Odświeżone: `tests/fixtures/caveShapes.luau`, suma `duskwood_den` w `tests/terrainprint.spec.luau`.
- `build.py`: `sculpt()` (jedna skóra z kończyn, przerzedzona do zadanej liczby trójkątów), `locks()` (kosmyki), `cull()` i `turn_out()`: ściany, których nikt nie widzi, odpadają we wszystkich modelach;
  korzenie stropu (`vault_*`) liczone z miejsc w sali, ze stropem z eksportu + 2,5 st. Ok. 7,3 tys. trójkątów mniej bez zmiany wyglądu.
- `--backs`: `oldbear_01_mossy` w sali 11 (nisza) to fałszywy alarm, punkt pomiaru leży w środku niedźwiedzia.
- **Import**: `do_importu/cave_pack_den_01.glb` od nowa, z nowym `sort_imports.luau` (`oldbear_01_comb` w `BOTH_SIDES`), razem z kodem.
- Liczby: 387 siatek, bez `fine` 231, 58 902 unikalne trójkąty, 18 świateł (sale 1–5: 2, 3, 5, 5, 3), zasięg ≤ 40.
