# jaskinie.kopalnia v2 (ashen_mine): wpisy do integracji

## Pliki
- `place.py <view.json> lines` → `lines.json` (drogi torów z podłogi jaskini i żyły mitrylu ze ściany); `build.py` (bpy) → 34 GLB `cave_mine_*.glb` (`track_1…4` i `vein_1/2` są już
  w studiach tej mapy: pozycja [0, 0, 0], obrót 0); `place.py <view.json>` → `place.json` (126 ustawień); `light.json`; `montage.py` (karta).
- Kolejność po zmianie terenu: `caveview.luau` → `place.py … lines` → `build.py` → `place.py` → `cavespots.py --check` (dziś 0 złych).
- Liczby: 447 siatek (332 bez `fine`), 121,2 tys. trójkątów (53,6 tys. unikalnych).
- `"lod": "fine"` (115 siatek): `rack`, `supplies`, `pipes`, `orepile`, `wagon_02`, płaski rumosz i stalaktyty z zestawu skał.

## Co zastępuje które buildy (`CaveDress/Mine`)
| Nowe | Usunąć build |
|---|---|
| tipple, wagon, tent, lamppost, crib, rack (1) | Adit, OrcBarricade, HyenaStake_0–2 |
| track_1–4, props, gateway (przejścia) | Rails_1–3 |
| headframe, shaftlight, winder, trestle ×3 rodzaje, turntable, adit (2) | LiftHeadframe, LiftHall_1–3, OrcBanners |
| pump, tent, firepit, pipes (3) | PumpWheel, OrcTents, CampFire |
| office, vein_1/2, stamps, airshaft (4) | ChiefThrone, MithrilVein, VultureShaft |
| bulkhead, pens (5) | Breakthrough, HyenaKennel_1–3, RoomTorch_5 |

Zostają: OreVeins, LavaPool_7 (z lawą i światłem), MinersMemorial i ColdIronCrates (sekret i zadanie), rama portalu wyjścia. Adit był drewnianą ramą
wokół portalu: jeśli łuk ma ją zachować, zostawić sam Adit (nic nowego tam nie stoi).

## Teren: `CaveShapes.byMap.ashen_mine` (zmienione w tej gałęzi)
- `accent` = Basalt (znikają jasne łaty na ścianach), spokojniejsze ściany (`wall`), proste korytarze (`wiggle` 1: z jednej sali widać następną), wyższe stropy.
- Dwa `skyhole` zamienione w miejscu na `chimney` (kominy zamknięte światłem dnia z modelu `airshaft`), większe nisze herszta i przebicia do magmy.
- Dopisane na końcu listy: wielki szyb (nisza + komin) między przejściami Hali Windy, wnęki pompy, maszyny wyciągowej, kruszarki, trzech kojców i drzwi grodzi, pasy
  `paint` (żużel pod torami).
- v2: niższe nisze trzech kojców; wyższa wnęka i `chimney` nad grodzią; wycięty w skale kanał lin wieża → maszyna wyciągowa (2 × `chimney` + mała nisza), wyższy brzeg szybu
  przed kołami; nisza starej sztolni nad estakadą. Wszystko w `ashen_mine`, nowe cechy na końcu listy (niszom kojców i wnęce drzwi zmienione tylko `h`).
- Żyły rud przeliczają się same z terenu: kilka zmieniło miejsce (np. [−45; −22] za wieżą, [163; 23] przed kruszarką, [33; −134] przy grodzi); wszystkie dostępne.
- **Odświeżyć `tests/fixtures/caveShapes.luau`**: `lune run tools/maps/fixture_caveshapes.luau` (dziś pada tylko „matches the frozen shapes”, 68 pozostałych przechodzi).
- `Data/Ambience`: punkt CAGE_CHAIN [−114; −62] przenieść do nowej windy: [−44; −17].

## Światło
`light.json` → preset mapy i kolory terenu Basalt, Ground, Slate, Salt. 18 świateł z modeli (sale 1–5: 2, 4, 4, 5, 3), do tego lawa.

## Kolizje (proste bryły)
- Pełne: cembrowina `headframe` 22 × 20 × 2,6 (środek szybu też: nikt nie wpada) i cztery nogi; pomost na 18 st. bez drabiny, może nie mieć kolizji.
  `winder` (cokół 32 × 15 i pudło bębna z kołem), nogi `trestle*` (słupy 1,3 st.; pokład na 19,5 bez kolizji), `tipple` (6 słupów, zsyp, wagonik; światło 20 × 16),
  `gateway` (2 słupy i kamień po bokach; światło 19 × 16), `props` (światło 17 × 15), `pump` (cokół 41 × 15, dwa miechy śr. 12, kocioł śr. 11, nogi),
  `office` (**podest 37 × 16 i trzy stopnie od frontu, na prawo od środka, muszą być pełne, wchodzi się do środka**; ściany, biurko, sejf, skrzynie, słupy), `stamps` (pudło 25 × 9 × 28 i koło),
  `pens` (ściany i kraty; środkowy kojec otwarty, wejście 9 st.; dach pełny, legowisko, miski i kości przed kojcem bez kolizji), `bulkhead` (pierścień z 8 brył, światło 19 st.; drzwi pełne; ściana zastygłej lawy łukiem 10–25 st. za nim, za lawą z silnika), `crib`, `crib_02`, `wagon*`, `vein_1/2` (albo bez: leżą na skale), `rack` (ściana 17 × 2), `orepile`, skały.
