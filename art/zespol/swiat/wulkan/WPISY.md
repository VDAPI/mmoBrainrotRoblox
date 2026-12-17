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
