# jaskinie.krypta v2 (duskwood_cave): wpisy do integracji

## Pliki
- `build.py` (bpy) → 33 GLB `cave_crypt_<co>_01.glb` (i `knight_02`, `mourner_02`, `floorstrip_02`); `place.py <view.json>` → `place.json` (159 ustawień);
  `light.json`; `montage.py`; `widok.py <view.json>` (tylko podgląd: dolna połowa ścian dostaje materiał ściany, tak jak liczy go silnik).
- Nowe w v2: `arcade` (łuki między filarami), `bay` (wysoka nisza z posągiem króla), `weepers` (płaczące twarze, tylko Studnia Dusz), `floorstrip_02` (dwa odcinki w jednym).
  `bier` = trzy łoża, `skullwall` = dwie ściany w jednym modelu.
- Znak rodu (tarcze, groby, sztandary): korona o trzech zębach nad rombem. Skała z zestawu tylko jedna (`cave_rock_boulders_01`), przemalowana polem `paint`.
- `"lod": "fine"` (42 siatki: `floorstrip`, `floorstrip_02`, `roundel`, `banner`, `bier`): niska grafika ich nie stawia. Świece mają `lights`, więc zostają.

## Co zastępuje które buildy (`CaveDress/Crypt`): 2117 → 92 klocki + 465 siatek
| Nowe | Usunąć build (klocki) |
|---|---|
| mourner ×2, loculi, gateway (sala 1) | CryptMourners (14, z gniazdem Kit `landmark:mourner`) |
| column, arcade, bay, knight, gallery, rib, oculus, tomb, candles (2) | PillarTorch_* (12), AisleSarcophagus_1–4 (8) |
| canopy, loculi, bay, tomb (3) | FamilyNiches (621), RoyalSarcophagus_*, FamilyCandles (3) |
| nameless (3) | EmptyNiche (13); sekret W22: pusta nisza ze skutą nazwą, na wprost przejścia z Sali Kolumn |
| armory, bier, brazier, banner (4) | DeadBier_1–5 (42), GuardBanner (3), BarracksTorch (3) |
| soulwell, wellarch, weepers, mourner_02 (5) | SoulWell (26), WellChains (4), RoomTorch_5 (3) |
| spearhead (5) | grot z brązu z SoulWell (sekret W22), dno studni, [59; 0,3; −297] |
| skullwall, ossarch, chandelier (6) | OssuaryNiches (868), SkullPyramid_1–4 (220), BoneChandelier (61) |
| cortege, gallery, banner, tomb (7) | SpecterGallery (14), NobleStatue_* (8), RoomTorch_7 (3) |
| crownskull, library, mourner_02, knight (8) | GreenBasket_1–4 (8), NecroProp_1–3 (14), SummoningRunes (5) |
| knight ×2, column, gallery, roundel, candles (9) | SealKnights (22), CandlePath (48), MorvaneSeal (2) |

Zostają: OreVeins (50), CryptGate (21, rama wyjścia), SealLintel (21) i brama bossa bez zmian. Zachować „życie” (`mist`, `wisp`, `drips`).

## Teren: `CaveShapes.byMap.duskwood_cave` (zmienione w tej gałęzi)
- Usunięte 12 filarów z terenu Sali Kolumn i cechy `niches` (sale 3, 6): robią to modele. **Do czasu wstawienia modeli Sala Kolumn nie ma filarów**, więc
  scalać razem z modelami. Wyższe stropy sal 2–5, 7, 8. Nowe nisze (apsydy): grób założyciela, kondukt, czaszka; większa apsyda studni
  (sięga do sali, żeby łuk 31 st. nie wchodził w strop).
- v2: `materials.accent` = Slate (jeden kamień: znikają ciemne prostokąty i plamy z Basalt na ścianach i sklepieniu); dwa `chimney` nad strażnikami
  bramy (szyby świetlików: `oculus` stoi w nich, bez nich jego wnętrze zasłania strop).
- **Odświeżyć `tests/fixtures/caveShapes.luau`**: `lune run tools/maps/fixture_caveshapes.luau`. Bez tego pada 1 test („matches the frozen shapes”),
  zmienia się tylko `duskwood_cave`. Potwory, żyły i punkty zostają na miejscach (żyły ±2 st.).

## Światło
`light.json` → preset mapy (`ambient`, `outdoorAmbient`, mgła, atmosfera, `tint`) i kolory terenu Slate, Basalt, Pavement. 25 świateł, najwyżej 5 na salę.

## Kolizje
- Pełne (Hull/Box): cokoły i nogi `knight`, `column`, `tomb`, `canopy` (cokół i filary), `cortege` (cokół), `loculi`, `gallery`, `skullwall`, `armory`, `bay`, `weepers`,
  `crownskull`, `library`, cembrowina `soulwell`, piony `gateway`/`ossarch`/`wellarch` (łuk musi zostać przechodni: nie jeden Hull na całość).
