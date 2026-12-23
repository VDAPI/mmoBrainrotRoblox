# miasto.brama-wodna v1, v2, v3: wpisy

`python3 build.py` (GLB, `budzet.txt`: trójkąty, pudła, porównanie końców z `../mur/v2_a.glb`), `python3 scene.py v1 1,2,3 24`,
`python3 karta.py v1`. Kamień, daszek ganku, blanki i belki z `../mur` (v2), bez kopii: `build.py` ładuje `../mur/build.py`.

| Plik | Co to | Trójkąty (limit 5000) | Siatki (limit 16) | Pudło Blender X / Y / Z |
|---|---|---|---|---|
| `v1.glb` | trzy łuki na dwóch filarach z ostrogami, nad środkowym wykusz-strażnica z kołowrotem, czerwona dachówka | 4174 | 16 | ±16 / −6,270..7,750 / −8..29,220 |
| `v2.glb` | jeden szeroki łuk między dwiema niskimi okrągłymi basztkami (łupek), kołowrót na chodniku, szczyt nad nim | 4522 | 15 | ±16 / −5,650..9,750 / −8..29,500 |
| `v3.glb` | v1 z poprawkami krytyka (niżej); bryła, osie, kolizje i końce x ±16 jak w v1 | 4351 | 16 | jak v1 |

v3 względem v1: bez mchu na ścianie od miasta; 12 węższych, postrzępionych zacieków różnej długości, każdy od stopy wspornika,
zastrzału albo gzymsu; 7 krokwi pod daszkiem chodnika (od wierzchu belki do blanek, boku i nadproża strażnicy, żadna nie nad słupem);
dachówka ciemniejsza w dwóch odcieniach, 7 rzędów; szyby #FFB35C także na renderze. Cokół ma teraz siatkę i kolor `wod_fuga`
(#3F3D3A zamiast #403E3B), dzięki czemu drugi odcień dachówki mieści się w 16 siatkach.

0 PointLight, światło tylko Neon (`wod_ogien`).

## Osie i wysokości
- X wzdłuż muru, zewnątrz = Blender +Y (= −Z w grze), oś muru y 0, pivot (0, 0, 0).
- **z 0 = wysokość 0 mapy = lustro wody.** W danych `terrain.river`: `water` 0, `bed` −6; generator liczy tu wierzch muru od 0
  (`top = max(hi, 0) + 16`), a grunt za brzegiem ma 1,6–5 (od północnego zachodu taras 14). Stopy modelu schodzą do −8.
- Chodnik z 16, przedpiersie 17,7, blanki 20,1 (daszki 20,85), wolne przejście obok kołowrotu: v1 4,2, v2 4,1.
- v1: łuki 6,8 / 7,8 / 6,8 szer., osie x −9,7 / 0 / 9,7, klucz (od spodu) z 8,5; filary x ±3,9..6,3. v2: łuk 14,6 szer., klucz
  z 8,37; basztki x ±10,85, y 5,05, promień 3,3, stożek do 29,5.
- Kraty w y 1,7: same pionowe pręty do z −4,6, groty do −5,7 (dno −6), jedna belka pod kluczem.
- Końce: ostatnie 1,75 studa każdego końca ma warstwy, odcienie i głębokości muru `v2_a` (`budzet.txt`: różnią się tylko
  kamienie fundamentu pod wodą i pojedynczy mech / zaciek na x ±14,5).

## `Data/Kit.luau`: nowy slot `wall:watergate`
```lua
["wall:watergate"] = {
	fit = "height",
	size = 1,
	city = { -- v1 i v3 (albo v2: sink = 8 / 37.5, anchor = { 0, 2.05 })
		{ model = "city_watergate_01", weight = 1, scale = { 1, 1 }, yaw = false, sink = 8 / 37.22, anchor = { 0, 0.74 }, span = 1 },
	},
},
```
Bez obrotu (Blender +Y = −Z slotu, jak odcinek muru). W `Structures.walls` jeden kawałek 32 zamiast dwóch po 16 (dziś odcinek
dzieli `PIECE` 24), `beginKit("wall:watergate", 0, 0, 0, 37.22, "shell", 33.2)` (v2: 37.5), stopa = wysokość 0 mapy, `kitLen` = 32 + 2 x
`OVERLAP`. Dopóki modelu nie ma, zostają dzisiejsze pudełka. `tools/kit/town_models.py`: `'city_watergate_01': 'brama-wodna v1.glb'` (albo `v3.glb`).

## `Data/KitColors.luau`
wod_dach #343B47, wod_dachowka #6E392B (tylko v1), wod_drewno #3B2A1F, wod_drewno2 #4D3A2B, wod_fuga #3F3D3A, wod_glon #2C3A22,
wod_k_cokol #403E3B, wod_k_dark #5E5C59, wod_k_light #8E8B85, wod_k_mid #817E79, wod_krata #211F1E, wod_mech #3F6136,
wod_mokry #2B2D29, wod_ogien #FFB35C (Neon), wod_tynk #A69E8C, wod_zacieki #686560.
v3: wod_dachowka #5A2F23, nowy wod_dachowka2 #47302A, bez wod_k_cokol; reszta jak wyżej.

## Kolizje (generator, pudła; x / y Blendera / z)
1. Mur nad łukiem: ±16 / −3..3 / 8,5..16 (dziś zaczyna się na 6,5).
2. Krata: jedna niewidzialna płyta ±16 / 1,4..2,0 / −6..8,5 zamiast dzisiejszych prętów. Nikt nie przechodzi.
3. v1: filary x ±3,8..6,4 / −6..6 / −6..4,5; przyczółki x ±13,1..16 / −3,6..3,9 / −6..8,5. v2: przyczółki x ±7,2..16 /
   −3,6..3,9 / −6..8,5; stopy latarń x ±8,65..12,15 / −5,5..−3 / −6..3; basztki: walce r 3,6 / z −6..21.
4. Chodnik: przedpiersie jak na odcinku muru (x ±16 / 3,05..4,25 / 16..17,7). v1: strażnica x ±5,3 / 1,75..6,5: ściana y 6,3..6,5 i
   boki do z 23, kołowrót x −3,7..3,2 / 3,9..5,5 / 16..18,6. v2: kołowrót x −3,5..2,9 / 1,6..3,05 / 16..18,6.
Reszta (dachy, latarnie, wsporniki) bez kolizji.

## Uwagi
- W grze sąsiednie odcinki są skalowane w górę i stoją niżej (teren pod wodą): ich chodnik wypada na wysokości mapy 15,2 (południe, oba
  boki), 17,5 (północ, wschód) i 27–30 (północ, zachód, taras 14), a grubość ok. 1,31 raza większa. Uskok 0,8–1,5 na styku i cofnięte o ok. 1
  lico jest w danych już dziś; żeby zeszło się tak jak na renderach, sąsiedzi bramy muszą stać w skali 1 od wysokości 0.
- Rzeka jest szersza (40 i 50) niż model, więc sąsiednie odcinki też stoją w wodzie (na renderach brzeg jest przy x ±20).
- `v*_3.png`: pod daszkiem chodnika dodane słabe światła zastępujące ambient Robloxa (tylko render).
