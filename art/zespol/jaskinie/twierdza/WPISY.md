# jaskinie.twierdza v4 (frostpeak_hold): wpisy do integracji

## Pliki
- `build.py` + `kit_hold.py` (bpy) → GLB `cave_hold_<co>_01.glb`; `place.py <view.json>` → `place.json` (146 modeli i 3 same światła bez `glb`); `light.json`; `montage.py`; `widok.py` (tylko podgląd).
- **Liczby**: 448 siatek (limit 450), bez `fine` 320 (≤ 335), 107,5 tys. trójkątów ustawionych, 59,9 tys. unikalnych (≤ 60), największy model `fallen` 4,3 tys. 25 nowych świateł, najwyżej 5 na salę, zasięg ≤ 40.
- Nowe w v4: `wreck` (mur zwalony w poprzek wnęki obozu, kikut baszty za ogniem, skała pod żyłą), `causeway` (bruk Komandorii od progu do Ściany Poległych, < 0,5 st.), `pier` (filar pod lewym końcem łuku przejścia 5 → 3 i murek wzdłuż korytarza), `seam` (skała za żyłą rudy). Od nowa: `fallen`, `breakout`, `browb`, `roofbeams`; bogatsze `bunks`, `bunksx`, `rack` (ściana nad pryczami). `brow` z Koszar przeniesiony nad basztę Dziedzińca.
- **Żyły rudy** (`OreVeins`, `Logic/CaveDress/init.luau` `ores`): potwierdzone, paski stały 3 st. od węzła i 3,5–7 st. przed ścianą. W danych mapy nie ma pozycji żył (losuje je kod wspólny dla wszystkich jaskiń), więc za 8 z 10 żył stoi `seam`, za żyłą w obozie skała z `wreck`; żyła [−55; 27] stoi w świetle korytarza przy baszcie bramy i zostaje bez skały. **Po każdej zmianie kształtu jaskini uruchomić `place.py` jeszcze raz**: `seam` bierze miejsca z eksportu.
- Kadry v04 z eksportu co 1 st. (`caveview.luau frostpeak_hold view.json 1`): przy kroku 2 podgląd rysuje „zęby piły” przy skośnych ścianach; kadr 13 z kamerą przesuniętą o ok. 13 st. (−146, 11, 128).
- Nowe w v3: `trussb`, `trussc` (belki z filarem do ziemi; `truss` stoi na murach), `brow` (nawis lodu nad krawędzią wnęki), `browb` (wyrwany mur nad ścianą tarczy). Szczelina w stropie Dziedzińca jest w `roots`. Maczuga olbrzyma jest w `lean`, nie w `seat`.
- Nowe w v2: `dado` (niski mur z pilastrami), `lane` (bruk < 0,5 st.), `floeb`, `floec`, `snowfieldb`, `snowfieldc`, `pennantb` (proporzec bez znaku).
- Czarne pasy przy Kwiecie: cecha `skyhole` (szerokość 4). W podglądzie to puste niebo, w grze byłby widoczny prawdziwy otwór. `roots` zamyka ją od dołu lodem (`deep`, `ice1`); cechy nie ruszać, model ją zakrywa.
- `cavespots.py --check`: 0 złych. Skał wspólnych ta jaskinia nie używa (to budowla).
- Znak Lodowej Straży: kwiat mrozu, trzy płatki z jednego kielicha.

## Lód: materiał, kolor, przezroczystość
**Jeden wyjątek**: tafla przed Poległymi (`fallen`, część `pane`): `Glass` #7CC6DC, przezroczystość 0,9, bez cienia i kolizji. Gdyby `Glass` psuł kolejność rysowania, `SmoothPlastic` 0,85. Światła `fallen` stoją **w lodzie**, za postaciami: `Shadows = false`, inaczej cień olbrzyma pójdzie na salę.
Reszta nieprzezroczysta (`Ice`, przezroczystość 0): `deep` #12294A, `ice1` #1E4E74, `ice2` #2F7E9E, `ice3` #63B4C9, `vio` #46489C, `lil` #7F7CCB; brzeg i kielich Kwiatu `ice3` / `glow`; postacie w lodzie `sh1`–`sh3` (muszą zostać ciemne) #0E1E3A / #1B3A5C / #356A8C.
Neon tylko: `glow`, `core` (kielich i kryształy Kwiatu, szybki lewego okna), `glowd` (lód za strażnikami w Bramie), `blue`, `blue2` (ogień Straży, jedno okno baszty), `fire`, `fire2`, `lamp`. W grze sam `Ice` w tych kolorach; jeśli wyjdzie za błyszczący, zmienić na `Glacier` / `SmoothPlastic`.
- Tag `glow` (puls): części `glow`, `core` modelu `flower`. Iskry i śnieg (`Kit.life`) spod starego FrostFlower zostawić, punkt [9; 16; −7].

