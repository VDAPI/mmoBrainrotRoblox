# miasto.krag-kamieni: wpisy do plików wspólnych (v2)

Model: `art/zespol/miasto/krag-kamieni/v02.glb` (Y w górę, 1 jednostka = 1 stud, 26 siatek `<część>__<MateriałRoblox>`).
Budżet: **7 934 trójkąty** (limit 8 000), **3 PointLight** (limit 3). Źródło: `build.py` (`python3 build.py --no-render`).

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
- Za kręgiem (−Z modelu) zbocze jest strome (v2): grunt ~5.5–6 nad drogą tuż za tarasem i dalej rośnie (+4.5 na
  następnych 25 studach). Taras jest tam wcięty w zbocze: łukowy mur oporowy od środka (z tyłu do 2.6 nad tarasem,
  po bokach niższy, do 1.6) i nad nim pas gołej ziemi z kamieniami (`ziemia__Ground`, `skala__Rock`) od korony muru
  (promień 12.7) do trawy (promień 15.5). Teren gry ma się zaczynać na zewnętrznej krawędzi tego pasa (promień 15.5,
  wysokość jak jego brzeg) i rosnąć dalej w górę; po bokach sięga wierzchu murka, inaczej będzie szpara. Fundamenty schodzą 1 stud pod grunt.
- Kolizja: taras i schody z klocków gry (taras walec r 12.5 / y 2.4, 3 stopnie po 0.8, głęb. 1.2, szer. 8), 6 kamieni
  (prostopadłościany ok. 3 × 1.8 × wys.; kamienie na -60° i 120° od osi +X są pochylone o ~5°, ich klocki kolizji
  przechylić tak samo albo dać szersze o 1 stud), ołtarz 4.5 × 2.6 × 2.2; siatki `runa`, `kanal`, `znak`, `mech`, `porost`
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
- `runa_zew__Neon` #5E8FD0 (v2): krótkie runy (2 znaki) na ścianie każdego kamienia zwróconej do drogi; płaskie
  wkładki jednostronne, jeszcze ciemniejsze niż wewnętrzne: Transparency 0.4, `CanCollide = false`, `DoubleSided` zbędne.
- `runa__Neon` #7FB8FF: runy na wewnętrznych ścianach kamieni, **przygaszone**: Transparency 0.35 (albo kolor
  #5E8FD0 bez przezroczystości, jeśli przezroczystość źle wygląda z bloom).
- `kanal__Neon` #7FB8FF: kanał w posadzce (łuki między kamieniami i 6 linii do podestu), najciemniejszy:
  Transparency 0.5.

## 5. docs (DECYZJE)
- „Krąg Kamieni Drogi: znak na ołtarzu z pierścieni, klinów i linii (3-krotna symetria), runy to własne znaki z kresek
  i klinów bez krzyżujących się belek i bez znaków podobnych do prawdziwych run (v2: usunięty znak podobny do F i schodkowy
  podobny do eihwaz, zastąpione klinami pod kreskami); żadnych symboli religijnych ani run kojarzonych z ekstremizmem.”

## 6. Materiały kamieni (v2)
Kamienie stojące są teraz z łupka: `lupek_a/b/c/d__Slate` (#5C636D, #7B7F86, #989690, #6C6A63) i `glaz_jasny__Rock`,
po 3 odcienie na kamień plamami; mech plamami u stopy (`mech__Grass`, poduszka mchu przy każdym kamieniu).
