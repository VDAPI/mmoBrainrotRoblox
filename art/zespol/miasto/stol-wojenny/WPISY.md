# miasto.stol-wojenny: wpisy do plików wspólnych (v2)

Model: `art/zespol/miasto/stol-wojenny/v02.glb` (Y w górę, 1 jednostka = 1 stud, 31 siatek `<część>__<MateriałRoblox>`).
Budżet: **7 928 trójkątów** (limit 8 000; v1: 7 628), 3 PointLight (limit 3). v2: podest 4 stopnie (wierzch y = 4).
Układ modelu (glTF): przód (schody) w stronę +Z, początek układu na poziomie bruku (y = 0) na osi schodów;
krawędź podestu z = +4, stopa schodów z = +8.4, wierzch podestu y = 4, maszt z sztandarem do y = 23.9.

## 1. `src/shared/Data/Town/city.luau` → `npcs.captain`
Przód podestu ma patrzeć prosto na spawn (-30, -4); dziś `facing = 270` patrzy w bok. Proponuję też odsunąć
Kapitana o 4 studia od spawnu (wzdłuż tej samej linii), żeby między stopą schodów a spawnem zostało ~6 studów bruku:

```lua
captain = { x = -42.8, z = 8.8, facing = 315, y = 4 }, -- stands on the war table dais (miasto.stol-wojenny), 4 above the cobbles
```
- Stopy Kapitana: w modelu (glTF) `(0, 4, -3.6)` (v1: y = 3), tj. za stołem, twarzą do schodów. Pole `y = 4` (albo inny
  sposób) potrzebne, bo `TownTerrain.heightAt` da poziom bruku, a Kapitan stoi 4 studia wyżej, na podeście.
- Jeśli spot ma zostać `(-40, 6)`: punkt modelu `(-37.45, h, 3.45)`; wtedy stopa schodów jest ~2 studia od spawnu (za blisko, lepiej p. 1).

## 2. Ustawienie modelu (warstwa świata miasta / `miasto.uklad`)
- Pivot (początek układu modelu) dla spotu z p. 1: świat `(-40.25, h_bruku, 6.25)`,
  `CFrame.new(-40.25, h, 6.25) * CFrame.Angles(0, math.rad(135), 0)` (przód modelu +Z → kierunek spawnu).
- Teren: bruk placu opada lekko w lewo patrząc od spawnu (ok. 0.2 studa na stud, lewy bok podestu to mur oporowy do
  ~5.5 studa z przyporami i parapetem, prawy prawie równo z gruntem), za podestem skarpa trawy w górę ~4.5 studa.
  Model ma fundamenty do 1 studa pod gruntem; teren-kompozytor powinien dać ten spadek w `TownTerrain`, inaczej lewy mur
  zawiśnie albo schowa się w bruku.
- Kolizja: podest i schody z klocków gry (4 stopnie po 1 studzie, głęb. 1.1, szer. 8), stół 7.4 x 4.2 na wys. 3 nad podestem,
  maszt (r 0.5) i stojaki; siatki dekoracyjne (mapa, sztandar, płótno zadaszenia, trawa) `CanCollide = false`.

## 3. Światła (3 PointLight, kolor 255,186,110), pozycje w układzie modelu glTF (x, y, z)
| Światło | Pozycja | Brightness / Range |
|---|---|---|
| kosz ognia (przód-lewo podestu) | (-8.0, 9.0, 2.3) | 2.2 / 20, lekkie migotanie |
| latarnia na słupie na prawym cokole schodów | (3.8, 6.3, 7.5) | 1.2 / 14 |
| latarnia na stole (oświetla mapę) | (2.9, 7.9, -2.15) | 0.9 / 10 |
Neon: `okna__Neon` (#FFB35C), `zar__Neon` (#FF7A30, żar w koszu), `jezyk__Neon` (#FF7A30, 3 skręcone języki ognia),
`jadro__Neon` (#FFD08A, krótkie jądro ognia i płomyki świec). Dymu w modelu
nie ma (robi go gra nad koszem ognia).

## 4. docs (SESJE / DECYZJE)
- DECYZJE: „Sztandar miasta na Stole Wojennym: złoty grot na przygaszonej czerwieni #6B2B28 (z planu NPC-MIEJSCA),
  mimo że STYL.md daje sztandarom granat #1E2A44; czerwień tylko na sztandarze, lambrekinie i tarczach tego miejsca.”
