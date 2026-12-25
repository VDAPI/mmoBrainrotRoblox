# jaskinie.kuznia v2 (ashen_cave): wpisy do integracji

## Pliki
- `build.py` (bpy) → 41 GLB `cave_forge_<co>_01.glb`; `place.py <view.json>` → `place.json` (141 ustawień i 7 samych świateł bez `glb`); `light.json`; `montage.py`;
  `widok.py <view.json>` (tylko podgląd: ściany w materiale ściany, jak w silniku).
- **Liczby**: 380 siatek (limit 450), bez `fine` 324 (≤ 335), 110,4 tys. trójkątów ustawionych (≤ 140), 50,3 tys. unikalnych ze skałami (≤ 60), największy model 3,1 tys. (≤ 9).
- Nowe w v2: `atlantb`, `vaultb`, `gatewayb` (bez znaku), `wreck`, `runner`, `armcart`, `gantry`, `castfloor`, `armorb`, `armorx`, `paving`. Usunięty: `crane`.
- Podgląd świeci dwa razy mocniej niż wartość w GLB (ekspozycja +1), dlatego GLB mają siłę 0,5; w grze Neon w kolorach `hot` #FF8A2E, `ember` #F0601A, `heat` #FFB866 (tylko środek strug).
- Znak dawnych kowali: kowadło pod kroplą metalu. Wpisy bez `glb` w `place.json` to samo światło (zimna poświata z góry).
- `paint`: zbroje (`steel` → ciemne żelazo).
- `"lod": "fine"` (56 siatek): `seal`, `runs`, `road`, `ingots`, `hammers`, `bellows`, `swag`, `castfloor`, `paving`.

## Co zastępuje które buildy (`CaveDress/Forge`)
| Nowe | Usunąć build |
|---|---|
| gateway, doors, pillar, brazier, road, ingots, hammers (1) | GateKings, DwarfPacks, Runes_1 |
| atlant, atlantb, vault, crucible, hearth, bellows, seal, runs, brazier, gateway, gatewayb (2) | GreatCrucible, ForgeBay_1–4, ChiselledKings, Runes_2 |
| atlant w lawie, bridge, bigchain, face, wreck, skały (3) | BasaltColumns_*, GulletLake, RoomTorch_3 |
| tiltpot, furnace, moulds, runner, ingots, bellows, bigchain (4) | SmelterCrucible, IngotMoulds, SmelterProps_*, SmelterChimney, RoomTorch_4 |
| golem, armcart, gantry, mould, vault, pier, castfloor (5) | GolemFrame_*, FoundryCrane, CastingPit, Runes_5, RoomTorch_5 |
| armor, armorb, armorx, shieldwall, vaultb, pier, paving (6) | Armoury_1–8, TornBanners, Runes_6, ArmouryLantern_0–3 |
| heartcore, firstanvil, basin, shieldwall, vault, pier, seal (7) | ForgeHeart, FirstSmithAnvil, MetalBowl, HeartKings, Runes_7 |
| pillar, swag, brazier, kneeler, bossframe, road, gateway (8) | AzgorSign, ChainedKings, FireBaskets, HelmetOffering, Runes_8 |
| – | LavaFace_1–2 (pyski przy wodospadach w kanionach) |

- **AzgorSign trzeba usunąć**: pion z trzema ramionami wygląda jak runa ᛉ (zakaz z lekcji R02).
- Zostają: OreVeins, DwarvenPortal, DeepGate, FireBridge_1–2, cała lawa silnika (LavaStream, LavaPool, Lavafall) i **CaptivePost_forge_chain_1–3** (zadanie).

## Teren: `CaveShapes.byMap.ashen_cave` (zmienione w tej gałęzi)
- Wyższe stropy wszystkich sal; `materials.accent` = Basalt (znikają jasne schodki na sklepieniach); cztery wnęki palenisk i dwie wnęki Serca Kuźni mają proste
  ściany (`plan = "rect"`), misa metalu bliżej sali (z 60 → 54), wyższe wnęki w Gardzieli i Wytapialni.
