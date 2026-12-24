# postac.slady_ksztalt v10: wpisy do plików wspólnych (runda R14)

## Do wgrania (właściciel albo operator Studio)
Zawieja: `/mnt/project-files/zespol/postac/R14/slady_ksztalt/do_wgrania_v10_zawieja/` (cztery tekstury i ikona). Pozostałe sześć
śladów: `do_wgrania_v8/`, z tamtego folderu pominąć `snow_track`, `snow_band`, `snow_hook`, `snow_gust` i ikonę Zawiei. Źródła
w `art/vfx/`, id wpisać w `src/shared/Data/VfxTextures.luau`:

| Plik | Klucz | Kto używa |
| --- | --- | --- |
| `paw.png` 256, `paw_shade.png` 128 | `paw`, `pawShade` | `trail_s2_pawprints` |
| `aurora.png` 512x256 (w repo od integracji `aurora_curtain.png`) | `auroraCurtain` (było `aurora`; ten klucz ma awans) | `trail_s1_aurora` |
| `night_veil.png` 512x256, `star_thread.png` 256x64 | `nightVeil`, `starThread` (nowe) | `trail_s2_aurora` |
| `hot_step.png` 256, `spark_shard.png` 256x64 | `hotStep`, `sparkShard` (nowe) | `trail_spark` |
| `snow_band.png`, `snow_wisp.png`, `snow_gust.png` 512x256, `snow_clot.png` 128 | `snowBand`, `snowWisp`, `snowGust`, `snowClot` (nowe) | `trail_s1_snowdrift` |
| `melt_patch.png` 256, `melt_stream.png` 512x256, `spring_drops.png`, `spring_crocus.png` 256 | `meltPatch`, `meltStream` (nowe), `springDrops`, `springCrocus` | `trail_vip_thaw` |
| `mist_pool.png` 256, `mist_river.png` 512x256, `mist_shade.png` 256 | `mistPool`, `mistRiver` (nowe), `mistShade` | `trail_mist` |

Od v9: wszystkie cztery tekstury Zawiei przerysowane (v9 nie wgrywać). Od v8: przerysowane `snow_band`, `snow_gust`, nowe `snow_wisp`, `snow_clot`; `snow_track` i `snow_hook` wypadły. Reszta bez zmian. Nic z v2–v9 Zawiei nie było wgrane.
Ślad przełącza się na nowy wygląd sam, gdy jego tekstura ma id; do tej chwili rysuje stare `layers`.
Ikony kafelków: `v10_ikona_trail_s1_snowdrift.png` (paczka v10) i `v6_ikona_<id>.png` pozostałych sześciu (paczka v8), wgrać razem z teksturami (nie wcześniej: ikona pokazuje nowy wygląd).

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
- R14 Zawieja v9: haki v8 wyrzucone (wyglądały jak rogi). Nisko po ziemi płynie do tyłu sypki, półprzezroczysty śnieg (`bands`, `flow`),
  a z niego kroki wyrywają postrzępione podmuchy zgięte ok. 38 stopni do tyłu (`stands`, `sweep`). Bez odcisków buta i bez ikonek płatków. Wszystko pod kolanem (1,35 studa).
- R14 Zawieja v9: co 9 kroków (2,5 s) trzy podmuchy jeden z drugiego tworzą długi łuk (ponad dwa razy dłuższy); rwie się od końca do nasady w 0,45 s
  (`tear`), a wzdłuż niego lecą miękkie kłęby śniegu (`snowClot`, 65% krycia, gasną w locie).
- R14 Zawieja v9: rysunek jest gruby i miękki, bo z 35 studów widać go sześć razy mniejszego; ostre krawędzie i cienkie linie robią z niego
  wodę albo papier.
- R14 Zawieja v10: podmuchy idą w cyklu 9 kroków (`Stand.at`): 1. krok bez podmuchu, 4. długi, 7. i 8. po drugiej stronie stopy,
  mniejszy podmuch naprzeciw tylko przy czterech z nich; długość ±30% (`uneven`), kąt ±12 stopni. Równe naprzemienne podmuchy
  wyglądały jak ość ryby. Dół tekstur podmuchów gaśnie nierówno (bez cienia na ziemi), najciemniej jest w środku bryły:
  ciemny dół obrazka stojącego robi na śniegu prostą kreskę.
- R14 Zawieja v10, koszt: 8–9 obrazów stojących naraz zamiast 12, bez kłębu pyłu przy pięcie; wyrośnięty podmuch przelicza się
  co drugą klatkę (`LEANS`), a gdy gracz stoi i ślad zgasł, `TrailFx.update` kończy się od razu.
- R14 ślady v9: nowe pola `Band.flow`, `Stand.sweep` / `stray` / `stretch` / `slump` / `tear`, `Burst.sweep`; usunięte `Mark.front`,
  `Stand.lean` / `fling` (używała ich tylko Zawieja v8). Pozostałe sześć śladów rysuje się identycznie (porównane klatki).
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
- `paw` odcisk wilczej łapy, `hotStep` promieniste pęknięcia ziemi, `auroraCurtain` promienie zorzy (kafelkuje się wzdłuż U).
- `pawShade` miękki cień łapy, `nightVeil` welon nocnej zorzy (kafelkuje się), `snowBand` sypki
  śnieg gnany po ziemi (kafelkuje się na dwa kroki), `snowWisp` i `snowGust` dwa podmuchy śniegu (+U = z wiatrem), `snowClot` miękki kłąb śniegu, `meltStream` strużka (kafelkuje się),
  `mistRiver` rzeka mgły (kafelkuje się), `sparkShard` odłamek iskry, `starThread` nić między gwiazdami, `meltPatch` roztopiona polana, `springDrops` przebiśniegi, `springCrocus` krokusy, `mistPool` wir mgły,
  `mistShade` zjawa. Rysuje je `tools/vfx/trail_draw.py`; śnieg, kwiaty i zjawa mają własne kolory.

## docs/MAPA-KODU.md
- Ślady z kształtem: `Logic/TrailWalk`, `Logic/TrailPieces`, `client/Vfx/TrailFx`, `client/Vfx/PreviewTrail`,
  `client/Controllers/TrailController`, `tools/postac/slady/`.

## Do obejrzenia w Studio po wgraniu
- Jasny brzeg zorzy ma być na dole. Jeśli jest na górze: `BEAM_TOP` (Nocna Zorza) albo `TOP_END` (Zorza) w `Vfx/TrailFx`.
- Znaki na ziemi nie migają na zboczu; jasność gwiazd i pękniętej ziemi z bloomem.
- Pas między krokami nie ma szwu ani twardego końca (`Segments = 12` w `Vfx/TrailFx`, bez tego przezroczystość liczy się tylko
  na dwóch końcach) i nie przykrywa kałuży.
- Zawieja: śnieg po ziemi ma płynąć do tyłu, od gracza (odwrotnie: znak `band.flow` w `TrailWalk.start`).
- Zawieja: podmuch leży w swoim kierunku i tylko pochyla się do kamery; sprawdzić z boku i z góry, czy dół nie wchodzi w ziemię na zboczu.
- Zawieja: grudki po urwanym podmuchu lecą na zewnątrz i do tyłu, nie do gracza (odwrotnie: znak w `TrailWalk.throwAt`).
- Zawieja: `Segments = 12` przy podmuchach (`tear`), bez tego nie rwą się od końca.
- Odłamek leci ostrzem do przodu.
- Kwiaty i zjawy stoją głową do góry i nie są odwrócone lewo-prawo; to samo `BEAM_TOP` odwraca je w pionie.
