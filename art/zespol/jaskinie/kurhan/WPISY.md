# jaskinie.kurhan v2: wpisy do integracji

## Pliki
- `build.py` (bpy) → 36 GLB `cave_barrow_*.glb`; `place.py <view.json>` → `place.json`; `light.json`; `montage.py` (karta).
- `view.json` trzeba wyeksportować **z tej gałęzi** (teren mapy zmieniony): `lune run tools/maps/caveview.luau duskwood_barrow view.json`.
- Skały z zestawu mają `paint` (paleta `granat`, ciemniejsza). `"lod": "fine"`: `charms`, `urns`, `floor`, `roots`, `reeds`, `drape`, `cages`, `tomb`, `boat_02`.
- Nowe w v2: `king_04` (król złamany, przechylony), `boat_02` (łódź bez ognia), `hoard` (legowisko z kości), `rootwall` (korzenie po ścianie).
- `roots` i `charms` mają początek na stropie, `bowl` i żebra `rib_*` na poziomie podłogi sali.
- `rib_02/03/04/06` mają wbudowany schodkowy wspornik (4 st. w ścianie) i są policzone ze wzoru sklepienia `corbel` (`Logic/CaveTerrain`) dla wysokości sal 2, 3, 4, 6: zmiana `h` sali = nowe
  liczby w `MODELS`.

## Teren: `CaveShapes.byMap.duskwood_barrow`
- wyższe sale (wejście 26, krąg 44, komora 36 ze sklepieniem schodkowym zamiast płaskiego stropu, ołtarz 52, krypta 42, legowisko 30); `wall.amp` 9 → 4;
- nowe wnęki (`niche`): zatoka szkieletu, trzy proste wnęki pod przebite mury i dwie pod legowiska (sala 5), cztery za posągami (sala 4); stoją na końcu listy `features`, bo `Data/Ambience` liczy sale po kolei;
- apsyda Sali Ołtarza r 26, wysokość 50, otwarta na salę, cała pod czarną wodą; podest (`dais`) usunięty; nawa krypty wyższa;
- szprychy mozaiki w kręgu zastąpione pierścieniem, droga procesji z `Cobblestone` (3 pasy `paint`).
- Rdzenie sal, nazwy, liczba sal i spawnery bez zmian. Dwie żyły rudy przesunęły się same: żelazo z (233, 52) na (248, 48), srebro z sali 5 na (−130, −231).
- **Trzeba odświeżyć `tests/fixtures/caveShapes.luau`** (`lune run tools/maps/fixture_caveshapes.luau`); do tego czasu pada jeden test
  („matches the frozen shapes”). Plik spoza briefu, więc nie ruszany.

## Światło
`light.json` → nowe wartości `LIGHT.barrowViolet` i kolory terenu mapy (Slate, Ground, Basalt, Cobblestone, Mud, Rock).

## Co zastępuje które buildy (`CaveDress/Barrow`)
| Nowe | Zamiast |
|---|---|
| gate, menhirs, cages, brazier, lantern (sala 1) | Dolmen, FreshOffering |
| floor, bowl, rib_02, pier, wall, menhirs, scribe, drape (sala 2) | RiteCircle, Menhir_1–9, CultRobes |
| niches, king_03, offering, tomb, rib_03 (sala 3) | BurialNiches (702 klocki), Coffin_1–4, GhoulHoles, RoomTorch_3 |
| head, altar, king_01/02, wall, drape, coffin (sala 4) | BarrowAltar, RoomTorch_4 |
| ribs, burrow, hoard, rootwall, king_04, roots, lantern (sala 5) | GhoulDen |
| king_01/02/04, boat, boat_02, niches, reeds, rib_06 (sala 6) | FloodedCrypt, RoomTorch_6 |

Zostaje `OreVeins` i życie jaskini (`Kit.life`). Mapa traci ok. 1000 klocków.
- Sekrety W22: trumna królowej z cierniem w pierścieniu na wieku = `coffin` (sala 4, przy filarze apsydy, część `crest`); monety z cierniem
  = część `coin` w każdym `burrow` (do sekretu użyć tego na (−171, −233)).
- Scena `barrow` (`Cutscenes`) ma kamerę `self`, więc nie zależy od miejsca trumny.

## Kolizje
- Pełne (Hull/Box): kamienie, posągi, mury, nisze, głowa, ołtarz, stoły, grobowce, łodzie, skały.
- Bez kolizji: `floor`, `drape`, `charms`, `roots`, `rootwall`, `rib_*`, `bowl`, płomienie, świece, korzenie na głowie, płótno, kości na ziemi, trzciny.
- `gate`: kolizja z dwóch filarów i nadproża osobno (nie jeden Hull na siatkę), inaczej zamknie przejście.
- Płomienie (`violet`, `violet_l`, `warm`): tag `fire`; żyły na głowie (`vein`): tag `glow`; płachty: tag `flag`.

