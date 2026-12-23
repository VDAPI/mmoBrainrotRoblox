# miasto.mur-oporowy v1 i v2: wpisy

`python3 build.py` (12 GLB, `budzet_v*.txt`), `python3 verify.py` (trójkąty, pudła, końce, dziury),
`python3 scene.py v1 1,2,3 28` i `python3 karta.py`. Kamień i `kit.py` z `../mur` (v2, ocena 100).

- **v1 „ciosy”**: warstwy jak w murze miejskim, wypukłe i obtłuczone bloki, ciemny cokół; przypory (średni 22, oba
  wysokie), gzyms pośredni na wysokim, ślepa arkada w `wysoki_22`, otwory odwadniające z zaciekiem, mech, bluszcz.
- **v2 „łatany”**: łamany kamień między pasami ciosów, łaty z cegły, drewniana belka z głowami ściągów, odsadzka na
  średnim i wysokim, u dołu wysokiego arkada z ceglanych łuków (2 w `_22`, 1 w `_9`).

| Model | v1 tris | v2 tris | Limit | Siatki v1 / v2 | Przód (Blender y) v1 / v2 |
|---|---|---|---|---|---|
| niski_22 (22 x 8) | 435 | 447 | 450 | 8 / 8 | −2,008 / −1,986 |
| niski_9 (9 x 8) | 224 | 224 | 225 | 8 / 7 | −1,989 / −1,877 |
| sredni_22 (22 x 12) | 648 | 611 | 650 | 8 / 8 | −2,370 / −2,213 |
| sredni_9 (9 x 12) | 278 | 316 | 325 | 8 / 7 | −2,008 / −2,176 |
| wysoki_22 (22 x 18) | 864 | 898 | 900 | 8 / 8 | −2,370 / −2,265 |
| wysoki_9 (9 x 18) | 389 | 437 | 450 | 8 / 7 | −2,370 / −2,258 |

Pudło: x dokładnie ±11 / ±4,5, tył y +1,55 (gzyms; korpus do +1,25, bez ściany z tyłu), z −1,5 .. 8 / 12 / 18. Pivot:
środek długości, oś muru, dolna krawędź odcinka.
Końce: `verify.py` strzela 4400 promieni w ostatnie 1,1 studa każdego końca; lewy i prawy koniec modeli 22 i 9 tej samej
wysokości mają tę samą siatkę na tej samej głębokości (0 różnic). Końce są zamknięte ciosami, więc naroże wygląda jak kamień.

## `Structures.retaining`: wybór slotu
`kind == "cliff"` (10 odcinków) zostaje skałą. Dla reszty (132): `h = top - bottom`, `L = len + 1.2`:
```lua
local size, H = "low", 8
if h > 14 then size, H = "high", 18 elseif h > 9 then size, H = "mid", 12 end
local long = L * H / h >= 14 -- length in model studs; 14 = the geometric middle of 9 and 22
bp:beginKit(`retain:{size}{if long then "Long" else "Short"}`, 0, w.bottom, 0, h, "shell", L)
-- today's boxes of the piece
bp:endKit()
```
Kolizja: dzisiejsze pudła odcinka. `s = h` daje górę gzymsu na `top` (jak w briefie); dziś gzyms generatora kończy się na
`top + 0.5`, więc jeśli trawa tarasu ma nie przykrywać gzymsu, daj `s = h + 0.5`.

Na danych `Data/Town/city` (niski 22: 60, niski 9: 13, średni 22: 17, średni 9: 9, wysoki 22: 30, wysoki 9: 3) 121 z 132
odcinków mieści się w rozciąganiu 0,6–1,6. Poza nim:
- za długie na swoją wysokość 4,8: rw081 (×1,79), rw082 (×1,63), rw095 (×1,91): model byłby krótszy od odcinka o 0,4–4 study.
  Podziel taki odcinek na dwa sloty (`L * H / h > 35`: dwie połówki, każda +0,6 zakładki);
- za krótkie (2,1–4 study): rw017, rw026, rw067, rw069, rw073, rw105, rw131, rw136 (×0,39–0,55): model wystaje o 0,3–1,3
  studa z każdej strony. Zostaw im pudła generatora albo sprawdź, czy koniec chowa się w sąsiedzie.

## `Data/Kit.luau` (liczby dla v1; w nawiasie `anchor` dla v2)
`size` = całe pudło / wysokość odcinka, `sink` = 1,5 pod z 0, `span` 1 (pudło = korpus), `turn` 180 (lico Blender −Y na −Z
slotu), `anchor` = oś muru względem środka pudła.
```lua
-- miasto R18 (art/zespol/miasto/mur-oporowy): a terrace's retaining wall, stretched to its length
local function retain(model: string, height: number, anchor: number): Entry
	return {
		fit = "height",
		size = (height + 1.5) / height,
		city = { { model = model, weight = 1, scale = { 1, 1 }, yaw = false, turn = 180, sink = 1.5 / (height + 1.5),
			span = 1, anchor = { 0, anchor } } },
	}
end
["retain:lowLong"] = retain("city_retain_low_01", 8, -0.229),      -- v2: -0.218
["retain:lowShort"] = retain("city_retain_low_02", 8, -0.220),     -- v2: -0.164
["retain:midLong"] = retain("city_retain_mid_01", 12, -0.410),     -- v2: -0.332
["retain:midShort"] = retain("city_retain_mid_02", 12, -0.229),    -- v2: -0.313
["retain:highLong"] = retain("city_retain_high_01", 18, -0.410),   -- v2: -0.358
["retain:highShort"] = retain("city_retain_high_02", 18, -0.410),  -- v2: -0.354
```
Bez zaimportowanego modelu zostają pudła generatora (nie trzeba `fallback`). `tools/kit/town_models.py`: `_01` = `<v>_<…>_22.glb`,
`_02` = `<v>_<…>_9.glb`. Nie mieszać v1 z v2 w jednym ciągu (inne końce).

## `Data/KitColors.luau` (siatki `opo_<materiał>__<Roblox>`)
- v1: opo_fuga #3F3D3A, opo_k_dark #5E5C59, opo_k_mid #817E79, opo_k_light #8E8B85, opo_zacieki #6C6964, opo_otwor #0B0B0B
  (Slate), opo_mech #3F6136, opo_mech2 #466238 (Grass).
- v2: opo_fuga #3F3D3A, opo_k_dark #5E5C59, opo_k_mid #817E79, opo_k_lata #6F665A, opo_otwor #0B0B0B (Slate; brak w
  sredni_9 i wysoki_9), opo_cegla #62443A (Brick; brak w niski_9), opo_drewno #3B2A1F (Wood), opo_mech #3F6136 (Grass).
0 PointLight, 0 Neon.

## Uwagi
- Przy skali 1,125 (średni na 13,5) przypora v1 wystaje 1,26 przed lico, nie 1,2.
- W wypukłym narożu 90 st. dwa odcinki zostawiają wcięcie ok. 0,8 studa (przedłużenie 0,6 < pół grubości 1,25); tak samo
  jest dziś z pudłami. Pełny narożnik da przedłużenie końca o 1,25 zamiast 0,6 przy narożach w `Structures.retaining`.
- Rendery mają drobne ziarno na kamieniu, cegle i drewnie: zastępstwo materiałów Roblox. GLB ma płaskie kolory.