- v2: Gardziel `h` 36 → 42 (most i kolos nieucięte stropem z progu); lawospad Wytapialni przesunięty (`x` −100 → −78, `z` 242 → 238), żeby obok tygla była jedna struga.
- Na końcu `features`: nowa apsyda golema za północną ścianą Odlewni.
- **Odświeżyć `tests/fixtures/caveShapes.luau`**: `lune run tools/maps/fixture_caveshapes.luau` (dziś pada tylko „matches the frozen shapes”).
- Spawnery bez zmian. Żyły rudy: trzy przesuwają się o 2 st., dwie losują nowe miejsce (Wytapialnia [−80; 196] → [−170; 188], Odlewnia [46; −244] → [66; −148]).

## Światło
`light.json` → preset mapy i kolory terenu. 27 nowych świateł (najwyżej 5 na salę) + 34 silnika lawy = 61 (dziś 60, z czego 26 znika).

## Kolizje
- Pełne (Hull/Box): cokoły i nogi `atlant`, `kneeler`, `golem`; `pier`, `pillar`, `hearth` (dwa policzki + ława; wnęka za nim niedostępna), `furnace`, `tiltpot` (dwa pylony),
  `armor`/`armorb`/`armorx` (cokół i słupki), `shieldwall`, `mould`, `firstanvil` (cokół, kowadło, głowica młota), `basin` (rant), `gantry` (dwa słupy), `armcart` (bryła 22 × 9 × 9), `wreck` (pień filara, płyta pomostu, ogniwo), `runner`, `bossframe` (dwa pylony), `moulds`, `ingots`, `face`, `doors` (dwa skrzydła).
- `gateway`: tylko dwa piony; wolne światło 21 × 20 st. (przy Zbrojowni i Odlewni od strony Serca 25 × 19). `bossframe`: wolne 30 × 25,9 (wargi szczeliny żaru).
- Bez kolizji: `vault`, `crucible`, `heartcore`, `bridge` (nikt na niego nie wejdzie), `bigchain`, `swag`, `seal`, `runs`, `road`, `castfloor`, `paving` (≤ 0,4 st.), wszystko z Neonu, belki i hak `gantry`; rusztowanie golema: cztery słupy pełne, pomost (10,6 st.) i drabina bez kolizji.
- Tag `glow` dla części `hot` i `ember`; `crucible` i `heartcore` mogą się lekko kołysać / obracać.

## Ryzyka
- Podgląd nie rysuje bramy bossa: obejrzeć `bossframe` razem z nią (światło 30 × 26 wokół [381; 0], rama stoi na x = 391).
- Ława węgli w `hearth` zasłania graczowi koryto lawy z silnika we wnęce (jego światło zostaje i podświetla wnętrze).
- Brzegi terenu w grze (woksel 4 st.) będą grubsze niż w podglądzie: w Wytapialni i Gardzieli podstawy pieców i skał mogą wejść głębiej.

## Po zrzutach z gry (R05, gałąź `kuznia-gra`); przy różnicach obowiązuje ta sekcja
- **Kolory**: `brass` #B98537 → #86673A, `stone` #767C86 → #676D77, nowe `brass_d` (ciemne, zużyte), `hewn` (golem), `back` (nisze zbroi). W grze stare złoto i kamień przepalały się.
- **Sala 3**: nowy `colossus` ×3,1 (po pas w lawie, na barkach strop) zamiast `atlant` + `bridge`; `cleft` ×4 (pęknięte ściany z żarem), `ruin` (mur z pilastrem, bębnem
  kolumny i kamienną pięścią) zamiast `wreck`; `bigchain` krótszy, na kotwach w stropie. Pięć świateł ≤ 40 st. (były cztery po 40–58).
- **Sala 4**: `tiltpot` ×2,05 (był ×1,25) z łańcuchami w strop; `spill` (fine: kanały metalu na podłodze); ciepłe światła 3,4–6 (≤ 40 st.) zamiast zimnego; łańcuch zdjęty z kadru.
  `gatewayb` przy wejściu 4,5 st. dalej w sali i wyżej: środek nadproża 24 st. nad podłogą (było 16,8); po stronie Wielkiej Kuźni 22,4 (było 20). Złoto tylko na licu
  od strony sali (w każdym `gatewayb`), od spodu go nie ma.
