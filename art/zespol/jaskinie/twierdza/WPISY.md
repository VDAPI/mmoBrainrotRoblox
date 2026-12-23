# jaskinie.twierdza v1 (frostpeak_hold): wpisy do integracji

## Pliki
- `build.py` + `kit_hold.py` (bpy) → GLB `cave_hold_<co>_01.glb`; `place.py <view.json>` → `place.json` (124 modele i 2 same światła bez `glb`); `light.json`; `montage.py`; `widok.py` (tylko podgląd).
- **Liczby**: 447 siatek (limit 450), bez `fine` 335 (≤ 335), 91,5 tys. trójkątów ustawionych, 47,7 tys. unikalnych, największy model `fallen` 6,6 tys. 25 nowych świateł, najwyżej 5 na salę, zasięg ≤ 40.
- `cavespots.py --check`: 0 złych. Skał wspólnych ta jaskinia nie używa (to budowla).
- Znak Lodowej Straży: kwiat mrozu, trzy płatki z jednego kielicha.

## Lód: materiał, kolor, przezroczystość
Wszystko nieprzezroczyste (`Ice`, przezroczystość 0): `deep` #12294A, `ice1` #1E4E74, `ice2` #2F7E9E, `ice3` #63B4C9, `vio` #46489C, `lil` #7F7CCB; postacie w lodzie `sh1`–`sh3` #081328 / #112542 / #23496A.
Neon tylko: `glow`, `glowd`, `core` (wnętrze Kwiatu, szybki okien), `blue`, `blue2` (ogień Straży, jedno okno baszty), `fire`, `fire2`, `lamp`. W grze sam `Ice` w tych kolorach; jeśli wyjdzie za błyszczący, zmienić na `Glacier` / `SmoothPlastic`.
- Tag `glow` (puls): części `glow`, `glowd`, `core` modelu `flower`. Iskry i śnieg (`Kit.life`) spod starego FrostFlower zostawić, punkt [9; 16; −7].

## Co zastępuje które buildy (`CaveDress/Hold`)
| Nowe | Usunąć build |
|---|---|
| portgate, curtainx, sentinel, windlass, lantern (1) | FrozenPortcullis, GuardNiches, GateGlacier, BlueTorch_1_* |
| wave, bonfire, seat, lean, curtain* (2) | GiantsFire, GiantsSeat, BreachGlacier, BlueTorch_2_* |
| flower, roots, rosette, keep, arcade, arcadex, well (3) | CourtyardArcades, FrostFlower, FrozenWell, ElementalCrystals_* |
| bigshield, oathwin, oathwinb, oathsword, oathring, standards (4) | IceAltar, ChapelWindow_*, ChapelProps_*, BlueTorch_4_* |
| breakout, torch, bunks, bunksx, rack, mess, armourstand (5) | Barracks_*, BarracksBreach, GiantFootprints, BlueTorch_5_* |
| fallen, highchair, maptable, archive, brazier (6) | CommanderChair, WallOfTheFallen_*, FrozenFeast, BlueBasket_* |

Zostają: OreVeins, portal, `Kit.life`.

## Teren: `CaveShapes.byMap.frostpeak_hold` (zmienione w tej gałęzi)
- Wyższe stropy (Dziedziniec 42 → 56, sala przysięgi 32 → 47, pozostałe o 6–8), akcent ścian `Slate` (znikają ciemne schodki na sklepieniach).
- Posadzki: promienie `Ice` na Dziedzińcu i ciemny krąg w sali przysięgi znikają (robią to modele `rosette`, `oathring`). Podest ołtarza → mała zaspa. Kopce `icewall` i zaspa w Wyłomie niższe (pod modelami).
- Na końcu `features` siedem wnęk: fala, baszta za Dziedzińcem, ściana tarczy, miecz, wyłom koszar, Ściana Poległych, obóz olbrzymów. Nazwy i liczba sal bez zmian.
- **Odświeżyć `tests/fixtures/caveShapes.luau`** (dziś pada tylko „matches the frozen shapes”). Kilka żył rudy losuje nowe miejsca.

## Do zrobienia w innych plikach
- `Data/Ambience`: ICE_WHISPER z [112; 100] na [158; 140] (Ściana Poległych jest teraz na południowej ścianie), BIG_FIRE z [−80; 66] na [−93; 112].
- Sala 4: nazwa „Kaplica” / „Chapel” może zostać; wnętrze jest świecką salą przysięgi (propozycja: „Sala Przysięgi” / „Hall of Oaths”). Teksty przerywnika `thornWhole` i kotwica `hold_chapel` pasują: miecz w lodzie leży ukośnie za kotwicą.
- `Data/CaveShapes` cecha `window` i `windows` zostają w danych (nic ich już nie rysuje).

## Kolizje
- Pełne (Hull/Box): `curtain*`, `tower`, `towerx`, `keep` (bryła klifu), `wave` (ściana wnęki od y = 0 w głąb i stopa, grzbiet nad głową bez kolizji), `breakout` (dwa ramiona muru + pochylnia gruzu), `fallen` (bryła 74 × 20), `bigshield`, `oathwin*` (cokół + ściana), `oathsword`,
  `highchair` (cokół, siedzisko), `maptable`, `archive`, `bunks*`, `mess` (blat), `seat`, `bonfire` (walec śr. 14), `lean` (dwa słupy, legowisko), `well`, `windlass`, `sentinel`, `brazier` (walec).
- `gate`, `gatex`, `portgate`: tylko dwa piony; wolne światło 21,6 / 21,6 / 23 st., łuk od 15 st.
- `arcade`, `arcadex`: cztery cokoły i ściana z tyłu; górna galeria tylko do patrzenia (bez podłogi i kolizji). W `arcadex` bryła lodu pełna.
- Bez kolizji: `flower`, `roots`, `truss`, `hang`, `standards`, `pennant`, `crest`, `rosette`, `oathring`, `floe`, `snowfield`, `steps` (≤ 0,45 st.), `rubble`, `torch` (mały kamień).

## Ryzyka
- Woksel gry (4 st.) zaokrągli prostokątne wnęki: przy tarczy i Ścianie Poległych skała może wejść kilka studów w boki modelu.
- Dolna połowa Kwiatu jest w kadrze zwykłej kamery; cały widać dopiero po lekkim uniesieniu wzroku (góra 50–66 st.).
