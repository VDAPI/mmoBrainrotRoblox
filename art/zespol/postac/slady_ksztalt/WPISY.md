# postac.slady_ksztalt v5: wpisy do plików wspólnych (runda R14)

## Do wgrania (właściciel albo operator Studio)
Komplet w `/mnt/project-files/zespol/postac/R14/slady_ksztalt/do_wgrania_v5/` (starsze foldery nieaktualne). Źródła
w `art/vfx/`, id wpisać w `src/shared/Data/VfxTextures.luau`:

| Plik | Klucz | Kto używa |
| --- | --- | --- |
| `paw.png` 256, `paw_shade.png` 128 | `paw`, `pawShade` | `trail_s2_pawprints` |
| `aurora.png` 512x256 | `aurora` | `trail_s1_aurora` |
| `night_veil.png` 512x256, `star_thread.png` 256x64 | `nightVeil`, `starThread` (nowe) | `trail_s2_aurora` |
| `hot_step.png` 256, `spark_shard.png` 256x64 | `hotStep`, `sparkShard` (nowe) | `trail_spark` |
| `snow_track.png` 256, `snow_band.png` 512x256, `snow_crest.png` 512x256 | `snowTrack`, `snowBand` (nowe), `snowCrest` | `trail_s1_snowdrift` |
| `melt_patch.png` 256, `melt_stream.png` 512x256, `spring_drops.png`, `spring_crocus.png` 256 | `meltPatch`, `meltStream` (nowe), `springDrops`, `springCrocus` | `trail_vip_thaw` |
| `mist_pool.png` 256, `mist_river.png` 512x256, `mist_shade.png` 256 | `mistPool`, `mistRiver` (nowe), `mistShade` | `trail_mist` |

Bez zmian od v4: `paw`, `paw_shade`, `aurora`, `hot_step`, `spark_shard`, `mist_pool`. Reszta przerysowana albo nowa. Nic z v2–v4 nie było wgrane.
Ślad przełącza się na nowy wygląd sam, gdy jego tekstura ma id; do tej chwili rysuje stare `layers`.
Ikony kafelków: `v5_ikona_<id>.png` w tym folderze (7 sztuk; starsze nieaktualne), wgrać razem z teksturami (nie wcześniej: ikona pokazuje nowy wygląd).

## docs/DECYZJE.md
- R14 ślady: ślad może mieć `walk` (`Data/CosmeticStyles`): kroki, znaki na ziemi, iskry, gwiazdozbiór, kurtyny. Ruch
  liczy `Logic/TrailWalk`; świat, garderoba i rendery biorą te same liczby. Rysuje klient dla 8 najbliższych (3 na słabym
  sprzęcie), serwer tylko znakuje postać.
- R14 zorza: pasma to pionowe kurtyny 1,55 i 1,3 studa zamiast wstęg do 0,5 (wstęga z 35 studów ma ok. 7 pikseli i jest
  zwykłą smugą); kolana i ciało zostają odsłonięte, bo kurtyna stoi za łydkami.

- R14 ślady: `stands` = obraz, który wyrasta z ziemi przy kroku i stoi przodem do kamery (pióropusz śniegu, kwiaty, zjawa).
  Zawieja, Roztopy i Mglisty mają `walk`.
- R14 ślady v4, wysokość: brief „nic wyżej niż kolano” (1,35 studa) ma dwa wyjątki, bo te obrazy stoją za biegnącym i nie
  zasłaniają stroju: zjawy Mglistego Śladu (2,3 studa, z unoszeniem do 3,4) i kwiaty Roztopów (1,75, przy wyrastaniu do 2,4).
  Zawieja mieści się pod 1,35. Pilnuje `tests/trailwalk.spec.luau`.
- R14 ślady v4: `bands` = pas ziemi między dwoma krokami (zaspa, strużka, rzeka mgły); jego końce gasną razem ze swoimi krokami.
  Iskry to odłamki z obrazka (Beam), nie kule Neon.
- R14 ślady v5: pas (`bands`) wchodzi miękko: `TrailWalk.reach` zwraca zasięg, krycie i szerokość końca; `ends` nachodzi na
  następny pas, `edge` i `tip` zwężają i gaszą koniec w drodze. Obrazy stojące mogą się różnić (`vary`, `tilt`) i iść z jednym
  wiatrem (`wind`), a `influence` (LightInfluence) przyciemnia śnieg, wodę i kwiaty w nocy.
- R14 iskry v5: żarząca krawędź ma #8A5720, nie #8A4A1C z karty, bo tamten kolor test uznaje za krew (moderacja obrazów).
- R14 ślady: żywe cząstki liczy `TrailWalk.particles` (najgorszy przypadek, bieg i jazda), limit 30 pilnuje test; obrazy leżące,
  pasy i stojące liczą się razem, też najwyżej 30.

## docs/JAK-DODAC.md
- **Ślad z własnym kształtem**: `walk` w `Data/CosmeticStyles` (wzór: `trail_spark`), `layers` zostają jako wygląd do
  wgrania tekstur i `needs` = lista ich kluczy. Limity pilnuje `tests/trailwalk.spec.luau` (30 cząstek, 30 obrazów leżących
  i stojących razem, 15 odłamków). Podgląd: `tools/postac/slady/klatki.sh`, potem `plansza.py` (tła: `tlo.py`).

## docs/ANIMACJE.md (tabela tekstur efektów)
- `paw` odcisk wilczej łapy, `hotStep` promieniste pęknięcia ziemi, `aurora` promienie zorzy (kafelkuje się wzdłuż U).
- `pawShade` miękki cień łapy, `nightVeil` welon nocnej zorzy (kafelkuje się), `snowTrack` zaspa z odciskiem buta, `snowBand`
  zaspa między krokami (kafelkuje się), `snowCrest` pióropusz zwiewanego śniegu, `meltStream` strużka (kafelkuje się),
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
- Zawieja: po 0,25 s odcisk buta (`front`) i pióropusz nad nim są rysowane bliżej kamery (`ZOffset` 2,6–2,8); sprawdzić, czy patrząc od
  przodu nie nachodzą na buty.
- Odłamek leci ostrzem do przodu.
- Pióropusze, kwiaty i zjawy stoją głową do góry i nie są odwrócone lewo-prawo; to samo `BEAM_TOP` odwraca je w pionie.