- **Sala 5**: golem obrócony o 9° ku wejściu, ciemna bryła, z której jest kuty, większa głowa; światła 2,6 / 2,0 → 1,1 / 1,1. `pier`: dwie obręcze z nitami zamiast pasa z rombem.
- **Sala 6**: jaśniejsze ciosy w głębi nisz, miecz lub topór przy każdej stojącej zbroi, płyty z grzbietami, światło przy każdej parze.
- **Sala 8**: `pillar` i `brazier`: ciemny pas, jasne krawędzie, nity; krawężnik `road` w odcinkach.
- `CaveShapes.byMap.ashen_cave`: większe nisze Gardzieli i Wytapialni, jeziorka bliżej sali, lawospad przesunięty; `tests/fixtures/caveShapes.luau` odświeżone.
- `cave_models.py`: kolizje `ruin`, `cleft`, `colossus`; `spill` bez kolizji.
- Liczby: 387 siatek (329 bez `fine`), 55,8 tys. unikalnych trójkątów, 30 świateł modeli (≤ 5 na salę).
- **Do importu**: `do_importu/cave_pack_forge_01.glb` od nowa.
- **Poprawka po kadrach**: łańcuch Gardzieli wisi wzdłuż zachodniej ściany (nic nie przecina kolosa z progu); z `CaveShapes` usunięty `lavafall` przy jeziorze (lała się z powietrza),
  zdjęty jeden `rock_hang` przy dłoni kolosa. Golem: ręka po stronie filara dochodzi do tułowia i ma bark (wyglądała na osobną). Fioletowe i błękitne kryształy to żyły rudy silnika
  (`Kit.vein`): w grze stoi pod nimi skała węzła, podgląd jej nie rysuje.
- **Sala 7**: łańcuchy `heartcore` sięgają pochylonej obręczy (dwa kończyły się nad nią w powietrzu).

## Po drugich zrzutach z gry (R06, gałąź `kuznia-gra3`); przy różnicach obowiązuje ta sekcja
- **Czerwony metal**: znacznik `glow` ściemnia Neon w rytmie oddechu do 46 %, a ciemny pomarańcz gra pokazuje jako czerwień. Metal i żar `tiltpot`, `furnace`, `moulds`, `mould`, `golem`
  i `brazier` świecą teraz stale (`FX` w `cave_models.py`: pusty wpis).