## Co zastępuje które buildy (`CaveDress/Hold`)
| Nowe | Usunąć build |
|---|---|
| portgate, curtainx, sentinel, windlass, lantern (1) | FrozenPortcullis, GuardNiches, GateGlacier, BlueTorch_1_* |
| wave, wreck, bonfire, seat, lean, curtain* (2) | GiantsFire, GiantsSeat, BreachGlacier, BlueTorch_2_* |
| flower, roots, rosette, keep, arcade, arcadex, well (3) | CourtyardArcades, FrostFlower, FrozenWell, ElementalCrystals_* |
| bigshield, oathwin, oathwinb, oathsword, oathring, standards (4) | IceAltar, ChapelWindow_*, ChapelProps_*, BlueTorch_4_* |
| breakout, pier, torch, bunks, bunksx, rack, mess, armourstand (5) | Barracks_*, BarracksBreach, GiantFootprints, BlueTorch_5_* |
| fallen, causeway, highchair, maptable, archive, brazier (6) | CommanderChair, WallOfTheFallen_*, FrozenFeast, BlueBasket_* |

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
- Pełne (Hull/Box): `curtain*`, `tower`, `towerx`, `keep` (bryła klifu), `wave` (ściana wnęki od y = −2 w głąb, jęzor po prawej: skośna bryła x 22…50, y −27…0, wys. do 14, dwa pochylone mury po bokach; grzbiet nad głową od 23 st. bez kolizji), `breakout` (mur z dziurą: dwa ramiona x −36…−14 i 14…36 modelu, gruz z tyłem dziury jako jedna bryła x ±18, y −14…9, dwie wywrócone prycze; płaskie kamienie na podłodze bez kolizji), `fallen` (jedna bryła 86 × 22), `wreck` (rumowisko z lewej, baszta: walec śr. 17, skała; zwalony mur nad głową od 14 st. bez kolizji), `pier`, `bigshield`, `oathwin*` (cokół + ściana), `oathsword`,
  `highchair` (cokół, siedzisko), `maptable`, `archive`, `bunks*`, `mess` (blat), `seat`, `bonfire` (walec śr. 14), `lean` (dwa słupy, legowisko), `dado` (mur 44 × 8 i trzy pilastry), `well`, `windlass` (łańcuch bez kolizji), `sentinel`, `brazier` (walec).
- `trussb`, `trussc`: tylko filary (w `trussb` jeden, przy +X; w `trussc` dwa), x 45…52 modelu, wys. do 15; drewno bez kolizji.
- `lean`: dodatkowo maczuga (skośny walec przy lewym końcu).
- `gate`, `gatex`, `portgate`: tylko dwa piony; wolne światło 21,6 / 21,6 / 23 st., łuk od 15 st. W `portgate` krata kończy się na 15,2 st., za nią ściana lodu (za portalem, pełna)
- `arcade`, `arcadex`: cztery cokoły i ściana z tyłu; górna galeria tylko do patrzenia (bez podłogi i kolizji). W `arcadex` bryła lodu pełna.
- Bez kolizji: `flower`, `roots`, `truss`, `brow`, `browb` (nad głową), `hang`, `standards`, `pennant`, `crest`, `rosette`, `oathring`, `floe*`, `lane`, `steps` (≤ 0,46 st.), `snowfield*` (zaspy przy murach do 3,9 st.), `pennantb`, `causeway`, `seam`, `torch` (mały kamień).

## Ryzyka
- `causeway` i płaskie kamienie leżą 0,2–0,48 st. nad posadzką: na nierównym wokselu mogą miejscami zniknąć w gruncie.
- `brow` i `browb` zakrywają krawędź wnęk z zapasem ok. 4–6 st.; po wokselizacji sprawdzić górne rogi.
- Woksel gry (4 st.) zaokrągli prostokątne wnęki: przy tarczy i Ścianie Poległych skała może wejść kilka studów w boki modelu.
- Fala i mury po jej bokach stoją w wysokiej sali: jeśli Wyłom zostanie obniżony, grzbiet (51 st.) wejdzie w strop.

## Integracja (2026-12-24)
- `place.py` ma na końcu `OUTWARD`: modele, które teren gry krył bardziej niż plan, wysunięte ze skały o 1–3 st.; sople o 1,5 st. i `roots` o 2 st. niżej.
- `cavespots.py --check` zgłasza przez to 2 modele: `portgate` (lód za portalem 7,4 st. od jego środka) i `wave` (stopa fali na skraju środka sali); bryły kolizji
  zostawiają portal i środki sal wolne (`tests/cavemodels.spec`).

