# swiat.wulkan v01 – wpisy do plików wspólnych (do przeniesienia przez Producenta / dyrektor-tech)

## Import (operator-studio / dyrektor-tech)
- Plik: `do_wgrania/wulkan_v01.glb` (= `art/zespol/swiat/wulkan/v01.glb`), 6 siatek = 6 MeshPartów, wspólny środek
  podstawy w (0,0,0), 1 jednostka = 1 stud. Strona z lawą patrzy na południe (-Y w Blenderze → +Z w Roblox), czyli
  ma stać lawą w stronę miasta.
- Wymiary: stożek z podstawą ok. 820 studów (z łagodnym „fartuchem” do ok. 1040), krawędź krateru ~400–440, pióropusz
  do ~920 nad podstawą. Podstawę zakopać ok. 5 studów w terenie Pustkowi.
- Trójkąty: Stozek 7280, Lawa 1876, Pioropusz 4160, Ruiny 2660, Skaly 3350, Latarnie 132 = **19 458** (limit 20k).
- Kolory w kolorach wierzchołków (COLOR_0); jeśli import Roblox ich nie pokaże, ustawić Color części jak niżej.

| MeshPart | Material Roblox | Color | Kolizja |
|---|---|---|---|
| Wulkan_Stozek | Basalt | #2C2E33 (vertex colour) | PreciseConvexDecomposition, CanCollide tylko dolne zbocza w zasięgu gracza (albo teren Roblox pod spodem) |
| Wulkan_Lawa | Neon | #FF6A12 | CanCollide=false; obrażenia od lawy osobną strefą (nie w modelu) |
| Wulkan_Pioropusz | SmoothPlastic, CastShadow=false | #47454C | CanCollide=false, CanQuery=false |
| Wulkan_Ruiny | Slate | #A7A49D | Box/Hull |
| Wulkan_Skaly | Basalt | #3D3F46 | Hull |
| Wulkan_Latarnie | Neon | #FFB35C | CanCollide=false |

## Światło (MapLooks / vfx-artysta, opcjonalnie)
- PointLight w kraterze (0, 405, 0 względem podstawy), Color #FF7A30, Range 60, Brightness 4 – podświetla spód
  pióropusza na pomarańczowo (na renderach jest takie światło).
- PointLight #FFB35C Range 16 przy latarniach schodów i platformy (9 latarni, pozycje = środki części `Wulkan_Latarnie`).
- vfx-artysta: ParticleEmitter popiołu/iskier nad kraterem i lekki ruch pióropusza są poza tym modelem.

## Notatki
- Motywy wymyślone: „żarowy pierścień” w posadzce kuźni i romb z czterech guzów nad paleniskiem; bez prawdziwych
  symboli religijnych, bez krwi.
- Zakola schodów i platforma kuźni są na zboczu SW (ok. -140°), schody od wysokości ~200 do ~352.

---

# swiat.wulkan v02a (wariant A „Żywy wulkan”) – wpisy do plików wspólnych

Para A/B po ocenie v1 = 34. To jest wariant A; wariant B (zrujnowana twierdza) robi inny agent. **GLB nie jest
w `do_wgrania`** – czeka na wybór właściciela.

## Import (operator-studio / dyrektor-tech)
- Plik `art/zespol/swiat/wulkan/v02a.glb`, Y w górę, 1 jednostka = 1 stud, 8 siatek = 8 MeshPartów, wspólny początek
  (0,0,0) = poziom równiny. Współrzędne Blendera (x, y, z) → Roblox (x, z, −y). Strona z lawą (zawalony bok kaldery,
  4 wodospady) patrzy na −Y Blendera = +Z w Roblox → ustawić tą stroną do miasta.
- Wymiary: masyw ok. 1140 × 1050 studów u podnóża (z fartuchem popiołu), właściwe zbocza ~900 × 800, szczyt krawędzi
  kaldery 466, jezioro lawy 364; pióropusz do ok. 900 nad równiną, zwiewany na wschód. Podstawę zakopać ok. 4 studia.