## Ryzyka
- Siatki i trójkąty: liczby w sekcji „Poprawki po zrzutach z gry”; test `lowParts` tej mapy (970) ma zapas, bo znika ok. 1000 klocków.
- Czarne lustro wody i odbicia widać dopiero w Studio; podgląd rysuje wodę jako kratkę.

# Poprawki po zrzutach z gry (2026-12-24)
- Progi (`gate`): nadproże z sześciu osobnych kamieni, głębokość wzdłuż przejścia 6,2 → 3,4, prześwit 16,5 → 21,7, ciemny spód (`under`). `CaveShapes`:
  `tunnelH` 15 → 21,5 (tylko ta mapa), dlatego strop przejścia nie wraca w miejsce nadproża. Ramy sal 3, 5, 6 szersze, bliżej sali.
- Sala 6: nawa pierwszego króla głębsza i wyższa (`niche` z 169, hz 23, h 40), król z misą w skali 1,8 (było 1,28), za nim dwa zimne światła, u stóp dwie
  łodzie ze świecami. Zamiast dwóch królów przy ścianach dwa sarkofagi; łodzie bez ognia większe. Droga z `Cobblestone` od grobli do nawy.
- Posągi (`king_01`–`04`): nowe kolory `kingr`, `kingr_d`, `kingr_l`, płaszcz i szata w fałdach (szeroka jasna, wąska ciemna), rękawy, tarcza z guzem zamiast korony.
- `ribs`: żebra jako łukowate klingi, trzy ułamane, sześć z przerwą, pęknięcia (`bone_k`); kość `#7A7361`, Limestone.
- `pier` bez znaku korony (w sali 4 znaków 18 → 9), `charms` wiszą na korzeniu wychodzącym ze stropu, `roots` 1,5 st. wyżej w skale.
- Liczby: siatki 422 (bez `fine` 334), trójkąty 55 727 unikalnych. `tests/fixtures/caveShapes.luau` odświeżony. Do gry trzeba ponownie wgrać `cave_pack_barrow_01.glb`.

## Druga poprawka (sale 3 i 5, 2026-12-24)
- Sala 3: nowy `king_05` (król na tronie, na dwóch stopniach ze świecami, skala 1,7, 49 st. wysokości) w wysokiej apsydzie w ścianie na wprost wejścia, na lewo od
  drogi do Sali Ołtarza. `CaveShapes`: nowa wnęka na końcu listy (h 50, `vault`), pusty rdzeń sali bez kolizji. Zastępuje `king_03` z kąta; w kącie grobowiec i wiszące kości.
- Sala 5: `ribs` 1,2 × 1,15 × 1,32 (było 1,1 × 1,1 × 0,95), kość `bone_o` `#B0A78F`, zimne światło od przodu, zatoka szkieletu wyższa (h 28 → 36). `roots`: kępa z jednego
  pnia wchodzącego 9 st. w strop, siedem korzeni do 21 st.; pięć kęp zamiast czterech pęków kikutów. Zdjęte głazy za szkieletem.
- `wall`: trzy korzenie rozsunięte, nie krzyżują się (sale 1, 2, 4).
- Liczby: siatki 422 (bez `fine` 333), trójkąty 58 254 unikalnych. Trzeba ponownie wgrać `cave_pack_barrow_01.glb`.

## Trzecia poprawka (zrzuty j2, sale 2–6, 2026-12-24)
- Posągi (`king_01`–`05`): zamiast czarnego otworu twarz (`calm_face`): brwi, zamknięte oczy, nos, wąsy i długa broda; siatka `void` zdjęta. Kamień `kingr*` ton ciemniejszy, wszędzie Slate.
  `king_05`: belka za koroną szeroka i ciemna jak oparcie (jasna i wąska wyglądała jak poprzeczka).
- Sala 4: `head` z własnego jasnego, ciepłego kamienia (`kingh*`), za nią dziesięć ciemnych mokrych płyt (`wet`), lampy z przodu ciepłe, fioletowa 1,8 → 0,7.
- Sala 2: obie lampy misy pod misą (7 i 13 st. nad podłogą, jaśniejszy fiolet). Łańcuchy z większych ogniw (mniej trójkątów).
- Sala 3: kosz przy przejściu 1,6 → 0,8, zasięg 36 → 32; król z zimnym światłem od przodu (2,3).
- Sala 5: białe płyty przed kamerą to rozrzucone kamienie i czaszka z `burrow` (przebity mur, kamera stoi w jego dziurze). Kamienie w kolorze ziemi i głębiej wkopane, czaszka
  przesunięta pod mur, kość ciemniejsza. Kość `bone_o` `#B0A78F` → `#7C7464` (żebra, `burrow`), światło żeber 1,7 → 1,2.