## Koszary v5 (2026-12-24)
- `breakout` od nowa: dziura ok. 65 × 49 st. (było 36 × 30), lewa strona dwa razy wyższa od prawej, pęknięcia do 20 st. w głąb muru, zwalone kawałki muru, gzyms urwany przy dziurze, końce muru
  zazębione ze skałą. Za dziurą gardziel lodowca, ciemna przy kamieniach, najjaśniejsza w głębi (`ice3`, śnieg; bez neonu). W kadrze z progu (`v05_9`, ta sama kamera co `v04_9`) sam lód
  1,70 × szerszy i 1,65 × wyższy niż w v04.
- Nowe: `hoarwall` (szron w narożniku ściany i sklepienia, × 2) i `hoarseam` (szron na sklepieniu przed wyłomem); bez kolizji, wychodzą ze skały i w nią wchodzą. Pasują tylko do sklepienia Koszar (40 st.).
- `bunks`, `bunksx`: mniej sopli (ok. 1000 trójkątów mniej każdy). Z Koszar zniknęły: środkowy stojak ze zbroją i kiść sopli `hang`. Belki bez zmian.
- Światło: zimne z lewej ściany przeniesione pod sklepienie przed wyłomem [−148; 40; −132]; światło wyłomu stoi w gardzieli. Dalej 25 świateł, w Koszarach 3, zasięg 40.
- Teren: wnęka koszar w `CaveShapes` większa (42 × 35 st. w połowie, strop 62 zamiast 35); żyły rudy zostały na miejscach, `tests/fixtures/caveShapes.luau` odświeżony.
- **Liczby jaskini**: 450 siatek (limit 450), bez `fine` 328, 104,5 tys. trójkątów ustawionych, 59,8 tys. unikalnych; `breakout` 3,7 tys. i 9 siatek; paczka 246 siatek.
- Teren gry przykrywa ok. 2/3 powierzchni szronu na ścianach i sklepieniu (w podglądzie ok. połowy; policzone przed wysunięciem płatów o ok. 1 st.), więc w grze płaty mogą być trochę mniejsze niż na kadrach.

## Wyłom po zrzucie z gry (2026-12-24, `vgra_2`)
- `wave` od nowa: grzbiet poszarpany i biały (`rime`, Snow), smugi lodu w 3 tonach biegnące z wnętrza na grzbiet, ciemna wnęka (`deep0`), ostrza bryzgu w lewo. Pod grzbietem stoi rozerwany mur,
  przez wyrwę wylewa się lód; wschodnie ramię dalej spływa jęzorem na posadzkę.
- `wreck`: zwalony mur z rzędów kamieni w trzech tonach (`slate`, `trim`, cieplejszy `umber`) nad ciemnymi spoinami, śnieg na blankach i na ganku; nad ogniem wyrwa w murze, żeby płomień miał miejsce.
- `bonfire`: płomienie 22 st. (było 9,5), stos otwarty na salę, ogień przesunięty z [−133,5; 148,5] na [−118,5; 145,5]; bliżej osi zaczyna się środek sali. Drugie ciepłe światło [−105; 8; 123] sięga podłogi
  w stronę fali. Dźwięk BIG_FIRE (`Data/Ambience`) stoi teraz ok. 11 st. od ognia, nieruszany.
- Zdjęte: dwie kiście sopli `hang` w stropie Wyłomu. **Liczby**: 448 siatek, bez `fine` 330, 59,9 tys. unikalnych trójkątów, 26 świateł (5 w sali).
- `cavespots.py --check` zgłasza też `bonfire` (kamienie kręgu na skraju środka sali); jego kolizja zostawia środek wolny (`tests/cavemodels.spec`).

## Wyłom, drobna poprawka (2026-12-24)
- `wreck`: ze strzelnicy pod pasem kikuta wieży robił się znak podobny do runy; w jej miejscu jedno nieregularne pęknięcie przez pas i trzy pojedyncze kamienie.
  Pod wysokim końcem zwalonego muru, za szałasem, osyp z dziesięciu kamieni w trzech tonach i ze śniegiem (te same siatki, bez kolizji: nad szałasem i za nim). Wsporników ganku 7 zamiast 12.
- 448 siatek, bez `fine` 330, 59 993 unikalnych trójkątów (limit 60 000). Import `cave_pack_hold_01.glb` od nowa.

## Wyłom po zrzucie z gry, R07 (2026-12-25, `vgra_2`)
- **Wiszące bryły**: (1) między Wyłomem a Dziedzińcem teren zostawia nad bramą szczelinę (x −57, z 17–21, wys. 27–40), przez którą było widać kawałki Lodowego Kwiatu i `roots`; zasłania ją nowy
  `gapwall` (urwany filar muru od blanek w sklepienie, bez kolizji, zaczyna się 13 st. nad podłogą). (2) Przejście do Koszar (`gatex` 2 → 5) siedziało w skale i wystawał z niej sam lód; wysunięte o 3 st.
