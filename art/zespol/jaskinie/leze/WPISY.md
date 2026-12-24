# jaskinie.leze v2: wpisy do integracji

## Pliki
- `build.py <view.json>` (bpy) → 34 GLB `cave_lair_*` (nowy: `slag`); `place.py <view.json>` → `place.json`; `light.json`; `montage.py`.
- `sky_nest / roosts / sands / larder` (niebo, ściana szybu i wieniec wiszących kolumn na krawędzi) są zrobione pod konkretną dziurę w stropie (`rot` 0, y = 0). **Po każdej zmianie terenu tej mapy**:
  eksport (`caveview.luau`) → `build.py` → `place.py`. Reszta modeli jest zwykła (początek = podłoga; `hang` = strop).
- `dragon_body`, `dragon_head`, `dragon_wing_01/02`, `slag` i `queennest` mają wspólny początek: środek pierścienia lawy (272,7, −218,7);
  ogon, stopy, prawe skrzydło i `slag` czytają podłogę i brzeg lawy z eksportu (też: po zmianie terenu zbudować na nowo).
- `"lod": "fine"`: `hang`, `causeway`, `litter`, `scales` i trzy niskie dysze w pustej połowie Kominów. Skał z `skaly/` ta jaskinia nie używa (własne kolumny bazaltu).

## Teren: `CaveShapes.byMap.ashen_lair` (zmienione w tej gałęzi)
- ściany bez pasów łupka; Piaskowe Gniazda całe w piasku, 4 wydmy przy ścianach; piasek pod dziurą Grzęd i wokół pierścienia lawy.
- wyższe: nisza lawy w Kominach, sala i nisza Gniazda; nowa nisza Spiżarni z małą dziurą; ścięty róg, który zasłaniał gniazdo z progu.
- **poprawiony błąd**: półka Grzęd (+8 st.) przecinała przejście Kominy → Grzędy (uskok w środku drogi). Dodana przerwa 170–208 st.
- ostatnia cecha: nisza (217, −145) na szyję szkieletu między barkami a czaszką.
- Lawa, sale i rdzenie bez zmian. Nowe cechy dopisane na końcu listy.
- **Odświeżyć `tests/fixtures/caveShapes.luau`**: `lune run tools/maps/fixture_caveshapes.luau`; do tego czasu pada jeden test („matches the frozen shapes”).

## Inne pliki do poprawy przy wstawianiu
- `Data/Maps`: światło i kolory terenu mapy z `light.json`.
- `Data/Ambience`: można dodać wiatr w nowej dziurze Spiżarni (−96, −206 w układzie `CaveShapes`); istniejące punkty zostają.
- `tests/PerfBudgets` `ashen_lair.lowParts` 170: bez `fine` jest 330 siatek, trzeba podnieść jak przy innych jaskiniach.

## Co zastępuje które buildy (`CaveDress/Lair`)
| Nowe | Zamiast |
|---|---|
| dragon_*, queennest, shaft, stash (sala 6) | QueenNest, QueenTreasure |
| sentinel, roost, fallen | WyvernNests, ClawPillar_1–3, RoomTorch_4 |
| ribs, sandnest, sandfall | WyvernSkeleton, ScorpionBurrows, SandFall |
| harness | CultHarnesses |
| wagon, carcass, stash (sala 5) | Larder_1–4 |
| chimney_01/02 | ImpNest_0–4, SootPrints |
| ballista, scales, litter | ScorchedMaw, CrackedEgg, BlownSand |
| gate | WyvernRibs (rama wyjścia: ta sama oś, `Kit.atPortal`, wolne 24 × 20) |
| organ_01–04, arch, hang, causeway | nowe (gołe ściany, przejścia, strop, bruk z kolumn) |

Zostają: LavaPool, Vent, Crack, LavaMoat (ze światłami), OreVeins, życie (`Kit.life`). **Dwa ślady fabularne W23 są w nowych
modelach**: skrzynia Brokka z wytłoczonym znakiem klanu, górą na okrągłej płytce (`wagon`, część `brass`, u stóp kolumn) i uprzęże kultu z szarym płatkiem oraz skrzynia broni
(`harness`: jedna leży płasko na skrzyni, druga na płycie skalnej; u stóp piasku, na lewo od wielkiej dziury Grzęd).

