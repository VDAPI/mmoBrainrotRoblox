# S1: pomiar prototypu otwartego świata

Co czytać i kiedy mówimy „idziemy do S2” (PLAN.md §6 S1, §7). Kod: `World/WorldBuilder` (linia startu),
`Controllers/WalkPerfController` + `/walkperf` (marsz), `Logic/WorldPerf` (format), `tests/openworld.spec.luau`.

## Jak włączyć prototyp w Studio

1. Studio, tryb edycji (nie Play). Explorer → `Workspace` → Properties → Attributes → `+`:
   nazwa `VaelOpenWorld`, typ `boolean`, zaznaczony. (Albo pasek poleceń: `workspace:SetAttribute("VaelOpenWorld", true)`.)
2. Play (F5). Serwer i klient czytają atrybut raz przy starcie; zmiana w czasie gry nic nie da.
3. Pomiar „przed”: ten sam przebieg z atrybutem `false` albo usuniętym (gra jak dziś).
4. Nie zapisuj ani nie publikuj żywego miejsca z atrybutem. Telefon: tylko kopia miejsca (prywatne miejsce testowe)
   z atrybutem, zapisana w edycji i opublikowana do tej kopii.

## Liczby do odczytania

**Serwer** (Output, po zbudowaniu ostatniej mapy, jedna linia):
`[S1 pomiar] proto=on mode=world | startup … s, background … s, all built … s after start | terrain … s in … blocks |
longest run … s (mapa) | memory … MB (TerrainVoxels …, PhysicsParts …, …) | N maps, P parts | mapa* s p (terrain s), …`

- `startup`: budowa przed startem serwisów (gracz czeka); `background`: krainy `buildLate` (w tle, z pauzami);
  `all built`: od początku budowy do ostatniej mapy. `*` przy mapie = zbudowana w tle.
- `terrain`: czysta praca nad terenem (bez pauz); `longest run`: najdłuższy kawałek bez oddania klatki.
- `memory`: `Stats:GetTotalMemoryUsageMb()` i tagi pamięci serwera.

**Klient** (marsz, konto admina): na czacie `/walkperf start`, przejść trasę, `/walkperf stop`; wynik w konsoli
klienta (F9 → Client), linie `[S1 pomiar]`: FPS p50 / p5 / średnia, najdłuższa klatka, liczba skoków > 50 ms i 10
najgorszych z pozycją, pamięć klienta min..max, części w Workspace (streaming) min..max, co 5 s wiersz z pozycją.

Skoki z winowajcą (noc 2026-12-17): przy każdym skoku w trakcie marszu konsola klienta dostaje linię
`[S1 pomiar] spike 83 ms (x, z): TownDetail.build 41 ms, Horizon.build 3 ms, …` (kroki klienta zmierzone
`Util/FrameProbe` w tej klatce, ≥ 1 ms); w podsumowaniu linia `spike` kończy się tym samym po `|`. Brak dopisku = skok
poza mierzonymi krokami (silnik: streaming, fizyka, render, GC, teleport testu).

Trasa: spawn → Brama Kupiecka (wschód) → kanion → Łąki ~200 studów w głąb → z powrotem → Brama Wąwozu (NW) → Wilczy
Wąwóz → Mroczny Bór ~200 studów → z powrotem. Ta sama trasa z prototypem włączonym i wyłączonym (tam: portale).

## Progi „idziemy do S2”

| Liczba | Gdzie | Próg | Uwagi |
|---|---|---|---|
| `startup` | Studio | < 15 s i najwyżej +30% względem `proto=off` | live ≈ 2× Studio |
| `all built` | Studio | < 60 s | gracz może wejść wcześniej, krainy dochodzą w tle |
| `longest run` | Studio | < 2 s (cel < 1 s) | live ok. 2× wolniej, limit skryptu ok. 10 s |
| `memory` serwera | Studio | najwyżej +400 MB względem `proto=off` | rośnie z terenem 2–2,5× w S2 |
| FPS p5 marszu | telefon klasy średniej | ≥ 25 (p50 ≥ 40 albo stałe 30 przy blokadzie 30 FPS) | zwłaszcza w kanionie i wąwozie |
| skoki > 50 ms | telefon | < 1 na 10 s marszu, żaden > 250 ms na styku map | pozycja w wierszu `spike` |
| pamięć klienta | telefon | max < 1500 MB i najwyżej +25% względem `proto=off` | telefony 3–4 GB zamykają aplikację wyżej |

Powyżej progu: najpierw przycinamy (PLAN §7: teren „wypiekany” w miejscu, mniejszy promień streamingu, detal w
komórkach), potem S2.

## Testy (Lune)

`lune run tests/run.luau openworld`: kwadraty map w prototypie się nie nakładają, drogi startują przy bramie i kończą
na lądzie krainy, znikają tylko portale z `WorldLayout`, bez prototypu `Data/Portals` jak dziś. Wysokości na styku
miasto/Łąki i w Wilczym Wąwozie są „pending” (linia `[pending]` w wyjściu), dopóki kanion Łąk nie dochodzi do brzegu
mapy, a `Logic/PassTerrain` nie istnieje; potem test sam sprawdza styk (≤ 2 study) i spadek drogi (< 35°).

## Wynik 2026-12-17 (Studio, PC właściciela)
- Start: prototyp 24,0 s / bez prototypu 23,8 s (+1%); wszystko zbudowane 57,8 / 56,1 s; najdłuższy bieg bez pauzy
  1,81 / 1,74 s (Bór); pamięć serwera ~6,1 / 6,2 GB; części 18 614 / 18 667. Wąwóz (PassWriter): 2,3 s.
- Spacer 203 s, 3967 st. (brama wschodnia → Łąki, brama NW → Wilczy Wąwóz → Bór): FPS p50 63, p5 29; 46 klatek > 50 ms
  (część to teleporty testu). Bez błędów w konsoli.
- Przejścia przechodzą pieszo bez portalu; Łąki i Bór rozpoznane (strefy „Polana Królików”, „Serce Puszczy”).
- Próg „start < 15 s” był za ostry: sama gra bez prototypu ma 24 s. Liczy się +30% względem wyłączonego: spełnione.
  Telefon niesprawdzony.

## S2, 2026-12-17 (Studio)
- Start 23,9 s (bez zmian), wszystko zbudowane 63,7 s (+6 s: góry wypełniające luki, FillerWriter 6,5 s); najdłuższy
  bieg 1,92 s. Spacer 282 s / 5961 st.: FPS p50 61, p5 28. Bez błędów.
- Spalony Bród i Popielne Schody przechodzą pieszo od końca do końca (MoveTo ponawiane co 3 s: Humanoid.MoveTo
  sam przerywa po 8 s, to nie był korek). 4 wozy i 4 woźnice stoją na ziemi; Tamir (Oaza Karawan) stoi na pagórku
  24 st. nad wozem.
