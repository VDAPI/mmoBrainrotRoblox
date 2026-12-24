# jaskinie.twierdza v3 (frostpeak_hold): wpisy do integracji

## Pliki
- `build.py` + `kit_hold.py` (bpy) → GLB `cave_hold_<co>_01.glb`; `place.py <view.json>` → `place.json` (138 modeli i 3 same światła bez `glb`); `light.json`; `montage.py`; `widok.py` (tylko podgląd).
- **Liczby**: 445 siatek (limit 450), bez `fine` 323 (≤ 335), 101,9 tys. trójkątów ustawionych, 56,2 tys. unikalnych, największy model `fallen` 6,7 tys. 25 nowych świateł, najwyżej 5 na salę, zasięg ≤ 40.
- Nowe w v3: `trussb`, `trussc` (belki z filarem do ziemi; `truss` stoi na murach), `brow` (nawis lodu nad krawędzią wnęki), `browb` (wyrwany mur nad ścianą tarczy). Szczelina w stropie Dziedzińca jest w `roots`. Maczuga olbrzyma jest w `lean`, nie w `seat`.
- Nowe w v2: `dado` (niski mur z pilastrami), `lane` (bruk < 0,5 st.), `floeb`, `floec`, `snowfieldb`, `snowfieldc`, `pennantb` (proporzec bez znaku).
- Czarne pasy przy Kwiecie: cecha `skyhole` (szerokość 4). W podglądzie to puste niebo, w grze byłby widoczny prawdziwy otwór. `roots` zamyka ją od dołu lodem (`deep`, `ice1`); cechy nie ruszać, model ją zakrywa.
- `cavespots.py --check`: 0 złych. Skał wspólnych ta jaskinia nie używa (to budowla).
- Znak Lodowej Straży: kwiat mrozu, trzy płatki z jednego kielicha.

## Lód: materiał, kolor, przezroczystość
Wszystko nieprzezroczyste (`Ice`, przezroczystość 0): `deep` #12294A, `ice1` #1E4E74, `ice2` #2F7E9E, `ice3` #63B4C9, `vio` #46489C, `lil` #7F7CCB; brzeg i kielich Kwiatu `ice3` / `glow`; postacie w lodzie `sh1`–`sh3` #0E1E3A / #1B3A5C / #356A8C.
Neon tylko: `glow`, `glowd`, `core` (kielich i kryształy Kwiatu, szybki okien), `blue`, `blue2` (ogień Straży, jedno okno baszty), `fire`, `fire2`, `lamp`. W grze sam `Ice` w tych kolorach; jeśli wyjdzie za błyszczący, zmienić na `Glacier` / `SmoothPlastic`.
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
- Wyższe stropy (Dziedziniec 42 → 56, sala przysięgi 32 → 47, Wyłom 42 → 52 z wnęką fali 42 → 50, pozostałe o 6–8), akcent ścian `Slate` (znikają ciemne schodki na sklepieniach).
- Posadzki: promienie `Ice` na Dziedzińcu i ciemny krąg w sali przysięgi znikają (robią to modele `rosette`, `oathring`). Podest ołtarza → mała zaspa. Kopce `icewall` i zaspa w Wyłomie niższe (pod modelami).
- W v3 wnęka miecza (x 130, z −84) mniejsza: h 34 → 26, hx 20 → 16.
- Na końcu `features` siedem wnęk: fala, baszta za Dziedzińcem, ściana tarczy, miecz, wyłom koszar, Ściana Poległych, obóz olbrzymów (w v2 większa i obrócona o 9 st., obrys nieregularny). Nazwy i liczba sal bez zmian.
- **Odświeżyć `tests/fixtures/caveShapes.luau`** (dziś pada tylko „matches the frozen shapes”). Kilka żył rudy losuje nowe miejsca.

## Do zrobienia w innych plikach
- `Data/Ambience`: ICE_WHISPER z [112; 100] na [158; 140] (Ściana Poległych jest teraz na południowej ścianie), BIG_FIRE z [−80; 66] na [−95; 111].
- Sala 4: nazwa „Kaplica” / „Chapel” może zostać; wnętrze jest świecką salą przysięgi (propozycja: „Sala Przysięgi” / „Hall of Oaths”). Teksty przerywnika `thornWhole` i kotwica `hold_chapel` pasują: miecz w lodzie leży ukośnie za kotwicą.
- `Data/CaveShapes` cecha `window` i `windows` zostają w danych (nic ich już nie rysuje).

## Kolizje
- Pełne (Hull/Box): `curtain*`, `tower`, `towerx`, `keep` (bryła klifu), `wave` (ściana wnęki od y = −2 w głąb, jęzor po prawej: skośna bryła x 22…50, y −27…0, wys. do 14, dwa pochylone mury po bokach; grzbiet nad głową od 23 st. bez kolizji), `breakout` (dwa ramiona muru, pochylnia gruzu, dwie wywrócone prycze; nawis lodu od 20 st. bez kolizji), `fallen` (bryła 74 × 20), `bigshield`, `oathwin*` (cokół + ściana), `oathsword`,
  `highchair` (cokół, siedzisko), `maptable`, `archive`, `bunks*`, `mess` (blat), `seat`, `bonfire` (walec śr. 14), `lean` (dwa słupy, legowisko), `dado` (mur 44 × 8 i trzy pilastry), `well`, `windlass` (łańcuch bez kolizji), `sentinel`, `brazier` (walec).
- `trussb`, `trussc`: tylko filary (w `trussb` jeden, przy +X; w `trussc` dwa), x 45…52 modelu, wys. do 15; drewno bez kolizji.
- `lean`: dodatkowo maczuga (skośny walec przy lewym końcu).
- `gate`, `gatex`, `portgate`: tylko dwa piony; wolne światło 21,6 / 21,6 / 23 st., łuk od 15 st. W `portgate` krata kończy się na 15,2 st., za nią ściana lodu (za portalem, pełna)
- `arcade`, `arcadex`: cztery cokoły i ściana z tyłu; górna galeria tylko do patrzenia (bez podłogi i kolizji). W `arcadex` bryła lodu pełna.
- Bez kolizji: `flower`, `roots`, `truss`, `brow`, `browb` (nad głową), `hang`, `standards`, `pennant`, `crest`, `rosette`, `oathring`, `floe*`, `lane`, `steps` (≤ 0,46 st.), `snowfield*` (zaspy przy murach do 3,9 st.), `pennantb`, `rubble`, `torch` (mały kamień).

## Ryzyka
- `brow` i `browb` zakrywają krawędź wnęk z zapasem ok. 4–6 st.; po wokselizacji sprawdzić górne rogi.
- Woksel gry (4 st.) zaokrągli prostokątne wnęki: przy tarczy i Ścianie Poległych skała może wejść kilka studów w boki modelu.
- Fala i mury po jej bokach stoją w wysokiej sali: jeśli Wyłom zostanie obniżony, grzbiet (51 st.) wejdzie w strop.