## Kolizje
- `roost`: Box tylko długich kolumn przy ścianie; `fallen`: Box stosu kolumn; `brood`: Box kopca; `chimney_02`: Box stożków i Box szczeliny.
- Pełne (Hull / Box na model): `organ_01–04`, `wagon` (kolumny do 11 st.), `chimney_*`, `stash`, `ballista`, `carcass` (Box do 6 st.).
- `arch`: dwa Boxy po bokach (model: |x| 12–22, y ±5, z do 20); środek wolny: ok. 21 × 17 st. przed skalą, ucięte kolumny wiszą wyżej. **Nie Hull całości.**
- `gate`: bez kolizji (żebra przy |x| 12,6–16, głazy i kikuty kolumn przy |x| 12,5–20, do 4 st.; środek wolny 24 st.).
- `causeway`: bez kolizji (głowice do 0,45 st. nad ziemią).
- `sentinel`: Box samej wieży (promień 7,6, wys. 20); wywerna, skrzydła i ogon bez kolizji (ogon od 8 st. nad ziemią).
- `dragon_head`: Box kolumn pod czaszką (środek modelu (28, −5), 15 × 14 × 10) i Box czaszki (środek (19, −15, 15), ok. 9 × 22 × 9, obrót −52°).
- `dragon_body`: Box miednicy po lewej (x −33…−20, y 4…20, wys. 14); ogon leży na piasku wokół lawy od lewej do przodu (do 2–4 st. wys., bez kolizji); żebra i skrzydła bez kolizji.
- `queennest`: Hull niskiego wału (wys. 5); jaj nie da się dosięgnąć, wyspa stoi w lawie.
- `harness`: Box skrzyni (5 × 3,5 × 2,6).
- Bez kolizji: `slag`, `hang`, `sky_*` (wieniec wisi ponad 25 st. nad ziemią), `shaft`, `sandfall` (sam strumień; stożek leży na wydmie), `sandnest`, `ribs`, `harness`, `litter`, `scales`.

## Znaczniki
- `beam`, `sky`, `egg`, `egg_m` (żar w pęknięciach jaj i lawa w szczelinie): Neon; `egg` i `egg_m` mogą dostać tag `glow` (powolne tętno).
- **Para** (osie modelu Blendera): `LIFE` w `tools/kit/cave_models.py`; `chimney_02` to teraz wielki komin (wylot 42 st.).
- `fall` można zastąpić emiterem piasku (`sandfall` z `Kit.life` już tam jest).

## Ryzyka
- W grze przez dziury widać prawdziwe niebo: jeśli `sky_*` będzie się gryzło z nocą, wyłączyć je, światła i `shaft` zostawić.
- `shaft` to 3 przezroczyste promienie w jednej siatce (Neon, krycie 0,006 na ścianę, w Studio Transparency ok. 0,98); jasną plamę robi światło nad gniazdem: przy słabym sprzęcie można go ukryć.
- Fragment ogona i `slag` leżą na poziomie piasku z eksportu; po innym wygładzeniu terenu w grze mogą się zagłębić o ok. 0,5 st.

## Poprawka po zrzutach z gry (R05, sale 2, 4, 6)
- **Grzędy**: `perch` + `roostnest` → jeden `roost`: występ z uciętych kolumn wyrastający ze ściany, gniazda 27–31 st. (były 17–21, każde ok. 1,5 raza większe), wysokości 16, 18, 21, 22 i 29 st.
  Nowy `fallen`: szkielet wywerny zwisający z kolumn (lewa strona). Kamienna wywerna ciemna (Slate), o 10–18 % większa, światła stoją za nią; brunatny „zaciek” był
  błoną jej skrzydeł, teraz kolor sadzy. Zdjęte: kiść `hang` i dwa `organ_01`.
- **Gniazdo Królowej**: jaja z ciemnych płyt skalnych z żarem w szczelinach (`egg()`), zwęglone pnie, słabsze lampy (kości się przepalały).
  Nowy `brood` ×3 wzdłuż lewej ściany: kopiec bazaltu, trzy jaja, stare żebra.
- **Kominy**: `chimney_02` to nowy wielki komin (44 st., było ok. 34) ze szczeliną lawy 14 × 15 st. spływającą do sadzawki; kominy z warstw o nierównych wargach, z ciemnymi pęknięciami.
  `CaveShapes`: nisza lawy większa i wyższa (x −49, z −87, r 21, h 43); fixture odświeżony.
- We wszystkich salach jaskini: głowice kolumn (`dust`) ciemniejsze, bo na zrzutach wyglądały jak jasne naklejone paski.
- Liczby: 412 siatek, bez `fine` 329, 59 929 unikalnych trójkątów, światła ≤ 40. **Paczkę `cave_pack_lair_01.glb` trzeba zaimportować od nowa.**
- Rendery `vgra_2/4/6.jpg` mają przyciemnione otoczenie, żeby były bliżej gry; to nadal Blender, nie zrzut.