- Bez kolizji: `track_*`, `turntable` (≤ 0,5 st.), `shaftlight`, `airshaft`, `pipes`, `tent` (tylko słupki), `adit`, `firepit` (tylko kosz), `lamppost` (słupek), rumosz, stalaktyty.
- Przezroczystość do ustawienia ręcznie: `shaftlight_beam` 0,965, `airshaft_ray` 0,98, bez cienia. Ruch, jeśli będzie chęć: koła `headframe`, belka `pump`.

## Ryzyka
- Wysokość komina nad wieżą (78 st.) i brzegi wnęk przy wokselu 4 st. mogą wyjść grubsze niż w podglądzie; liny i strop obejrzeć w Studio.
- Kanał lin ma ok. 2 st. zapasu wokół lin: przy wokselu 4 st. sprawdzić w Studio; w razie styku podnieść `r` dwóch `chimney`.
- `vein_1/2` i `track_*` są dopasowane do terenu z tej gałęzi: po każdej zmianie `CaveShapes.ashen_mine` przebudować (kolejność wyżej).
- Pas żużla pod torami jest w podglądzie ząbkowany (siatka 2 st.); silnik miesza materiały łagodniej.

## R05 (po zrzutach z gry): sale 2–5
- Tory: bez przerw (urwany tor na zrzucie to była celowa luka 12 st. w obozie), szyny i podkłady ok. 0,1–0,2 st. wyżej, bo na pochyłościach ginęły w ziemi. W sali 4 tor
  skręca do kruszarki i kończy się kozłem oporowym (`buffer`, nowy, 314 trójkątów, kolizja ręczna), w sali 5 wchodzi w pękniętą gródź.
- Bramy przejść stały w skale, którą gra rysuje grubiej niż plan: 2→3 od strony hali (d 66), 3→2 (d 57), 5→2 (d 45,6) wysunięte do sali.
- Pompa (rzecz główna sali 3) 1,16× i bliżej środka. Sale 2, 4, 5: rzecz główna bez zmian (wieża, siedziba herszta, gródź).
- Zdjęte: sztolnia w sali 3 i przewrócony wagonik w sali 5 (tkwiły w skale), wagonik w sali 4 (miejsce kozła). Sztolnia sali 4 płytsza i przed skałą.
- Gródź: kamień za lewym słupem, bez ciemnej szpary.
- Do gry: ponowny import `cave_pack_mine_01.glb` razem z kodem. `CaveShapes` bez zmian. Zmiana `lines`: `place.py … lines` → `build.py track_1,track_2,track_3,track_4` → `place.py`.

## R09 (druga strona sal): sale 2 i 4
- **Sala 2, `gallery`** (nowy, 6 siatek) zamiast sztolni `adit` przy 208 st.: wykuty chodnik 15 st. nad podłogą (prawdziwy otwór w terenie), dwie ramy z lampami, pomost 33 st. na czterech podporach, wagonik,
  kołowrót z wiadrem nad włazem, drabina. Zdjęty stos bali przy 236 st. Kołnierz małego szybu (`airshaft`) podniesiony do stropu, bo po zdjęciu stosu było widać, że wisi.
- **Sala 4, `loader`** (nowy, 7 siatek) we własnej wnęce przy 230 st.: pochylnia ze skipem na linie, kołowrót, lej z urobkiem pod daszkiem, zsyp nad wagonikiem na bocznicy. Zdjęta skała `rock_buttress_01` przy 215 st.
  Światło z żyły `vein_1` przeszło na rampę (limit 5 na salę); żyła dalej świeci sama.
- `CaveShapes`, na końcu `features`: (-136; -43) r 6,5 h 10 dy 14,8 i (88; 26) r 15 h 24 dy -8. `tests/fixtures/caveShapes.luau` odświeżony, suma w `terrainprint` bez zmian.
- **Import**: `do_importu/cave_pack_mine_01.glb` od nowa, razem z kodem i terenem.
- Liczby: 123 ustawienia, 442 siatki, bez `fine` 331, 59 989 unikalnych trójkątów, 19 świateł (sale 1–5: 2, 5, 4, 5, 3).
