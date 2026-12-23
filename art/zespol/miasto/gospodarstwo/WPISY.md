# miasto.gospodarstwo (R22): stodoła, koło Kuźni, kocioł alchemików

Jedno źródło: `python3 build.py v1|v2|v3` (GLB + liczby), `python3 build.py v1|v2|v3 render 1|2|3` (scena z `scena.py`).
Osobne GLB do importu: `v1_stodola`, `v2_stodola`, `kolo` (v1 i v2), `v1_kociol`, `v2_kociol`, **do gry: `v3_stodola`, `v3_kolo`, `v3_kociol`**; `v1.glb` / `v2.glb` / `v3.glb`
to zestaw obok siebie (tylko podgląd). Siatki `gos_<rzecz>_<część>__<Materiał>`, kolor w materiale, bez tekstur i świateł.

Osie: front = Blender −Y = lokalne −Z generatora, Blender +X = lokalne −X generatora (obrót 180° jak w reszcie Kit, `turn = 180`),
1 jednostka = 1 stud. Wymiary niżej w układzie Blendera (x, y, z), pivot = (0, 0, 0).

| Rzecz | Trójkąty / limit | Siatki / limit | Pudło min .. max |
|---|---|---|---|
| v1 stodoła | 1408 / 1500 | 9 / 9 | (−10.15, −8.5, −3) .. (12.44, 7.6, 17.15) |
| v2 stodoła | 1475 / 1500 | 9 / 9 | (−10.63, −9.23, −3) .. (10.63, 7.6, 17.2) |
| koło + podpora | 1268 / 1400 (koło 864, podpora 404) | 8 / 8 (3 + 5) | (−2.9, −6.85, −4.1) .. (4.42, 6.5, 13.9) |
| v1 kocioł | 1180 / 1200 | 8 / 8 | (−4.49, −4.51, −0.42) .. (7.31, 4.12, 8.39) |
| v2 kocioł | 1193 / 1200 | 8 / 8 | (−5.3, −5.3, −0.64) .. (5.9, 5.3, 8.61) |
| **v3 stodoła** | 1434 / 1500 | 9 / 9 | (−10.15, −8.5, −3) .. (13.0, 7.6, 17.15) |
| **v3 koło + podpora** | 1277 / 1400 (koło 864, podpora 413) | 8 / 8 (3 + 5) | (−2.9, −6.92, −4.1) .. (4.42, 6.5, 13.9) |
| **v3 kocioł** | 1191 / 1200 | 8 / 8 | (−5.37, −5.4, −0.6) .. (6.42, 5.25, 7.21) |

## Wersje
- **v3 (wybrana)** = stodoła v1 + kocioł v2 + koło, po uwagach krytyka. Niżej obowiązują zapisy o stodole v1, kotle v2 i kole, poza tym:
  - Stodoła: 3 smużki siana dokładnie w szparach desek i jedno siano na progu drzwiczek; kupa r 2.28, wys. 1.72 (do x 13.0), źdźbła na obrysie,
    #857040; listwy zawiasów obu skrzydeł kończą się 0.6 od środka (przerwa 1.2) i leżą na różnej wysokości (0.18).
  - Kocioł: ciemny trzonek chochli leży na krawędzi (z 6.63 przy r 2.5, kierunek −48°, koniec r 4.3, z 7.06). Podest z 6 płyt w 2 odcieniach, sadza
    pod żarem. Stopnie szer. 3.1 i 2.95, kąt −22°: dolny r 4.95 .. 6.3 do z 1.0, górny r 4.22 .. 5.3 do z 1.8, stykają się (zastępuje wysokości z v2).
    Kamień w dwóch siatkach (`_kamien`, `_kamien_ciemny`); żeby zostać przy 8 siatkach, zioła są suszone (siatka `_drewno`).
  - Koło: tafla zwęża się z 2.4 do 1.7 i kończy 3 jęzorami na 191°, 199° i 209° (z ok. 2.1); żelazo #1E1E22, pasy 0.45.
    Woda jest w `gos_podpora_*` i stoi; na kole nie ma żadnej mokrej strefy, drewno jest jednakowe dookoła, bo koło się kręci.
  - **Siatka cieczy `gos_kociol_ciecz__Neon` ma się w grze nazywać `Liquid`** (nazwa części po imporcie): szuka jej `Cauldron.prepare`, a klient ją barwi.
- **v1**: stara stodoła z nierównych desek, głęboka strzecha uniesiona nad wrotami jak brew, drzwiczki na siano w prawym szczycie z drabiną;
  kocioł w kręgu polnych kamieni, obok regalik z fiolkami, moździerzem i ziołami.
- **v2**: stodoła dziesięcinna: ściany z kamienia do 4.4, wyżej mur pruski, dach naczółkowy, wysoki ganek nad wrotami ze świecącym okienkiem;
  kocioł na kamiennym podeście, szyjka z mosiężną obręczą i żarzącymi się nacięciami, za nim półkolisty murek z fiolkami, dwa stopnie do mieszania.

