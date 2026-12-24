# postac.slady_ksztalt v7: wpisy do plików wspólnych (runda R14)

## Do wgrania (właściciel albo operator Studio)
Komplet w `/mnt/project-files/zespol/postac/R14/slady_ksztalt/do_wgrania_v7/` (starsze foldery nieaktualne). Źródła
w `art/vfx/`, id wpisać w `src/shared/Data/VfxTextures.luau`:

| Plik | Klucz | Kto używa |
| --- | --- | --- |
| `paw.png` 256, `paw_shade.png` 128 | `paw`, `pawShade` | `trail_s2_pawprints` |
| `aurora.png` 512x256 | `aurora` | `trail_s1_aurora` |
| `night_veil.png` 512x256, `star_thread.png` 256x64 | `nightVeil`, `starThread` (nowe) | `trail_s2_aurora` |
| `hot_step.png` 256, `spark_shard.png` 256x64 | `hotStep`, `sparkShard` (nowe) | `trail_spark` |
| `snow_track.png` 256, `snow_band.png` 512x256, `snow_veil.png` 1024x256 | `snowTrack`, `snowBand`, `snowVeil` (nowe) | `trail_s1_snowdrift` |
| `melt_patch.png` 256, `melt_stream.png` 512x256, `spring_drops.png`, `spring_crocus.png` 256 | `meltPatch`, `meltStream` (nowe), `springDrops`, `springCrocus` | `trail_vip_thaw` |
| `mist_pool.png` 256, `mist_river.png` 512x256, `mist_shade.png` 256 | `mistPool`, `mistRiver` (nowe), `mistShade` | `trail_mist` |

Przerysowane od v6: `snow_track`, `snow_band`, `snow_veil` (teraz 1024x256). `snow_crest` wypadł. Reszta bez zmian. Nic z v2–v6 nie było wgrane.
Ślad przełącza się na nowy wygląd sam, gdy jego tekstura ma id; do tej chwili rysuje stare `layers`.
Ikony kafelków: `v7_ikona_trail_s1_snowdrift.png` i `v6_ikona_<id>.png` pozostałych sześciu w tym samym folderze, wgrać razem z teksturami (nie wcześniej: ikona pokazuje nowy wygląd).

## docs/DECYZJE.md
- R14 ślady: ślad może mieć `walk` (`Data/CosmeticStyles`): kroki, znaki na ziemi, iskry, gwiazdozbiór, kurtyny. Ruch
  liczy `Logic/TrailWalk`; świat, garderoba i rendery biorą te same liczby. Rysuje klient dla 8 najbliższych (3 na słabym
  sprzęcie), serwer tylko znakuje postać.
- R14 zorza: pasma to pionowe kurtyny 1,55 i 1,3 studa zamiast wstęg do 0,5 (wstęga z 35 studów ma ok. 7 pikseli i jest
  zwykłą smugą); kolana i ciało zostają odsłonięte, bo kurtyna stoi za łydkami.

- R14 ślady: `stands` = obraz, który wyrasta z ziemi przy kroku i stoi przodem do kamery (pióropusz śniegu, kwiaty, zjawa).
  Zawieja, Roztopy i Mglisty mają `walk`.
- R14 ślady v4, wysokość: brief „nic wyżej niż kolano” (1,35 studa) ma dwa wyjątki, bo te obrazy stoją za biegnącym i nie
  zasłaniają stroju: zjawy Mglistego Śladu (2,04 i 1,95 studa, każda do 25% wyższa lub niższa; z rozciąganiem i unoszeniem
  najwyżej 3,4) i kwiaty Roztopów (krokusy 1,8, przebiśniegi 1,94; przy wyrastaniu najwyżej 2,22 i 2,4).
  Zawieja mieści się pod 1,35. Pilnuje `tests/trailwalk.spec.luau`.
- R14 ślady v4: `bands` = pas ziemi między dwoma krokami (zaspa, strużka, rzeka mgły); jego końce gasną razem ze swoimi krokami.
  Iskry to odłamki z obrazka (Beam), nie kule Neon.
- R14 ślady v5: pas (`bands`) wchodzi miękko: `TrailWalk.reach` zwraca zasięg, krycie i szerokość końca; `ends` nachodzi na
  następny pas, `edge` i `tip` zwężają i gaszą koniec w drodze. Obrazy stojące mogą się różnić (`vary`, `tilt`) i iść z jednym
  wiatrem (`wind`), a `influence` (LightInfluence) przyciemnia śnieg, wodę i kwiaty w nocy.
