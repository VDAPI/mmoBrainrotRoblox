# Obszar: wnętrza jaskiń (`jaskinie`)

Wątek (Producent): „Dopracuj wygląd jaskiń w środku” · start 2026-12-23 · stan: R01 ocenione 4 × 100 (w grze po imporcie), R02 na stronie odbioru, R03 w robocie

## Cel
Właściciel 2026-12-23: „dopracować grafikę jaskiń w środku”. Gracz wchodzi do jaskini i ma poczuć, że trafił do miejsca, w
którym ktoś (albo coś) mieszka: gęsto, nastrojowo, z jednym widokiem „wow” w każdej jaskini i z czytelną, wolną
przestrzenią do walki w środku sal.

## Stan zastany (podglądy z `tools/maps/caveview.py`)
- Sale mają 100–150 studów średnicy, a stoi w nich po 5–10 drobiazgów z klocków (cała Kryjówka: 234 klocki, 7 świateł).
  Z oczu gracza widać gołą miskę: równa ziemia, równa ściana, płaskie sklepienie.
- Ściany to sam teren: bez skał, kolumn, półek, łuków przy przejściach; sale wyglądają tak samo.
- Rekwizyty za małe do skali sal (stół 10 st. w sali 150 st.), światło w 1–2 punktach, brak kontrastu ciepłe / chłodne.

## Biblia stylu
- `docs/wyglad/STYL.md` (kierunek C, chłodny zmierzch) pod ziemią: chłodna, ciemniejsza skała i powietrze w kolorze jaskini
  (`docs/WYGLAD.md` §4.3), a ciepłe, małe i najjaśniejsze punkty to ogień, latarnie, okna, żar. Kryształy, grzyby i mech
  świecą w kolorze jaskini, ale oszczędnie.
- Duże bryły najpierw: 3–5 rzeczy na salę wysokich na 15–35 studów, potem średnie (6–12), na końcu drobiazgi.
- Skala: gracz 5,6 studa, przejścia 16–20 szerokości.
- Bez krwi i ran, bez symboli religijnych (krzyże też przypadkowe: z belek, szczebli, skrzyń), nic, co wygląda jak
  szubienica. Kości i czaszki tak, czyste.

## Budżety
| Rzecz | Trójkąty | Uwagi |
|---|---|---|
| Jedna siatka (część) | < 5 000 | części łączone po materiale, `<prefiks>_<część>__<Materiał Roblox>` |
| Model „scena” (25–60 st.) | ≤ 9 000 | 1–2 na salę |
| Skała z zestawu | 300–1 500 | wielokrotnie użyta, obroty i skale |
| Cała jaskinia ustawiona | ≤ 150 000, unikalnie ≤ 60 000 | gracz widzi naraz 1–2 sale |
| Światła (PointLight) | ≤ 5 na salę, zasięg ≤ 40 | naraz świeci 12–24 najbliższych; reszta to Neon |

## Miejsce na modele (twarde reguły gry)
- Środek sali (`core`) zostaje wolny: nic, co ma kolizję, i nic wyższego niż 0,5 studa. Płaskie rzeczy (dywan, tory, kości,
  kałuża, bruk) wolno.
- Pas przy ścianie ma 10–25 st. głębokości: modele „łukiem wzdłuż ściany” (szerokie 25–60, głębokie 8–20), wchodzące w skałę.
- Powyżej 14 studów nad podłogą wolno wszystko (galerie, mosty linowe, korzenie, żyrandole, sieci): to najlepszy sposób na
  zapełnienie środka sali. Kamera gracza przez to przechodzi (bez kolizji).
- Przejścia, wyjście, punkt odrodzenia, brama bossa, żyły rudy: wolne. Sprawdza `tools/maps/cavespots.py --check`.

## Rzeczy
| Id | Pliki | Stan |
|---|---|---|
| `jaskinie.skaly` | `art/zespol/jaskinie/skaly/` | 100, `Data/CaveModels` |
| `jaskinie.kryjowka` (meadows_hideout, 7–12) | `art/zespol/jaskinie/kryjowka/` | 100, `Data/CaveModels` |
| `jaskinie.kopiec` (meadows_burrow, 12–16) | `art/zespol/jaskinie/kopiec/` | 100, `Data/CaveModels` |
| `jaskinie.mchy` (meadows_cave, 16–20) | `art/zespol/jaskinie/mchy/` | 100, `Data/CaveModels` |
| `jaskinie.nora`, `kurhan`, `krypta` (Mroczny Bór) | `art/zespol/jaskinie/<rzecz>/` | w grze, poprawione w R05 i R06 |
| `jaskinie.kopalnia`, `leze`, `kuznia` (Pustkowia) | `art/zespol/jaskinie/<rzecz>/` | w grze, poprawione w R05–R06 |
| `jaskinie.grota`, `twierdza`, `serce` (Szczyty) | `art/zespol/jaskinie/<rzecz>/` | w grze, poprawione w R05–R06 |

Sale bossów (`dungeon_*`, `CaveDress/GoblinThrone, Tomb, Furnace, DragonLair`) należą do wątku „Dopracuj bossów i ich sale”.
Zmiana w `CaveDress/Kit`, `CaveTerrain`, `CaveLayout` = wiadomość do tego wątku.