- Sala 6: pierwszy król z zimnym światłem od przodu, fioletowa lampa 2,2 → 1,4.
- Liczby: siatki 409 (bez `fine` 320), trójkąty 59 826 unikalnych. Trzeba ponownie wgrać `cave_pack_barrow_01.glb`.

## Czwarta poprawka (królowie, sale 3, 4, 6, 2026-12-24)
- Wszystkie `king_*`: niska korona (`ring_crown`): szeroka obręcz i pięć równych krótkich zębów nad przednią połową głowy, bez wyższych skrajnych i ułamanych.
- `king_05`: słupki tronu proste, bez poprzeczek; skala 1,7 → 2,25 × 1,8 × 2,1 (60 st. wysokości, stopnie 52 st.); twarz i korona z nowego jasnego kamienia `kingr_f`, kaptur ciemny.
  `CaveShapes`: apsyda szersza, wyższa i głębsza (hz 14 → 20, h 50 → 58, hx 26 → 30,4, środek 9 st. na północ). Zdjęty drugi łuk stropu (x 53): ucinał widok na głowę. Nisza z urnami
  przy ścianie wschodniej przesunięta w róg.
- Sala 6: `king_02` 1,8 → 2,5, misa niżej, przy pasie (sale 4 i 6), płomień mniejszy i poniżej brody; kamień o ton jaśniejszy; oba zimne światła z przodu, lampa zza pleców
  zdjęta, fioletowa 1,4 → 0,8. Nawa wyższa i zaczyna się bliżej sali (h 40 → 47, hz 23 → 32).
- Sala 4: ołtarz po prawej stronie głowy, misa z płomieniem na jego prawym końcu, świece na lewym. Fioletowa lampa króla z misą 1,7 → 1,1, dalej od niego.
- Liczby: siatki 408 (bez `fine` 319), trójkąty 59 188 unikalnych. Trzeba ponownie wgrać `cave_pack_barrow_01.glb`.

## Piąta poprawka (R07, sala 2 „Krąg Rytuału”, 2026-12-25)
- `bowl`: ciemny kuty kamień (`forged`) w stopniach, trzy obręcze, dziewięć pasów i guz (`hoop`); druga lampa odsunięta spod misy (dawała płaski róż na spodzie).
- Gra pokazuje Neon ok. trzy razy jaśniej: `#8A35F0` wychodził jako (231, 7, 255). Nowe `sign` (znaki na `menhirs*`, `drape`, `floor`; cieńsza kreska oka i pazurów)
  i płomień misy w trzech tonach `fire_l` / `fire_m` / `fire_d`. `violet` w salach 1, 3, 4, 6 (`brazier`, `altar`, `king_02`) bez zmian. `FX` w `cave_models.py`: nazwy części.
- `charms`: pętla z dwóch grubych pni prosto ze stropu (14 st. w skale) z palcami po stropie; w sali 2 jedna zamiast dwóch.
- `cages`: wszystkie klatki na ziemi, jaśniejsze pręty; w sali 2 z b 236 (pod korzeniem muru) na b 119.
- Liczby: siatki 408 (bez `fine` 321), trójkąty 59 566 unikalnych. Trzeba ponownie wgrać `cave_pack_barrow_01.glb`.

## Szósta poprawka (R07 po krytyce, 2026-12-25)
- Sala 2: `charms` z korzeniem zdjęte (zostają w salach 3 i 6). Płomień misy wyżej i większy, środkowy język jasny prawie do końca, rdzeń `fire_l` `#9A8AD8` → `#9A90E2`.
- Wszystkie fioletowe płomienie (`flame`: `brazier`, `altar`, `king_02`; świeczki `tomb`) w tonach `fire_l` / `fire_m` / `fire_d`; `violet` i `violet_l` usunięte z palety.
  Poświata `fire_*` w podglądzie = 3 × kolor, tak jak pokazuje gra. `altar` ma 8 siatek. Tag `fire` na części `fire_m`. Żyły głowy (`vein` `#8438E8`) bez zmian.
- Brązowe zęby u stóp ścian to nie model: `caveview.py` podnosi brzeg siatki podłogi do połowy ściany i maluje go materiałem podłogi. Render sali zrobiony na kopii skryptu,
  która brzeg maluje materiałem ściany (skrypt w repo bez zmian).