- R14 Zawieja v7: jedna zasłona pyłu bez osobnych pióropuszy (`snowCrest` usunięty). Obraz rozciąga się na dwa kroki (`tile`) i płynie
  zegarem całego śladu (`TrailWalk.start`), a wysokość zależy tylko od kroku (`TrailWalk.swell`), więc kolejne pasy schodzą się bez
  szwu. Cztery podmuchy ok. 1 : 2 : 3 o zawiniętych grzywach, co drugi krok jeden do kolana (najwyżej 1,33 studa).
- R14 Zawieja v7: odcisk buta (#5F7FA8) jest rysowany przed zasłoną, gdy tylko stopa z niego zejdzie, i cały widoczny ponad 0,6 s.
- R14 iskry v6: odłamki lecą równo po całym pierścieniu, każdy w swoją stronę (najmniej 20 stopni od następnego).
- R14 ślady v6: `bursts` może mieć `every` / `first` (co który krok) i własny `color`: płatki liliowe przy krokusie, białe przy
  przebiśniegu.
- R14 iskry v5: żarząca krawędź ma #8A5720, nie #8A4A1C z karty, bo tamten kolor test uznaje za krew (moderacja obrazów).
- R14 ślady: żywe cząstki liczy `TrailWalk.particles` (najgorszy przypadek, bieg i jazda), limit 30 pilnuje test; obrazy leżące,
  pasy i stojące liczą się razem, też najwyżej 30.

## docs/JAK-DODAC.md
- **Ślad z własnym kształtem**: `walk` w `Data/CosmeticStyles` (wzór: `trail_spark`), `layers` zostają jako wygląd do
  wgrania tekstur i `needs` = lista ich kluczy. Limity pilnuje `tests/trailwalk.spec.luau` (30 cząstek, 30 obrazów leżących
  i stojących razem, 15 odłamków). Podgląd: `tools/postac/slady/klatki.sh`, potem `plansza.py` (tła: `tlo.py`).

## docs/ANIMACJE.md (tabela tekstur efektów)
- `paw` odcisk wilczej łapy, `hotStep` promieniste pęknięcia ziemi, `aurora` promienie zorzy (kafelkuje się wzdłuż U).
- `pawShade` miękki cień łapy, `nightVeil` welon nocnej zorzy (kafelkuje się), `snowTrack` odcisk buta w śniegu, `snowBand`
  zaspa między krokami (kafelkuje się), `snowVeil` zasłona pyłu z grzbietu o zawiniętych grzywach, na dwa kroki (kafelkuje się), `meltStream` strużka (kafelkuje się),
  `mistRiver` rzeka mgły (kafelkuje się), `sparkShard` odłamek iskry, `starThread` nić między gwiazdami, `meltPatch` roztopiona polana, `springDrops` przebiśniegi, `springCrocus` krokusy, `mistPool` wir mgły,
  `mistShade` zjawa. Rysuje je `tools/vfx/trail_draw.py`; śnieg, kwiaty i zjawa mają własne kolory.

## docs/MAPA-KODU.md
- Ślady z kształtem: `Logic/TrailWalk`, `Logic/TrailPieces`, `client/Vfx/TrailFx`, `client/Vfx/PreviewTrail`,
  `client/Controllers/TrailController`, `tools/postac/slady/`.

## Do obejrzenia w Studio po wgraniu
- Jasny brzeg zorzy ma być na dole. Jeśli jest na górze: `BEAM_TOP` (Nocna Zorza) albo `TOP_END` (Zorza) w `Vfx/TrailFx`.
- Znaki na ziemi nie migają na zboczu; jasność gwiazd i pękniętej ziemi z bloomem.
- Pas między krokami nie ma szwu ani twardego końca (`Segments = 12` w `Vfx/TrailFx`, bez tego przezroczystość liczy się tylko
  na dwóch końcach) i nie przykrywa odcisku buta ani kałuży.
- Zawieja: po 0,25 s odcisk buta (`front`) jest rysowany do 5 studów bliżej kamery, zasłona po 0,45 s 2,3 studa bliżej; sprawdzić, czy
  patrząc od przodu nie nachodzą na buty.
- Zawieja: obraz zasłony przechodzi z pasa na pas bez przeskoku przy kroku. Jeśli skacze: znak w `SetTextureOffset` (`show` w `Vfx/TrailFx`).
- Zawieja: zasłona pyłu gęstnieje przy ziemi i strzępi się u góry (odwrócona: `BEAM_TOP`), a smugi płyną do tyłu, nie za
  graczem (odwrotnie: znak `TextureSpeed` w `dressBand`). Wydma ma jasny bok po lewej ręce biegnącego, cień i pył po prawej;
  obrót kamery wokół biegnącego: zasłona przechyla się szybko, bez migania.
- Odłamek leci ostrzem do przodu.
- Kwiaty i zjawy stoją głową do góry i nie są odwrócone lewo-prawo; to samo `BEAM_TOP` odwraca je w pionie.
