# miasto.krag-kamieni: wpisy do plików wspólnych (v1)

Model: `art/zespol/miasto/krag-kamieni/v01.glb` (Y w górę, 1 jednostka = 1 stud, 20 siatek `<część>__<MateriałRoblox>`).
Budżet: **7 558 trójkątów** (limit 8 000), **3 PointLight** (limit 3). Źródło: `build.py` (`python3 build.py --no-render`).

Układ modelu (glTF): początek na środku kręgu, y = 0 na poziomie drogi u stopy schodów; schody w stronę **+Z**.
Wierzch tarasu y = 2.4 (3 stopnie po 0.8), promień tarasu 12.5, kamienie na promieniu 8.4 (wys. 9.5–14 nad tarasem),
okrągły podest y = 2.8 (r 3.4), ołtarz z blatem na y ≈ 5.0. Stopa schodów z = +16.1, latarnie przy schodach x = ±5.9.

## 1. Pozycja (dla `miasto.uklad` / `src/shared/Data/Town/city.luau`)
(250, -5) z NPC-MIEJSCA leży na osi drogi od bramy wschodniej (brama x = 270, przejazd wzdłuż z = 0, droga ~18 szer.),
a taras ma średnicę 25 + 3.6 schodów. Proponuję środek kręgu na południowym poboczu, naprzeciw Kapliczki Niepamięci
(240, 10), schodami do drogi:
- pivot: `CFrame.new(248, h_drogi, -24)` (bez obrotu: +Z modelu = +Z świata, czyli schody do drogi); stopa schodów
  wypada na z ≈ -7.9, tuż przy krawędzi drogi.
- Teodor: stopy w modelu (glTF) `(0, 2.8, -2.0)`, za ołtarzem, twarzą do schodów (+Z). Dla pivotu wyżej:
  ```lua
  portalmaster = { x = 248, z = -26, facing = <kierunek +Z w konwencji rot>, y = 2.8 }, -- on the dais of the Ring of Waystones (miasto.krag-kamieni)
  ```
  Pole `y` (wysokość nad gruntem) potrzebne jak przy Kapitanie (`miasto.stol-wojenny`): `TownTerrain.heightAt` da
  poziom drogi, a Teodor stoi 2.8 wyżej. Dziś `portalmaster` nie ma wpisu w `npcs` city.luau (stoi gdzie indziej);
  programista dopisuje go albo przesuwa obecny spot.

## 2. Teren
- Grunt opada w lewo patrząc od drogi (w stronę -X modelu, ~0.14 studa na stud): lewy bok tarasu to mur oporowy do ~4
  studów z głazami u stopy, prawy przód prawie równo z gruntem.
- Za kręgiem (−Z modelu) skarpa trawy rośnie do ~3.5 nad drogę: tam taras jest wcięty w zbocze, a niski łukowy murek
  od środka (do 1.6 nad tarasem, z płytami-siedziskami) trzyma ziemię. Teren gry musi tam sięgać wierzchu murka, inaczej
  będzie szpara za murkiem. Fundamenty schodzą 1 stud pod grunt.
- Kolizja: taras i schody z klocków gry (taras walec r 12.5 / y 2.4, 3 stopnie po 0.8, głęb. 1.2, szer. 8), 6 kamieni
  (prostopadłościany ok. 3 × 1.8 × wys.), ołtarz 4.5 × 2.6 × 2.2; siatki `runa`, `kanal`, `znak`, `mech`, `porost`
  `CanCollide = false`.

## 3. Światła (3 PointLight), pozycje w układzie modelu glTF (x, y, z)
| Światło | Pozycja | Kolor | Brightness / Range |
|---|---|---|---|
| latarnia przy schodach, lewa | (-5.9, 6.0, 15.2) | 255,186,110 | 1.4 / 16 |
| latarnia przy schodach, prawa | (5.9, 6.0, 15.2) | 255,186,110 | 1.4 / 16 |
| znak na ołtarzu | (0, 7.2, 0.6) | 127,184,255 | 1.0 / 18, bez migotania (wolne pulsowanie ±10% opcjonalnie) |

Latarnie mają zostać najjaśniejsze w kadrze (brief): nie podnosić jasności niebieskiego światła ponad 1.0.

## 4. Neon (bez PointLight)
- `okna__Neon` #FFB35C: szkło latarni.
- `znak__Neon` #7FB8FF: znak na blacie ołtarza (dwa pierścienie, trzy kliny, trzy linie), pełny Neon.
- `runa__Neon` #7FB8FF: runy na wewnętrznych ścianach kamieni, **przygaszone**: Transparency 0.35 (albo kolor
  #5E8FD0 bez przezroczystości, jeśli przezroczystość źle wygląda z bloom).
- `kanal__Neon` #7FB8FF: kanał w posadzce (łuki między kamieniami i 6 linii do podestu), najciemniejszy:
  Transparency 0.5.

## 5. docs (DECYZJE)
- „Krąg Kamieni Drogi: znak na ołtarzu z pierścieni, klinów i linii (3-krotna symetria), runy to własne znaki z kresek
  i klinów bez krzyżujących się belek; żadnych symboli religijnych ani run kojarzonych z ekstremizmem.”
