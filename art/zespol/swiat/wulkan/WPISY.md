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

# swiat.wulkan v02b („Kuźnia w wulkanie”, wariant B pary A/B) – wpisy do plików wspólnych

Nie edytowałem plików wspólnych. GLB jeszcze NIE w `do_wgrania` (czeka na wybór A/B).

## Import (operator-studio / dyrektor-tech)
- Plik: `art/zespol/swiat/wulkan/v02b.glb`, źródło `build_b.py` (+ `post_b.py` do renderów). 8 siatek = 8 MeshPartów,
  wspólny początek (0,0,0) = środek podstawy masywu, 1 jednostka = 1 stud, Y w górę. Twarz-brama, fosa i spływy lawy
  patrzą na +Z w Roblox (−Y w Blenderze) – ta strona ma stać w stronę miasta.
- Wymiary: masyw ok. 900 × 800 (z kanałami lawy i początkiem drogi 960 × 985), krawędź krateru z murami na 300,
  baszty do 380, kominy kuźni do 450 (korona), kłęby dymu do ok. 730. Twarz: 184 szer., od fosy (63.5) do grzebienia
  hełmu (ok. 285). Podstawę zakopać ok. 5 studów w terenie Pustkowi.
- Trójkąty: Masyw 6624, Skaly 2439, Mury 5288, Oblicze 510, Zelazo 1490, Dym 1260, Lawa 480, Ogien 488 = **18 579**
  (limit 20k).
- **Kolory:** w kolorach wierzchołków (COLOR_0). Import Roblox potrafi je pominąć (wtedy MeshPart jest szary); dlatego
  model jest podzielony na części po materiale i każdej wystarczy jeden kolor z tabeli – wygląd zostaje czytelny także
  bez kolorów wierzchołków.

| MeshPart | Material Roblox | Color | Kolizja |
|---|---|---|---|
| Wulkan_Masyw | Basalt | #363A44 | PreciseConvexDecomposition albo teren Roblox pod spodem; chodzi się po rampie drogi i placu |
| Wulkan_Skaly | Basalt | #363A44 | Hull |
| Wulkan_Mury | Slate | #5A5A62 | Precise (droga, plac, most są do chodzenia) |
| Wulkan_Oblicze | Slate | #77716B | Box/Hull; wnętrze ust (brama) bez przejścia – drzwi zamknięte |
| Wulkan_Zelazo | Metal | #26282B (brąz #8A6838) | CanCollide=false poza zwodzonym mostem |
| Wulkan_Dym | SmoothPlastic, CastShadow=false | #B8B6C0 | CanCollide=false, CanQuery=false |
| Wulkan_Lawa | Neon | #FF6A12 | CanCollide=false; obrażenia od lawy osobną strefą |
| Wulkan_Ogien | Neon | #FFB35C | CanCollide=false |

## Światło (vfx-artysta / MapLooks), pozycje w Roblox (x, y, z) = Blender (x, z, −y)
- Krater: PointLight #FF7A30, Range 60, Brightness 4 w (10, 291, −52) – świeci spód dymu i wnętrze korony.
- Fosa: 4 × PointLight #FF7A30, Range 30, Brightness 2 w (±30 / ±70, 73.5, 204.5).
- Usta-brama: PointLight #FF8A40, Range 24 w (0, 98, 198).
- Kominy: PointLight #FF8A40, Range 20 nad każdym wylotem: (−38, 426, −56), (32, 444, −20), (48, 404, −98).
- Latarnie (drogi, mostu): PointLight #FFB35C Range 14 w środkach szklanych kostek `Wulkan_Ogien` przy słupkach
  (lista `LIGHTS` w `build_b.py`).
- Opcjonalnie (vfx): ParticleEmitter dymu nad kominami i iskier w ustach; model jest dobry bez nich.

## Notatki
- Twarz jest wymyślona (olbrzym-kowal w hełmie z wąsem i warkoczami brody), motyw na hełmie: brązowy romb z żarem –
  bez symboli religijnych, bez krwi.
- Droga: zakosy od równiny (−Y, z = 0) do placu na 70, 15 studów szerokości, latarnie co ok. 60 studów.