## Stodoła (`TownGen/Outside.luau` `barn`)
- Obrys 18 × 12, ściany 8, dach 50°, okap 1.6: jak dziś. z = 0 na progu (`y0` generatora), podmurówka do −3.
- Poza obrysem: v1 drabina do x 12.4 i kupa siana (10.5, 3.4) przy prawym szczycie, rampa do y −8.5; v2 ganek do y −7.35 (okap −8.2,
  próg −8.85), drabina do y −9.2, siano (−6.9, −7.5). Przy `farm()` sprawdzić, czy prawy szczyt (lokalne −X) nie wchodzi w płot.
- Kolizja: ściany jak w generatorze (pudło 18 × 8 × 12 + podmurówka 18.5 × 12.5) i klin / 2 pochyłe płyty dachu; v2 dodatkowo ganek 8.6 × 1.35 × 8.6.
  Drabina, siano i deski bez kolizji. Wrota zamknięte, nie ma wnętrza.
- Slot np. `outside:barn`, `scale` 1:1 (`fit` na sztywno, bo pudło obejmuje drabinę). Ta sama funkcja rysuje stodołę na Łąkach (`Outside.barn`, `MeadowsGen`).
- Neon: latarnia przy wrotach (v2 też okienko ganku), siatka `gos_stodola_okna__Neon`.

## Koło przy Kuźni (`TownGen/Props.luau` `waterWheel`, `city.forgeWheel` y 5.5, r 6.5)
- **Kręci się tylko `gos_kolo_*` (3 siatki). Środek obrotu (0, 0, 5.5), oś = Blender X = lokalne X.** Origin tych 3 siatek w GLB leży na osi.
  Uwaga: środek pudła MeshPart nie leży na osi (wał wystaje w stronę muru: x −2.2 .. 3.85), obracać wokół osi, nie wokół środka części.
- Kierunek: góra koła idzie ku frontowi (Blender −Y = lokalne −Z), tam spada woda; łopatki są ustawione pod ten kierunek.
  **`TownFxController` kręci dziś odwrotnie** (`CFrame.Angles(+kąt, 0, 0)`: góra idzie ku +Z): to koło potrzebuje ujemnej prędkości (−20 st./s).
- `gos_podpora_*` (5 siatek) stoi: filar z łożyskiem przy murze (lico muru x = +4.4, czyli lokalne −X 4.4), kozioł w wodzie
  (x −2.9 .. −2.0), koryto nad kołem (dno z 12.55, y −0.5 .. 5.2) i woda (`gos_podpora_woda__Glass`, przezroczystość ok. 0.35).
- Lustro wody z = 0, koło sięga −1, filar i kozioł −4.
- Koryto z Kuźni (`city.forgeRace`) kończy się dziś na środku koła. Żeby lało do skrzyni koryta, koniec b przesunąć na lokalne
  (−1.2, +2.4): `b = { -146.1, -436.0, 13.8 }`, `w` 2.6 → 2.3 (mieści się między słupkami koryta).
- Tagi: `gos_kolo_*` = `wheel`; niewidoczny walec osi generatora zostaje jako `wheelAxle` (jego środek jest przesunięty o 2 w X, ale leży na osi). Kolizja:
  brak na kole, filar pudło 2.1 × 3.2 × 8.4.

## Kocioł (`src/server/World/Cauldron.luau` `build`, miejsce `Experiments.CAULDRON`)
- Poziom cieczy z = 6.25, promień 2.45, środek (0, 0): te same liczby co dziś. Siatka `gos_kociol_ciecz__Neon` jest płaska, origin w (0, 0, 6.25).
  `Cauldron.prepare` szuka części o nazwie `Liquid`: przy wstawianiu nazwać tak tę siatkę (inaczej kotwica trafi pod górę pudła, czyli przy
  końcu chochli) i zostawić ją przyklejoną pod tym kątem, żeby klient mógł ją barwić.
- Atrybut `FireDrop`: v1 5.7 (bez zmian), v2 5.2 (żar na podeście o wysokości 0.5).
- Kolizja: walec garnka r 2.9, z 1.5 .. 6.5; v1 krąg kamieni jako walec r 4.3, wys. 0.8 i regał 2.6 × 1 × 4.1 w (5.9, 0.9), obrót −18°;
  v2 podest walec r 5.2, wys. 0.5, murek (3 pudła na łuku 28..152°, r 4.45, do z 3.35), stopnie na kącie −22° (wys. 0.95 i 1.75).
- Neon: żar (`_zar`) i ciecz. Światło ognia robi już klient.

## Kolory
kamień #827C72, kamień ciemny #59544D, deski #71604C / #4D3E30, belki #33261C, strzecha #8A7350, kalenica #574A37, siano #A48C52, tynk #CDBF9F,
okna #FFB35C, drewno mokre #5A4838, żelazo #3E3B3B, woda #4E9096, żeliwo #2B2A2E, mosiądz #8E6B38, żar #FF7A2E, ciecz #2E6046,
szkło #5F8F9A, zioła #5E7448, drewno #4B382A. (v2 stodoła: ciemne deski = belki; koło i kocioł: jeden kamień.)
v3: siano #857040, żelazo koła #1E1E22, kamień ciemny #4F4A45, drewno kotła #3A2A1F.

## Sprawdzone
Wrota: zastrzały w jodełkę (bez X i krzyża), nic nie wisi na ramieniu, ogień z 3 / 5 polan (4 układały się w krzyż), kozioł koła jako „A”.