- Bez kolizji: `rib`, `arcade`, `chandelier`, `banner`, `oculus`, `floorstrip`, `roundel` (≤ 0,5 st.), `candles`, `brazier`, `spearhead`, wszystko z Neonu.
- Przezroczystość do ustawienia ręcznie (importer jej nie bierze): `soulwell_veil` 0,8; `oculus_beam` 0,98, obie bez cienia. Tag `glow` dla `soul`, `ghost`,
  `veil`; tag `flag` dla `banner_cloth`. Wir (`soul`, `veil`, `ghost`) może się powoli obracać wokół osi studni.

## Ryzyka
- Szyby `chimney` mają promień 7,6 st. przy wokselu 4 st.: w grze brzeg może wyjść grubszy niż w podglądzie, wieniec `oculus` go zakrywa do 10 st.
- Podgląd nie rysuje bramy bossa: przedsionek obejrzeć razem z nią (rycerze stoją przy [378; ±30], brama wolna na ±14 st.).
- Żyła żelaza [−61; 11] stoi tuż przed filarem portalu do Ossuarium: widać ją, ale zasłania ornament.

## R05 (po zrzutach z gry): sale 3, 4, 8
- Sala 4: apsyda naprzeciw wejścia (`CaveShapes`: `niche` [-110; 211], strop sali 27 → 31), w niej zbrojownia: 58 × 30 st. (było 44 × 26), po bokach
  filary żeber i dwie chorągwie; dwa kosze z ogniem 9–10 st. od łóż; łoża wzdłuż ścian bocznych; nisze (`loculi`) w miejscu dawnej zbrojowni.
  Mały `pit` pod cokołem zbrojowni tylko po to, żeby losowana żyła nie stanęła w regale: żyła żelaza [-123; 282] → [-103; 280].
- Sala 8: `crownskull` od nowa (pole odległości → siatka): oczodoły w głąb, odprysk nad brwią, pęknięcia, trzy tony (`skullbone`, `underbone`, `pit`),
  bez turkusowych płomieni; obrót 30° do wejścia; światło 1,3 → 0,65. Lewy żałobnik zdjęty (zasłaniał czaszkę). `library`: 6 półek drobnych książek,
  czarne drewno, bez Neonu poza świecami; lampa z dala od ściany (2,2 → 1,1, zasięg 34 → 22).
- `gateway`: pierścień i słupek za licem kamieni (spoiny nie prześwitują), zwornik w kolorze łuku; też w `bay`, `canopy`, `armory`.
- `rib_02` (sale 3, 4): żebro 4 st. w stropie, na wsporniku i filarze przy ścianie (kolizja ręczna w `cave_models.py`). W sali 3 król w niszy przesunięty.
- Oszczędność siatek bez zmiany wyglądu: `aisle_01/02` (trzy filary, dwa łuki, dwaj rycerze, ściana galerii w jednym), `columns_01` (sala 9); znikają osobne
  `column`, `arcade`, `knight_02`. `rib` ma `fine`. Razem 398 siatek (było 465), bez `fine` 333 (było 423), unikalne trójkąty 53,2 tys. (było 38,4), 26 świateł.
- Do gry: ponowny import `cave_pack_crypt_01.glb` razem z kodem (nowe nazwy siatek).

## R05, poprawka sali 3 (po krytyku)
- `kingbay` (nowy, 2722 trójkąty, 5 siatek): wielka nisza pierwszego króla, 38 × 44 st. (było 18 × 31), figura 28 st. (było 15), podwójne kolumny, znicze;
  z progu rzecz główna. Zastępuje `bay` w sali 3 (`bay` zostaje w Sali Kolumn). Strop sali 28 → 38 w `CaveShapes` (w studach ok. 33 → 45).
- `canopy` 14 st. dalej od progu i obrócony 38° do wejścia: widać całego leżącego króla. Apsyda założyciela przesunięta razem z nim.
- `nameless` w tym samym miejscu; tabliczka ma jedną szeroką skuwkę zamiast kresek podobnych do pisma.
- Żyły rudy są losowane po kolei, więc zwolnienie miejsca pod królem (mały `pit` pod cokołem) przesunęło 8 z 10 żył w całej krypcie; mały `pillar` w filarze
  koszar odsuwa żyłę od filara. Kolizje `kingbay` i `canopy` ręcznie w `cave_models.py`; niski stopień z przodu bez kolizji.
- Razem 400 siatek, bez `fine` 335 (równo limit), 55,7 tys. unikalnych trójkątów, 27 świateł. Import `cave_pack_crypt_01.glb` razem z kodem.

