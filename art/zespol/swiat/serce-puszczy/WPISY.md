# swiat.serce-puszczy v1 — wpisy do plików wspólnych (do przeniesienia przez Producenta)

## Pliki
- Źródło: `art/zespol/swiat/serce-puszczy/build.py` (w pełni proceduralne, `--glb --samples 24 --out v01`),
  montaż: `montage.py v01` (systemowy python3 + PIL).
- `v01.glb` → `/mnt/project-files/zespol/swiat/R03/do_wgrania/serce-puszczy_v01.glb`
- Rendery `v01_1..3.png`, montaż `v01_montaz.png` → `/mnt/project-files/zespol/swiat/R03/serce-puszczy/`

## Wymiary i budżet (zmierzone)
- 19 822 trójkątów (limit 20 000), 35 meshy, 11 materiałów (płaskie kolory, bez tekstur).
- Wysokość 128.5 studa (korona ~95–118, martwe konary do 128), zasięg korzeni ok. 140 × 140 studów.
- Pień: promień 35 przy ziemi, ok. 18 w talii. Drzwi od południa (−Z w Roblox po Y-up = −Y w Blenderze): ok. 9 × 26.
- Prześwit pod łukami korzeni (środek − promień): duże 12–14, małe ok. 10.5; Korzeń-Brama nad traktem ok. 27.

## Do Roblox (dla `dyrektor-tech` / `teren-kompozytor`)
- Nazwy `<Część>__<MaterialRoblox>`; `_K` = CanCollide true (Pien_K, Korzen_1..8_K, Korzen_Brama_K, Konary_K),
  CollisionFidelity PreciseConvexDecomposition dla korzeni (łuki do przechodzenia). Reszta CanCollide false:
  Korona*, Pnacza, Grzyby, Runy, Strakowce, Latarnie, Konary_martwe, Korzenie_male, Wnetrze*.
- `*_Mech__Grass` to ściany tej samej bryły co kora (dzielone wg materiału): CanCollide false, kolizję daje kora.
- Neon: Grzyby/Strakowce #5FE0CC, Runy #62C6F2, Latarnie #FFB35C. Światła do dodania w Studio:
  PointLight ciepły w 4 latarniach (Range 16, Brightness 1.5), 1 chłodny PointLight w dziupli (Range 28, #73FFEB),
  2–3 chłodne SurfaceLight/PointLight przy grzybach na pniu (Range 18). Zero skryptów.
- Pivot: środek pnia na poziomie gruntu (0,0,0); korzenie schodzą do −6, więc teren może je przykryć.
- Trakt podchodzi od południa przez Korzeń-Bramę prosto do drzwi dziupli; wnętrze ma podłogę (Wnetrze_Dno).

## Proponowane wpisy
- `docs/zespol/swiat/R03/karty.json`: karta `swiat.serce-puszczy` v1, obraz `R03/serce-puszczy/serce-puszczy_v01_montaz.png`.
- `docs/DECYZJE.md`: „Punkt orientacyjny Mrocznego Boru = Serce Puszczy: chłodny turkus (grzyby, runy, strąki) na
  granatowym zmierzchu + ciepłe latarnie leśnego ludu przy wejściu (kontrast stylu C)”.
- Runy są wymyślone (rowek z kreskami, szewrony, pierścienie) — nie ma w nich prawdziwych pism ani symboli religijnych.