- **Ogień** (`bonfire`): siedem języków w kształcie S w trzech tonach (`flame`, `flame1`, `flame2`; bez #FFBE5A, które gra przepalała na biało). **Szałas** (`lean`): własne, poszarzałe kolory
  (`wood_d`, `wood_g`, `hide_d`, `hide_l`), słupy z jasną i ciemną stroną, łaty skór; jedna beczka zamiast dwóch.
- **Światło** (dalej 5 lamp w sali, 26 w jaskini, zasięg 40): zimna lampa spod grzbietu fali (świeciła w pusty strop) i ciepła [−105; 8; 123] stoją teraz po lewej: [−82; 15; 46] i [−128; 14; 41].
  Lampa przy szałasie dalej od niego i mniej pomarańczowa [−141; 13; 126].
- **Prosta krawędź za falą** (brzeg wnęki): `lip()` w `wave`, sześć brył skały ze szronem nad brzegiem i siedem kamieni muru w dół prawego narożnika.
- Zdjęte: zaspa `snowfieldc` [−61; 78]. **Liczby**: 450 siatek (limit 450), bez `fine` 333 (≤ 335), 59 825 unikalnych trójkątów. `cavespots.py --check` zgłasza też `gapwall` (nad przejściem, bez kolizji).
  Import `cave_pack_hold_01.glb` od nowa.
- **Dziura w fali**: ściany frontu `wave` były odwrócone tyłem do sali, a gra tyłów nie rysuje (podgląd rysuje je z obu stron), stąd w grze pusty łuk zamiast fali. Odwrócone; końcowy `vgra_2` ma tyły ukryte jak w grze.

## Wyłom, fala, lód w progu i szałas, R07 druga runda (2026-12-25, `vgra_2`)
- **Fala** (`wave`) od nowa: grzbiet z ostrą, poszarpaną krawędzią zawija się w lewo w wolno wiszący hak; pod nim otwarta, prawie czarna wnęka (`deep0`, `ice1`) i jeden zamarznięty słup lodu na prawo
  od środka (bez niego całość wyglądała jak paszcza). Sople w dwóch grupach, mur pod grzbietem niższy. Każdy trójkąt grzbietu jest odwracany na zewnątrz bryły, bo gra tyłów nie rysuje.
- **Kontrast z rycerzami**: tafle `floeb`, `floec` ciemniejsze o jeden ton (`deep`, `ice1`; także w salach 1, 3 i 4), lampa fali wyżej: [−14; −25; 27], świeci na grzbiet, mniej na podłogę.
- **Lód przy progu** (`gatex`, 5 przejść): zamiast kopca niski, mniejszy płat rozbity pięcioma ciemnymi kamieniami.
- **Szałas** (`lean`): cztery pale pochylone w jedną stronę, za nimi ciemna skóra; bez belki w poprzek, bez maczugi. Z `wreck` zdjęta ukośna belka nad szałasem.
- **Liczby**: 450 siatek (limit 450), bez `fine` 333, 58 771 unikalnych trójkątów. Import `cave_pack_hold_01.glb` od nowa.

## Wyłom, lodospad zamiast fali, R07 trzecia runda (2026-12-25, `vgra_2`)
- **Lodospad** (`wave`, nazwa modelu bez zmian): fala-hak z progu czytała się jak paszcza. Teraz cztery kanciaste bloki lodu schodzą stopniami z wyłomu na posadzkę, każdy przesunięty względem wyższego; krawędź
  u góry ze szronem, niżej lód coraz ciemniejszy, przy podłodze `deep0`. Sople w trzech nierównych grupach. Po obu stronach poszarpane ramiona muru (42 i 36 st.); lewe stoi przed skałą, w osi `curtainx`.
- **Lampa** lodospadu wyżej: [−14; −26; 38], świeci na górną krawędź.
- **Skośny mur** (`wreck`): wysoki koniec wisiał przy skale; stoi pod nim filar z siedmiu warstw kamieni od podłogi do dolnej krawędzi (te same siatki).
- **Liczby**: 450 siatek (limit 450), bez `fine` 333, 59 253 unikalnych trójkątów, `wave` 2302, `wreck` 1728, 26 świateł. Import `cave_pack_hold_01.glb` od nowa.
- **Kolizja** (`BOXES` w `cave_models.py`): `wave` od nowa według bloków i ramion muru, `wreck` ma skrzynkę filaru. Lodospad nie wchodzi w środek sali (`cavespots.py --check`).
- **Po ocenie krytyka**: środkowe tafle o ton jaśniejsze (`ice3`, `rime`), bez ciemnego pasa `deep0` u podstawy.