## R06 (po drugich zrzutach z gry): sale 4, 5, 6, 8
- Sala 4: główne światło (ciepłe, 3,2) stoi przed wielką tarczą, światła koszy słabsze (2,2 → 1,4, zasięg 40 → 28) i przesunięte od gołej ściany ku tarczom.
  `pavement` (nowy, `fine`, bez kolizji): stare płyty 46 × 60 st., 0,3 st. nad podłogą, trzy tony, rzedną ku brzegom.
- Sala 5: `soulshrine` (nowy, 7 siatek) na osi zachodnich drzwi: trzy płaczące twarze w niszy, śpiący król na sarkofagu, dwoje żałobników krok bliżej; 1,5–1,7 raza
  większe niż dawne osobne rzeczy, dwa chłodne światła i jedno ciepłe. Zastępuje `weepers` (usunięty), `tomb` i cztery `mourner_02` w tej sali; po bokach `loculi`.
- Sala 6: `chandelier` od nowa: dół na 20 st. (było 14,7), średnica 22 (było ok. 32), kość w dwóch ciemniejszych tonach, woskowe świece; światło niżej i słabsze (2,2 → 1,5).
- Sala 8: `crownskull`: korona z grubą obręczą, wałkami, guzami i graniastymi zębami, stare złoto w dwóch tonach; czaszka 1,17 (było 1,08) w skalnym wykuciu z czarnym tłem;
  światło zamiast turkusu prawie białe, żeby złoto nie było oliwkowe.
- `CaveShapes`: dwie nisze za grupą w sali 5; nisza czaszki szersza, wyższa i sięga do sali (próg stropu ucinał koronę). Żyły rudy bez zmian (wszystkie 10).
  `tests/fixtures/caveShapes.luau` odświeżone. Kolizje `soulshrine` i `crownskull` ręcznie w `cave_models.py`.
- `TINT` w `build.py`: własne kolory części jednego modelu (kość, wosk, płomień) bez zmiany nazw siatek.
- Razem 395 siatek (było 400), bez `fine` 327 (było 335), 59,9 tys. unikalnych trójkątów (limit 60), 27 świateł. Import `cave_pack_crypt_01.glb` razem z kodem.
- Drobna poprawka sal 5 i 8: `helm`: światło wizjera leży w szczelinie i kończy się przed bokiem hełmu (także `aisle`, `armory`). Strażnik w sali 8 stał głową w stropie (wystawał sam wizjer):
  skala 0,92 → 0,8 i 2,5 st. bliżej sali, widać hełm z koroną. `mourner`: w kapturze pochylona kamienna twarz z nosem i brodą na ciemnym (nie czarnym) tle; także w `cortege` i `soulshrine`.
  391 siatek, bez `fine` 323, 59 867 unikalnych trójkątów.

## R09 (druga strona sal): sale 1, 5, 7, 8
- Sala 1: `CryptGate` (goła rama z belek i 6 czaszek 1 st. obok słupów, więc w powietrzu także w grze) dopisana do listy zastąpionych klocków. Za łukiem wyjścia (gra stawia go
  przy [-371; 0]) stoi `gateway` z `greatdoor` (nowy, 1 siatka: zamknięte kamienne skrzydła), po bokach dwaj `knight`. Głazy przy wyjściu zdjęte. Czarny kadr r1a: kamera podglądu
  stała we wnętrzu słupa dawnej ramy; bez ramy kadr jest dobry.
- Portale za głęboko w skale: przesunięte 2–2,5 st. ku sali: sala 8 [261,8] i [143,4], sala 5 [-7,6], sala 7 [-18].
- Sala 8: `archive` (nowy, 7 siatek), archiwum imion: dwa piętra, 42 × 25 st.: przegródki ze zwojami, galeria z księgami, drabina, pulpit z otwartą księgą rodu, świeczniki, dwa światła.
  Stoi na ścianie między zachodnim portalem a czaszką. Regał z urnami został w sali jeden (był trzy razy), na ścianie południowo-zachodniej jest `gallery`.
- Sala 9: siedem czaszek to `SealLintel`; w grze leżą na nadprożu bramy bossa (wierzch nadproża 17,65, spód czaszek 17,4). Podgląd nie rysuje bramy. Bez zmian.
- `build.py` `CULL`: w modelach przyściennych (`archive`, `library`, `loculi`, `gallery`, `kingbay`, `armory`) odpadają ściany niewidoczne z sali. Wygląd ten sam.
- Świece w sali 5 (dwie, bez światła) mają `fine`. Razem 404 siatki, bez `fine` 330, 59 673 unikalne trójkąty, 30 świateł. Import `cave_pack_crypt_01.glb` razem z kodem.
