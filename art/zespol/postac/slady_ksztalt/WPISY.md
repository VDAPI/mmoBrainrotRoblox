# postac.slady_ksztalt v3: wpisy do plików wspólnych (runda R14)

## Do wgrania (właściciel albo operator Studio)
Tekstury z `art/vfx/`, id wpisać w `src/shared/Data/VfxTextures.luau`:

| Plik | Klucz | Kto używa |
| --- | --- | --- |
| `paw.png` 256 | `paw` | `trail_s2_pawprints` |
| `paw_shade.png` 128 | `pawShade` | `trail_s2_pawprints` (nowe w v3) |
| `hot_step.png` 256 | `hotStep` | `trail_spark` (przerysowane w v3: stara wersja nieaktualna) |
| `aurora.png` 512x256 | `aurora` | `trail_s1_aurora` |
| `night_veil.png` 512x256 | `nightVeil` | `trail_s2_aurora` (nowe w v3) |
| `snow_track.png`, `snow_crest.png` 256 | `snowTrack`, `snowCrest` | `trail_s1_snowdrift` |
| `melt_patch.png`, `spring_drops.png`, `spring_crocus.png` 256 | `meltPatch`, `springDrops`, `springCrocus` | `trail_vip_thaw` |
| `mist_pool.png`, `mist_shade.png` 256 | `mistPool`, `mistShade` | `trail_mist` |

Ślad przełącza się na nowy wygląd sam, gdy jego tekstura ma id; do tej chwili rysuje stare `layers`.
Ikony kafelków: `v3_ikona_<id>.png` w tym folderze (7 sztuk; `ikona_<id>.png` to v2), wgrać razem z teksturami (nie wcześniej: ikona pokazuje nowy wygląd).

## docs/DECYZJE.md
- R14 ślady: ślad może mieć `walk` (`Data/CosmeticStyles`): kroki, znaki na ziemi, iskry, gwiazdozbiór, kurtyny. Ruch
  liczy `Logic/TrailWalk`; świat, garderoba i rendery biorą te same liczby. Rysuje klient dla 8 najbliższych (3 na słabym
  sprzęcie), serwer tylko znakuje postać.
- R14 zorza: pasma to pionowe kurtyny 1,55 i 1,3 studa zamiast wstęg do 0,5 (wstęga z 35 studów ma ok. 7 pikseli i jest
  zwykłą smugą); kolana i ciało zostają odsłonięte, bo kurtyna stoi za łydkami.

- R14 ślady v3: `stands` = obraz, który wyrasta z ziemi przy kroku i stoi przodem do kamery (fala śniegu, kwiaty, zjawa).
  Zawieja, Roztopy i Mglisty mają `walk`. Najwyższy obraz: zjawa 2,3 studa, za biegnącym, nie na postaci.
- R14 ślady: żywe cząstki liczy `TrailWalk.particles` (najgorszy przypadek, bieg i jazda), limit 30 pilnuje test.

## docs/JAK-DODAC.md
- **Ślad z własnym kształtem**: `walk` w `Data/CosmeticStyles` (wzór: `trail_spark`), `layers` zostają jako wygląd do
  wgrania tekstur i `needs` = lista ich kluczy. Limity pilnuje `tests/trailwalk.spec.luau` (30 cząstek, 30 znaków,
  15 Neonów). Podgląd: `tools/postac/slady/klatki.sh`, potem `plansza.py` (tła: `tlo.py`).

## docs/ANIMACJE.md (tabela tekstur efektów)
- `paw` odcisk wilczej łapy, `hotStep` promieniste pęknięcia ziemi, `aurora` promienie zorzy (kafelkuje się wzdłuż U).
- `pawShade` miękki cień łapy, `nightVeil` welon nocnej zorzy (kafelkuje się), `snowTrack` zaspa z odciskiem buta, `snowCrest`
  fala śniegu, `meltPatch` roztopiona polana, `springDrops` przebiśniegi, `springCrocus` krokusy, `mistPool` wir mgły,
  `mistShade` zjawa. Rysuje je `tools/vfx/trail_draw.py`; śnieg, kwiaty i zjawa mają własne kolory.

## docs/MAPA-KODU.md
- Ślady z kształtem: `Logic/TrailWalk`, `Logic/TrailPieces`, `client/Vfx/TrailFx`, `client/Vfx/PreviewTrail`,
  `client/Controllers/TrailController`, `tools/postac/slady/`.

## Do obejrzenia w Studio po wgraniu
- Jasny brzeg zorzy ma być na dole. Jeśli jest na górze: `BEAM_TOP` (Nocna Zorza) albo `TOP_END` (Zorza) w `Vfx/TrailFx`.
- Znaki na ziemi nie migają na zboczu; jasność gwiazd i pękniętej ziemi z bloomem.
- Fale, kwiaty i zjawy stoją głową do góry i nie są odwrócone lewo-prawo; to samo `BEAM_TOP` odwraca je w pionie.