- **Sala 4**: `tiltpot`: jeden poszarpany kożuch żużla przy brzegu zamiast pięciu płytek (tworzyły twarz), żółty środek (`melt` #E5A233; czerwień < 0,9, więc `Util/CaveModels` go nie bieli),
  struga szersza u dołu, rozlew w korycie z kamieni. Światła spod tygla niżej i bliżej sali (ta sama liczba). `furnace`: żar w kolorze `hot`.
- **Sala 5**: `hewn` #5F656F → #43474F (golem i jego ręka na wozie), szczeliny żaru między żebrami i w stawach, bez pomostu przed golemem; dwie wąskie wieże z boku, drabina przy prawej.
- **`vault`, `vaultb`**: mosiężne obejmy leżą na jasnej belce (wisiały pod nią); zmiana widoczna we wszystkich salach ze sklepieniem.
- **Sala 6**: zbroja przy [140; 193] w `steel` #454B55. **Sala 8**: kosze w ciemnym mosiądzu (`bowl`, `bowl_d`; także w salach 1 i 2), lampa kosza 6,6 st. wyżej.
- **Do importu**: `do_importu/cave_pack_forge_01.glb` od nowa.
- **Drobna poprawka sal 4 i 6**: druga zbroja od wejścia ([140; 212]) też w `steel` #454B55. `tiltpot`: metal w tyglu w dwóch tonach: ciemniejszy brzeg (`crust` #C4691B, Neon, świeci stale)
  i jeden poszarpany żółty jęzor ku wylewowi. 388 siatek, bez `fine` 330, 56,4 tys. unikalnych trójkątów.

## Po zrzutach z wersji 822 (R07, gałąź `kuznia-r07`); przy różnicach obowiązuje ta sekcja
- **Skąd był „śnieg” w Wielkiej Kuźni**: światło ogólne było niebieskie, a `cave_models.py` (`lift`) podnosi jego jasność, więc gra dostawała #96A2BB i światła środka sal #BDCCEB; do tego
  trzy zimne lampy (dziura dymna, dwa olbrzymy) i kamień #676D77. Materiał Basalt gra pokazuje dużo ciemniej niż Slate, stąd czarno-białe łaty na posągach.
- **Cała jaskinia** (`light.json`): ta sama jasność, odcień ciepłoszary (w grze #A5A19D, środek sal #D0CBC6), kolory terenu i skał bez niebieskiego. Nie ruszać `ambient` w stronę niebieskiego:
  podnoszenie jasności wzmacnia odcień.
- **Tylko sala 2** (`place.py`: `STONE`, `COALS`, malowanie ustawień, modele w innych salach bez zmian): kamień #625F5A, ciemny ton #43403C, broda #75716A, wszystko w Slate.
- **Paleniska**: wyższy żar i pięć języków ognia (`hearth`, 808 trójkątów, było 608), świecą stale, płomienie (`FIRES`) i lampa #FF9444 przy każdym z czterech. Za to zdjęte: trzy zimne lampy i lampa kosza.
- Liczby: 388 siatek (330 bez `fine`), 56,6 tys. unikalnych trójkątów, 30 świateł modeli (sala 2: 5, zasięg ≤ 40).
- **Do importu**: `do_importu/cave_pack_forge_01.glb` od nowa (zmienione tylko `hearth`); kolory i światła działają bez importu.
- Podgląd `caveview.py --pack` maluje siatkę kolorem jej pierwszego ustawienia: przy malowaniu jednej sali pokazuje złe kolory w innych.

## Druga strona sal (R09, gałąź `kuznia-r09`); przy różnicach obowiązuje ta sekcja
- **Sala 3, na prawo od wyjścia do Odlewni**: nowy `millhall` (zawalony młyn młotowy: dwie kolumny z belką, belka zsunięta na kikut trzeciej, pęknięte koło zębate, za nim jedna szczelina żaru,
  w lewym przęśle młot na kowadle) zamiast `rock_column_02`. Lampa przeniesiona ze szczeliny przy 321° (nadal 5 świateł).
- **Sala 4, naprzeciw przejścia do Zbrojowni**: nowa `battery` (trzy piece, wspólna rura powietrza, rynna z metalem do misy) zamiast pojedynczego pieca i skały; lampa przeniesiona z pieca przy [-190; 284].
  Na lewo od przejścia nowy `hopper` (skrzynia z rudą na rusztowaniu, zsyp). `ingots` przesunięte pod piece.
- **Portale** `gatewayb`: sala 3 i sala 4 od strony przejść do sal 5 i 6, Serce Kuźni przy obu bocznych przejściach.
- `furnace`: jedno okienko zamiast dwóch (dwa nad paszczą robiły twarz). `pillar`: środek obręczy w kolorze trzonu (2 siatki zamiast 3; sale 1 i 8).
- **CaptivePost_forge_chain_1–3** (`Logic/CaveDress/Forge.luau`): cienki słupek z obręczami z daleka wyglądał jak krzyż; teraz niski, gruby pachołek z łańcuchem. Miejsca bez zmian.
- Szara płyta w kadrze r8b to `kneeler`: kamera podglądu stoi tuż przy nim (ok. 11 st.), w sali nic nie przeszkadza.
- Liczby: 387 siatek (329 bez `fine`), 59,8 tys. unikalnych trójkątów (limit 60: następna rzecz wymaga zdjęcia innej), 30 świateł modeli.
- **Do importu**: `do_importu/cave_pack_forge_01.glb` od nowa (nowe `millhall`, `battery`, `hopper`; zmienione `furnace`, `pillar`: siatka `pillar_01_brass_d` znika).
