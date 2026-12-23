# miasto.mosty-zwodzone (R21): wpisy dla integracji

Jedno źródło: `build.py --version 1|2|3 [--kind brama|furtka]`; sceny `render.py --version … --shots 1,2,3 --gate east|north|west|south|southeast`
na prawdziwym terenie gry (`teren.json`: wysokości i materiały z `Logic/TownTerrain` + `KitSeat.drawn` w układzie mostu), montaż `karta.py`.

## Co jest dziś w grze (`TownGen/Outside.luau` drawbridge, `city.outside.roads[].bridge`)
Wszystkie 5 mostów ma tę samą długość 22 i stoi 13 od osi muru, zgodnie obrócone z bramą. Różnią się tylko szerokością i wysokością:

| brama | szer. | wierzch desek (y) | podłoga bramy pod wierzchem | wierzch nad wodą (woda y = 0) | dziś próg od drogi / w bramie | model |
|---|---|---|---|---|---|---|
| wschodnia (Kupiecka) | 14 | 4,59 | 1,39 | 4,6 | ok. 0,8 / 1,39 | `vN.glb` |
| zachodnia | 14 | 5,80 | 0,60 | 5,8 | 0,8 / 0,6 | `vN.glb` |
| południowa | 14 | 5,80 | 0,60 | 5,8 | 0,8 / 0,6 | `vN.glb` |
| północna | 14 | 14,80 | 0,60 | 14,8 (wąwóz) | 0,8 / 0,6 | `vN.glb` |
| płd.-wsch. (Furtka) | 8 | 5,50 | 2,30 | 5,5 | ok. 0,8 / 2,30 | `vN_furtka.glb` |

- **Pod każdym mostem jest woda** (fosa: środek 13 od muru, dno −4,5, lustro 0), pas 6–10 studów. Pod mostem północnym to wąski
  ciek (ok. 2–4 studia) na dnie wąwozu głębokiego na 14, miejscami z samą trawą.
- **Bramy z R12/R13 wiszą nad skarpą fosy**: ich GLB kończą się na z 0, a teren pod licem opada (na północy o ok. 8 studów).
  Przyczółek miejski modelu ma dlatego fundament pod wieżą i basztami (x do ±19,7, furtka ±15,7), który tę lukę zakrywa.

## Osie i wstawienie
- Blender (x, y, z) → GLB (x, z, −y). Droga (na zewnątrz) = Blender −Y = GLB +Z, miasto = +Y. 1 jednostka = 1 stud.
- **Pivot: środek dzisiejszego mostu, z 0 = wierzch desek.** Stoi w `at` mostu (x, z, rot bez zmian), stopa slotu = `y0 + 0.4`
  (`y0` z drawbridge). Obrót o 180° jak przy bramie (`turn = 180`). Bez skalowania: 1:1 dla każdej bramy.
- Dół modelu −18,5 (brama) i −9,8 (furtka): wspólny dla wszystkich, nadmiar ginie w ziemi.

## Wersje
| plik | trójkąty (limit 1800) | siatki (limit 10) | wymiary x × y × z |
|---|---|---|---|
| `v1.glb` | 1724 | 10 | 39,4 × 27,3 × 31,2 (x ±19,7; y −15,7…11,6; z −18,5…12,7) |
| `v1_furtka.glb` | 1642 | 10 | 31,4 × 29,5 × 19,3 (x ±15,7; y −15,7…13,8; z −9,8…9,5) |
| `v2.glb` | 1796 | 10 | jak v1 |
| `v2_furtka.glb` | 1592 | 10 | jak v1_furtka |

| **`v3.glb`** | 1739 | 10 | jak v1 |
| **`v3_furtka.glb`** | 1643 | 10 | jak v1_furtka |

- **v3 = v1 po krytyku (do gry idzie ta)**: koleiny zamienione na 3 płaskie plamy błota na najeździe (y −14,8…−12); kamienie przy
  latarniach w `kamien_cokol`, wierzch −0,02 → −0,22; dwie deski inne (cała ciemna i krótsza; `belki`, krótsza z drugiej strony);
  połowa płyt od drogi w `kamien_cokol`, ćwierć w `kamien_ciemny`; dół trzonów latarni (1 stud) w `kamien_cokol`. Wymiary,
  pivot, kolizje i Kit bez zmian względem v1.
- **v1 „Opuszczony pomost”**: drewniana klapa 14 × 9,4 (furtka 8 × 12,1) z nierównych desek z wytartym środkiem, okute pasy, krawężniki,
  belki pod spodem, łańcuchy od jej końca do lica bramy; od drogi kamienny przyczółek z murkami i dwiema latarniami, ślady kół w błocie.
- **v2 „Kamienny most z klapą”**: stały most z płyt, jeden łuk, filar z ostrym łamaczem wody i dwoma słupami pod kamiennymi
  czapami; zwodzone tylko ostatnie przęsło 14 × 4,9 (furtka 8 × 6,6). Łuk wchodzi w skarpę, więc z boku widać głównie jego połowę od fosy.