- Liczby: siatki 416 (bez `fine` 331), trójkąty 59 494 unikalnych. Trzeba ponownie wgrać `cave_pack_barrow_01.glb`.

## Druga strona sal (R09, sale 1, 4, 6; 2026-12-25)
- **Sala 1, ściana przy wyjściu**: warsztat, w którym kult znaczy głazy. Na prawo od portalu `sign_slab` (postawiony głaz 18 × 28 st.: oko gotowe, połowa korony jeszcze w kredzie, farba ścieka)
  i `trestle` (pomost, drabina, garnki świecącej farby); na lewo `sledge` (następny głaz na saniach i okrąglakach, latarnia) zamiast `lantern`. Portal (−285, 0; 21 st. szeroki) stoi przed środkiem ściany,
  dlatego środek zostaje pusty. Głazy przy wejściu przesunięte o 8 st. (−270 → −262), żeby nie zasłaniały znaku.
- **Sala 4, ściana naprzeciw głowy**: `hand`, wykuta z tego samego kamienia dłoń króla (36 st.) w wyrwie muru, z sygnetem i dwiema fioletowymi żyłami; odłamany palec na okrąglakach; `digging` (rusztowanie
  z drabiną i latarnią). Po drugiej stronie przejścia drugi raz `sledge`. Bez lampy: sala ma już 5 świateł.
- **`charms`**: sznury grubsze i jasne (część `bone`), od korzenia do ostatniego kła; pary zębów, które z grubszym sznurem wyglądałyby jak strzałki, zastąpione pojedynczymi. Model jest też w sali 3.
- **`rib_04`, `rib_06`**: pod każdym żebrem półfilar z kamieni do podłogi (ta sama siatka). W sali 4 widać go tylko przy przejściu do sali 3, gdzie nie ma `pier`.
- **`cull()` w `build.py`** (z `leze`): bez ścian, których nie widać; ok. 5 tys. unikalnych trójkątów mniej. Dla modeli wiszących (`AIR`) nie ma granicy ziemi −1,5: z nią znikała górna część sznurów. Pominięte `head`, `king_04`.
- Pełne pudełka kolizji nowych modeli w `BOXES` (`cave_models.py`). `CaveShapes`, `light.json`, `Ambience`, `BOTH_SIDES` bez zmian.
- **Paczkę `cave_pack_barrow_01.glb` trzeba zaimportować od nowa.** Liczby: 433 siatki, bez `fine` 335 (limit), 59,3 tys. unikalnych trójkątów, zasięg świateł ≤ 40.

## Brama wyjścia (R10, sala 1; 2026-12-26)
- **Nowy `exitgate`** w osi portalu wyjścia (−284,85; 0; obrót 90): dolmen, dawne wejście do kurhanu. Dwie pary głazów, jedna płyta na wierzchu, darń wchodząca w skałę, korzenie na prawym głazie. Po krytyku: znak mniejszy, z przerwaną kreską, równy koniec płyty, bez lewego korzenia.
  Znak kultu (korona i oko) jest na lewym głazie, nie na płycie: nad portalem wisi napis z nazwą mapy (`LabelHeight`), a oko nad otworem dawałoby twarz. 3 siatki (`stone`, `turf`, `sign`), 736 trójkątów.
- Światło otworu 22,5 × 18,8 st. Portal w grze (`common_portal_02`): 16 × 18 × 20,9 st., od −293,1 do −272,2 w osi x; pole przejścia 5,9 × 11,8 przy x −277,2. Pojawienie się gracza: (−241,75; 0).
- Kolizja: cztery pudełka w `BOXES` (`cave_models.py`), otwór 22,7 wolny.
- Warsztat przesunięty: `sign_slab` z `trestle` na (−267, −28; obrót 42) w miejsce trójki głazów `menhirs` (zdjęta, 3 siatki), `sledge` na (−272,5; 25; obrót 12), `menhirs_02` na (−249,5; 28,5).
  Lampa warsztatu przesunięta o 6 st. w stronę bramy; liczba, kolory i zasięgi lamp bez zmian.
- `trestle`: garnki i nogi o jeden bok mniej (budżet trójkątów).
- Liczby: 433 siatki, bez `fine` 335 (limit), ok. 59 950 unikalnych trójkątów, 29 lamp. **Paczkę `cave_pack_barrow_01.glb` trzeba zaimportować od nowa.** `CaveShapes`, `light.json`, `Ambience`, `BOTH_SIDES` bez zmian.