- Trójkąty (zmierzone po ponownym imporcie GLB): Skala 2750, Popiol 2893, Kolumny 3314, Sciezka 3086,
  Pioropusz_Dol 2240, Pioropusz_Gora 1760, Lawa 3278, Latarnie 396 = **19 717** (limit 20 000).
- **Uwaga Roblox:** kolory są w kolorach wierzchołków (COLOR_0). Import MeshPart ich nie pokazuje – dlatego masyw jest
  rozcięty na Skala (strome ściany) i Popiol (półki, łagodne zbocza), żeby sam kolor części dał dwa tony. Jeśli
  vertex colours nie przejdą, ustawić Color/Material jak w tabeli (albo wypiec kolory do tekstury 1024 – osobne zadanie).

| MeshPart | Material Roblox | Color (fallback) | Uwagi / kolizja |
|---|---|---|---|
| Wulkan_Skala | Basalt | #34343A | PreciseConvexDecomposition tylko dla dolnych zboczy; reszta CanCollide=false + teren Roblox pod spodem |
| Wulkan_Popiol | Slate | #8E867B | jak wyżej |
| Wulkan_Kolumny | Basalt | #2E2D33 | kolumny bazaltowe, iglice na krawędzi kaldery, głazy, płyty skorupy; Hull |
| Wulkan_Sciezka | Glass albo Basalt, Reflectance 0.15 | #221E2A | obsydianowa ścieżka + schody + taras widokowy; kolizja: niewidzialne rampy (Part) wzdłuż ścieżki, bo schody mają 1.6 studa wysokości |
| Wulkan_Pioropusz_Dol | SmoothPlastic, CastShadow=false | #8E847D | CanCollide/CanQuery=false |
| Wulkan_Pioropusz_Gora | SmoothPlastic, Transparency 0.3, CastShadow=false | #B3ABA3 | CanCollide/CanQuery=false (górne, rzadsze kłęby) |
| Wulkan_Lawa | Neon (materiał emisyjny 1) | #FF7A1E | CanCollide=false; obrażenia od lawy osobną strefą, nie w modelu |
| Wulkan_Latarnie | Neon (materiał emisyjny 2) | #FFB35C | CanCollide=false |

## Światło (MapLooks / vfx-artysta) – współrzędne Blendera
- Jezioro w kalderze: PointLight #FF7A30, Range 60, Brightness 4 w (30, 70, 376) – podświetla spód pióropusza.
- Wodospady lawy, PointLight #FF8A3A, Range 30, Brightness 2: (46, −55, 324), (55, −159, 218), (95, −253, 130),
  (111, −334, 48). Jezioro lawy u podnóża: (126, −441, 20), Range 45.
- 32 latarnie wzdłuż ścieżki i na tarasie: PointLight #FFB35C Range 16 w środkach szkiełek części `Wulkan_Latarnie`
  (`LANTERNS` w `build.py`).
- vfx-artysta (poza modelem): iskry/popiół nad jeziorem, lekki ruch kłębów, żar nad wodospadami.

## Rozgrywka (projektant-świata / programista)
- Ścieżka z obsydianu startuje na równinie w (−69, −607, 0), wchodzi na tarasy delty lawy (z 40 → 125 → 210) dwoma
  biegami schodów wykutych w bazaltowych progach i kończy się tarasem widokowym w (7, −171, 224) – parapet nad kanałem
  lawy, tuż pod głównym wodospadem (80 st. spadku); na tarasie złamany obsydianowy obelisk ze świecącą szczeliną
  (miejsce na znajdźkę / punkt podróży).
- Spadki: pochylnie ≤ 0.3, schody do ~35° (stopień 1.6). Mniejsze „do odkrycia”: świecący krater stożka W
  (−330, 30), mały pasożytniczy stożek z lawą SE (215, −235), boczne ramię lawy na wschód od delty.