- Wspólne: dwa filary pod słupami latarni bramy (dziś wiszą nad fosą), drewniana rampa w przejeździe, spadek od strony drogi: znikają
  oba dzisiejsze progi. Krawężnik 0,6 i łańcuchy leżą poza osią |x| ≥ 6,4 (furtka 3,4); w świetle przejazdu nic nie wisi.

## Siatki `zwo_<materiał>__<Roblox>` i KitColors
kamien Slate #837B6E, kamien_ciemny Slate #6F6D69, kamien_cokol Slate #575148, deski WoodPlanks #46352A, deski_wytarte WoodPlanks
#675342, belki Wood #3B2A1F, zelazo Metal #3A3B40, latarnia Neon #FFB35C, mech Grass #3F5B33, v1: bloto Ground #51463A,
v2: bruk Cobblestone #6A655C.
**v3: deski_wytarte #574638, bloto #5A4D3E** (reszta bez zmian). 0 PointLight, bez tekstur. Światła gry (LightBudget): latarnie (±(hw + 0,78); −13,15; 5,0).

## Kolizje (generator zostaje kolizją, nowy prefiks `outside:` w `Kit.KEEP_PIECES`)
hw = 7 (furtka 4). Współrzędne modelu (x, y wzdłuż mostu, z od wierzchu desek):
- pomost: pudło |x| ≤ hw, y −11…3,85 (furtka −11…8,5), wierzch z 0, grubość 0,8. Dzisiejsze pudło sięga y 11 i trzeba je skrócić.
- rampa w bramie: klin |x| ≤ 6,15 (furtka 4), y 3,85…11,6, spadek 0 → −1,6 (furtka y 8,5…13,8, 0 → −2,5).
- najazd od drogi: klin |x| ≤ hw, y −11…−15,2, spadek 0 → −1,15.
- murki: x hw…hw + 1,55, od y −14 do −5,6 (v2: do −1,1; furtka v2: −0,1), wierzch 1,3; słupy latarni 1,9 × 1,9 do z 4,3.
- krawężniki klapy 0,6 × 0,7, łańcuchy: bez kolizji. v2: słupy filara 2 × 2 na x ±(hw + 0,95), y −2,1 (furtka −1,1) do z 6.
- Pomost musi kolidować także przy furtce, gdy jej droga zostanie otwarta (`gateOpen`), jak dziś.

## Kit (propozycja)
`["outside:drawbridge"]` i `["outside:drawbridgeSmall"]`: `fit = "height"`, `size` = wysokość modelu 31,2 / 19,3 (slot wysokości 1, skala 1:1),
`model = "city_drawbridge_01"` / `"city_drawbridge_02"`, `yaw = false`, `turn = 180`, `sink` = 18,5 / 31,2 i 9,8 / 19,3,
`anchor` = środek pudła względem pivotu po y: −2,05 i −0,95 (znak jak w `wall:gatetower`).
Dzisiejsze deski, belki i „łańcuchy” generatora zostają jako zastępstwo do importu.

## Droga na oś mostu (v3, `city.outside.roads[].pts`)
Malowana droga schodzi dziś w bok od osi mostu zaraz za bramą. Wstaw nowy punkt między pierwszym a drugim: na osi, 20 studów od środka
mostu (model y −20), czyli 5 za stopą najazdu; przy 16 (stopa najazdu) skręt zaczynałby się już na płytach. Reszta punktów bez zmian
(`WorldWays` łączy się dalej z ostatnimi). Wartość dla 16 podana, gdyby trzeba było skrócić.

| brama | nowy punkt (x, z), 20 od środka | przy 16 | `pts` po zmianie |
|---|---|---|---|
| east | 499,9; 57,3 | 495,9; 57,6 | `{ { 473, 60 }, { 499.9, 57.3 }, { 524, 41 }, { 577, 51 } }` |
| north | −437,3; −301,0 | −433,6; −299,5 | `{ { -413, -290 }, { -437.3, -301 }, { -466, -298 }, { -508, -332 } }` |
| west | −490,8; 48,0 | −486,8; 47,5 | `{ { -464, 45 }, { -490.8, 48 }, { -514, 65 }, { -567, 57 } }` |
| south | −71,0; 489,7 | −69,9; 485,9 | `{ { -64, 464 }, { -71, 489.7 }, { -64, 518 }, { -91, 564 } }` |
| southeast | 379,8; 358,9 | 376,9; 356,1 | `{ { 360, 340 }, { 379.8, 358.9 }, { 408, 366 }, { 436, 412 } }` |

Rendery v3 pokazują drogę z tym punktem (render.py maluje ją w układzie mostu, siatka 2 studów).

## Latarnie bramy 1 stud na zewnątrz (v3)
Należą do GLB bram, nie mostu. Mieszczą się na filarach mostu: brama ±8,6 → ±9,6 (czapa do 10,55, płyta filara do 10,7), furtka ±8 → ±9
(czapa do 9,6, płyta do 9,7). `brama_latarnie.py` przesuwa tylko je w przyjętych GLB (trójkąty i reszta bez zmian):
`brama-kupiecka_latarnie.glb`, `furtka_latarnie.glb`. **Wymaga ponownego importu obu bram**; bez niego most działa tak samo, tylko łańcuch
zachodzi na latarnię w widoku od drogi. Punkty świateł tych latarni przesunąć o 1 razem z modelem.
