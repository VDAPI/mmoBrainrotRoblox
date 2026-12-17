# Iglica Wyrmów v01 – wpisy do plików wspólnych (do przeniesienia przez Producenta)

## Model
- `art/zespol/swiat/iglica-wyrmow/v01.glb` (kopia: `/mnt/project-files/zespol/swiat/R03/do_wgrania/iglica_wyrmow_v01.glb`)
- Źródło: `build.py` (`/tmp/bpyenv/bin/python build.py` → GLB + 3 rendery; `--no-render` tylko GLB), montaż `montage.py` (python3 + PIL).
- Skala 1 j. = 1 stud, Y w górę. Środek podstawy w (0,0,0); półka bazowa na Y=40, cokół sięga do Y=-40 (wkopać w teren
  na szczycie turni). Wysokość ok. 336 (skała do 300, lodowa korona do 336), obrys ok. 220 × 225.
- 14 986 trójkątów, 9 siatek = 9 materiałów (jedna siatka na materiał, każda < 4k tri, więc mieści się w limicie MeshPart).

## Materiały → Roblox (propozycja)
| siatka | kolor | Roblox |
|---|---|---|
| Iglica_skala | #434954 | Slate |
| Iglica_skala_jasna | #5E6672 | Slate |
| Iglica_snieg | #DCE5F0 | Snow / SmoothPlastic |
| Iglica_lod (żebra, sople, kryształy) | #A9DDF0 | Ice albo Glass, Transparency 0.15 |
| Iglica_lod_blask (żyły, korona, sigile) | #8FE3FF | Neon (to „półświecący” lód) |
| Iglica_luska | #3D7390 | SmoothPlastic, Reflectance 0.1 |
| Iglica_jajo | #CCD8E2 | SmoothPlastic |
| Iglica_ogien | #FFB35C | Neon + PointLight (Range 24, Brightness 1.4, kolor 255,170,100) |
| Iglica_zelazo | #2A292B | Metal |

## Rozgrywka / kolizja
- Chodliwe: półka bazowa (szer. 26–30), niższy taras cokołu (~14), spiralna ścieżka 1,2 obrotu z Y=40 do Y=150
  (szer. ≥ 12 na płatach, szerzej w bruzdach, nachylenie ok. 20°), półka gniazda na końcu ścieżki (Y≈150, ok. 66 × 47).
  Dwie wyższe półki gniazd (Y≈96 i Y≈212) – tylko z powietrza / dla wyrmów.
- Kolizja: `Iglica_skala`, `Iglica_skala_jasna`, `Iglica_snieg` → CollisionFidelity PreciseConvexDecomposition;
  albo prościej: niewidzialne Party (półka, rampa z segmentów, półka gniazda). Reszta (lód, łuski, ogień) CanCollide=false.
- Miejsca na spawny: frost wyrmy na trzech półkach gniazd; gracze wchodzą przez dwa monolity z żagwiami od strony
  przełęczy (kąt −100°, oś −Y w Blenderze = +Z w Roblox po imporcie, sprawdzić orientację przy wstawianiu).

## Docs (do PROGRESS / DECYZJE)
- 2026-12-17 swiat.iglica-wyrmow v1: punkt orientacyjny Lodowych Szczytów, karta R03; sigile własne („oko wyrma”:
  migdał z źrenicą, rogi, trzy pazury, skrzydła), bez prawdziwych symboli religijnych; bez krwi.
