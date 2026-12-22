# miasto.furtka (R13): Furtka Królicza, wpisy dla integracji (dyrektor-tech, teren-kompozytor)

Brama południowo-wschodnia (przy wzgórzu łowców) w slocie bramy muru. Jedno źródło:
`build.py --version 1|2 [--render 1,2,3] [--samples 24] [--no-glb]` (Blender 5.3 bpy, Cycles), montaż `karta.py 1|2`.
Zestaw kamienia, łuków, latarń i ashlaru wzięty z `brama-kupiecka` (R12, jej v3: brudny ciepły kamień, ciemny cokół
do z ≈ 3, zacieki, ciemne strzelnice).

## Wspólne
- Osie: Blender (x, y, z) → GLB (x, z, −y). Mur wzdłuż X, oś muru y = 0 (lica y = ±3), **front (na zewnątrz, wzgórze
  łowców) = Blender −Y = GLB +Z**, miasto = +Y. 1 jednostka = 1 stud. Pivot: x = środek przejazdu, y = oś muru,
  z = 0 = podłoga przejazdu (próg). Kawałki muru (6 × 16, blanki od zewnątrz) od budynku do x = ±15 (GATE_HALF).
- Przejazd: **12 szer. (światło 10,9 między otwartymi skrzydłami) × 14 wys.**, w środku nic; skrzydła z desek
  z poziomymi okuciami otwarte płasko przy ścianach przejazdu. Podłoga: płyty Cobblestone z 0,03–0,07.
- Siatki `frt_<materiał>__<MateriałRoblox>` (jedna MeshPart na materiał). Nowe materiały: `rog` #D8CBB0 (poroże,
  czaszka), `rog_ciemny` #7A6650 (róże poroża), `piaskowiec` #B7A383 Sandstone (płaskorzeźby zajęcy), `rzezba`
  #8A6A48 Wood (deska trofeum, wiatrownice), `gont` #4E3B2E / `gont_listwy` #2C2119 WoodPlanks (dach v2).
  **0 PointLight**, bez tekstur, Neon tylko w oknach i latarniach.
- Bez krzyży: poroże jako V/lira (bez poziomej belki przez środek, czaszka w dół), okucia wrót tylko poziome (bez Z
  i X), wiatrowskaz = zając na pręcie z kulą (bez ramion kierunków i strzałki), szczyt v2 tylko z pionowymi listwami,
  wiatrownice schodzą się w kalenicy bez krzyżujących końców, okna z dwoma pionowymi szczeblinami, latarnie na
  kamiennych wspornikach albo słupkach (bez wysięgników).

## v1 „Baszta z gankiem”
| plik | trójkąty | siatki | wymiary x × y × z (studs) |
|---|---|---|---|
| `v1.glb` | 6 651 / 8 000 | 29 | 32,0 × 16,0 × 37,5 (x −15,1…17,0; y −9,0…7,0; z −0,2…37,3) |

- Kamienna furtka 20 × 9 (x ±10, y −5…4), łuk półkolisty 12 × 14, od frontu blanki (z 21–24,1), za nimi stromy
  łupkowy dach dwuspadowy (kalenica 28,6 wzdłuż muru) ze szczytami z kamienia i oświetlonymi okienkami, komin.
- Nad łukiem: drewniana tarcza-trofeum z czaszką jelenia i porożem (do z ≈ 22,7, w luce między blankami),
  po bokach dwie płyty z płaskorzeźbą siedzącego zająca (piaskowiec), zające patrzą na poroże.
- Latarnie (Neon) na wspornikach: front (±8,3; −5,6; 6,6), od miasta (−8,4; 4,6; 6,6).
- Wieżyczka okrągła (8-boczna) r 2,7 w narożu (12,9; −4,9): kamień do 20,4, drewniany ganek wokół (podłoga na
  zastrzałach, deskowa balustrada z listwami, 8 słupków), stożek z łupka do 33, złoty zając-wiatrowskaz do 37,3.
  Ganek wystaje do x 16,6 (1,6 poza GATE_HALF, nad koroną muru gry: z ≥ 20).
- Od miasta: drzwi do wartowni, okna (2 świecące, 1 z okiennicami), stos drewna, beczka, skrzynia.

## v2 „Łowiecka chata nad bramą”
| plik | trójkąty | siatki | wymiary x × y × z (studs) |
|---|---|---|---|
| `v2.glb` | 7 280 / 8 000 | 31 | 32,4 × 16,5 × 37,3 (x −17,4…15,1; y −9,5…7,0; z 0…37,3) |

- Kamienny blok 17 × 8,5 (x ±8,5, y −4,5…4) do z 16,2, łuk ostry 12 × 14,25; na nim nadwieszona o 1 drewniana
  chata z muru pruskiego (z 17,1–23,4, 4 strony, okna świecące i z okiennicami), stromy dach z gontu (kalenica 35
  prostopadle do muru) z szczytem frontowym z desek, rzeźbionymi wiatrownicami i dużym porożem na tarczy (s 1,2).
- Na belce pod nadwieszeniem fryz: 4 zające (kość) zwrócone do środka bramy.
- Czworoboczna wieża 5,4 × 5,4 z przodu po lewej (x −15,4…−10, y −6,6…−1,2): kamień do 19,6, ganek (nadwieszony
  o 1 na zastrzałach, deskowa balustrada, słupy, otwarte okno-drzwi), czterospadowy dach z gontu do 32,6, zając-
  wiatrowskaz. Okap wieży wystaje do x −17,4 (2,4 poza GATE_HALF, z ≥ 18).
- Latarnie (Neon): słupki kamienne przed bramą (±8; −8,9; 4,65), wspornik od miasta (7,75; 4,6; 6,6).
- Od miasta: okienko w szczycie, stos drewna, beczki, skrzynia.

## Kit (propozycja)
Slot bramy SE (Furtka Królicza) w `Data/Kit.luau`: model `city_gate_small_01` = wybrana wersja, `fit = "width"`,
`size = 30`, `sink` 0 (dół = 0); jeśli gra trzyma stare ustawienie bramy z frontem do +Y, obrót o 180°.
Światła gry (LightBudget) proponuję przy latarniach z tabel wyżej.
