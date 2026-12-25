# swiat.serce-puszczy v03 (2026-12-25): żywe serce lasu i siedziba leśnego ludu

## Co zmieniono i dlaczego (ocena krytyka 71: „od południa same gołe korzenie”)
- **Serce**: pień jest pusty w środku i przechodzi się przez niego. Pośrodku, nad sadzawką, wisi wielkie świecące serce z soku,
  trzymane przez korzenie; widać je z obu stron. Jego żyły idą po ścianach i po korze nad bramą.
- **Południe**: ścieżka z kamieni pod łukiem z dwóch splecionych drzewek, para jeleni z żywego drewna na głazach, szkółka
  sadzonek Drzewa, ule, brama w pniu spleciona z korzeni.
- **Każda strona**: okrągłe drzwi leśnego ludu (trzy przy ziemi, dwoje na galerii), osiem okien, sześć dziupli (pięć z zimnym światłem),
  huby, warstwy kory, mech, paprocie, muchomory, lampy z nasion i dzwonki pod łukami korzeni. Korzenie rozchodzą się na końcach.
- **Schody i galeria**: szerokie na 5,6, na zachodniej stronie; galeria biegnie teraz wokół pnia od drzwi północnych przez wschód do
  balkonu nad bramą serca.
- **Błąd z v02**: część ścian korzeni i pnia była odwrócona (Import 3D rysuje tylko jedną stronę, więc w grze były dziury).
  `settle()` w `build.py` obraca każdy arkusz ku graczowi i usuwa ściany, których nikt nie zobaczy.
- Kto tu mieszka: w danych gry to miejsce nie ma obozu, potworów, NPC ani zadania (nie leży w żadnym obszarze łowieckim).
  Mieszkańcy to leśny lud z v02. Zepsutym odpowiednikiem jest Prastare Drzewo w obszarze `duskwood_heart`.

## Druga runda po krytyku (ocena 84)
- **Jelenie**: nogi wchodzą w tułów szeroką łopatką i udem (`vine` z promieniem dla każdego punktu), klatka piersiowa pełna.
- **Znaki na kamieniach** (`SIGNS`): liść ze zwiniętą żyłką, pęd zwinięty nad nasionem, kropla soku. Same krzywe, każdy
  niesymetryczny; żadnych run. Kamień przy zachodnim korzeniu patrzy teraz na drogę. Okna mają dwie wygięte gałązki zamiast krzyżaka.
- **Łuk od południa**: 14 małych, nachodzących na siebie kęp z ostrymi listkami (`leafage`) zamiast czterech gładkich brył.
- **Mech** na korzeniach i u stóp pnia jest cięty w poprzek ścian krętą linią (`mossy`), poduszki mchu mają nierówny brzeg.
- **Żyły soku** (`build_veins`) rosną znad bramy, rozwidlają się i kończą w świecących dziuplach; leżą na korze.
- Kolizja (199 brył), światła, wolne miejsca i przejścia bez zmian. Oszczędności: spód i wierzch konarów w koronie, czubek korony.

## Pliki i miary
- `build.py --glb --out <ścieżka>/v03`, `montage.py v03 "31 921"`, `v03.glb`, `v03_1..4.png`, `v03_montaz.png`.
- 31 921 trójkątów, 71 siatek (największa 2 776), 158 × 178 st., wysokość 121. Początek, kierunek i wysokość podstawy bez zmian.
- Nazwy `<Grupa>_<Kolor>__<Materiał>`, grupy: Drzewo, Korzenie, Korona, Lud, Poszycie, Latarnie.
- Kolizja z listy `SOLIDS` w `build.py` (199 brył): ściana komory, korzenie z przejściami pod łukami, rampy schodów, galeria z poręczą.

## Zmiany w danych gry (commit „wiring”)
- `Data/WorldModels`: drugi `pads` pod południową ścieżką (−4, 46), rIn 46, rOut 74.
- `Data/WorldModels/Dressing`: cztery ozdoby `heart_tree` zdjęte (stały na nowej ścieżce i przed schodami).
- `tools/swiat/podglad_gracza.py`: widok od południa. `tests/worldmodels.spec`: przejście przez pień, pod korzeniami, schody i galeria.
- Ścieżka północna wchodzi na stok do drogi: wysokości stoku są w `NORTH` w `build.py`. Po zmianie terenu albo miejsca trzeba je
  odczytać na nowo.

---

# swiat.serce-puszczy v2 — wpisy do plików wspólnych (do przeniesienia przez Producenta)

## v02: co zmieniono i dlaczego (ocena v1 = 40/100, „fix hard”)
Wzór: oceny 100 z tej samej rundy (Wiatrak, Spalony Bród, Strażnicy Popielnych Schodów): czytelna bryła, ręczny
detal przy wejściu, ciepłe latarnie na chłodnym zmierzchu, materiały, które się czytają, mocne odniesienia skali.
- **Korona**: zamiast płaskich „talerzy-grzybów” 7 dużych mas liści (po jednej na każdym z 6 konarów + szczyt), każda
  z 5–6 nakładających się kęp; wcięcia między masami, rzadki spód, więc widać skręcone konary. Kępy płasko cieniowane:
  jasne wierzchy, ciemne spody, 3 odcienie zieleni (sylwetka szerokiego dębu).
- **Pień**: mocniejszy rozszerzony nasad (5 przypór), skręt ok. 80° na wysokości, 12 głębokich bruzd kory (jasne grzbiety,
  ciemne bruzdy), mech dużymi płatami po północnej, wilgotnej stronie.
- **Wejście**: wysoki ostrołuk 14 × 25 w drewnianej rzeźbionej ramie, wnętrze świeci CIEPŁO (latarnia, ława); przed nim
  drewniany pomost-kapliczka (deski, poręcze z liną, 2 słupy z latarniami, kamienny stół z ogarkami).
- **Nowe**: drewniane schody wokół pnia na galerię nad drzwiami (z = 28), okrągłe świecące okna, latarnie — „ktoś tu
  mieszka”, skala od razu czytelna (postać 5 st. przy pomoście).
- **Zimne akcenty celowo, nie szum**: usunięte świecące strąki, kropki i świecący pas run na korzeniu; zostały 3 kępy
  hubek (stosy półek) i 3 kamienie runiczne (wymyślone znaki: „drzewko” z parami kresek, szewrony z falą, romb z belką —
  bez prawdziwych pism i symboli religijnych).
- **Korzenie**: 5 łuków (4 duże, prześwit 13.6–15.4; mały 10.2) + 8 małych; Korzeń-Brama nad traktem usunięty (z daleka
  czytał się jak tęczowy łuk); podejście od południa i schody wolne.
- **Render**: niebo z gradientem do brzoskwiniowego horyzontu, niskie ciepłe słońce z SW + chłodne wypełnienie, AgX,
  bez mgły na drzewie (v1 był „mętny”). Montaż jak w ocenach 100: duży kadr 1280×720 + dwa 640×360.

## Pliki
- Źródło: `build.py` (`/tmp/bpyenv/bin/python build.py --glb [--samples 32] [--out v02]`), montaż `python3 montage.py v02`.
- `v02.glb` (NIE wgrany do `do_wgrania` — czeka na ocenę), rendery `v02_1..3.png`, `v02_montaz.png`
  → `/mnt/project-files/zespol/swiat/R04/serce-puszczy/serce-puszczy_v02_montaz.png`.

## Wymiary i budżet (zmierzone)
- 19 807 trójkątów (limit 20 000), 62 meshe, 22 materiały (płaskie kolory, bez tekstur).
- Wysokość 121 st. (korona ok. 80–121), zasięg ok. 158 × 149 st. (korzenie), pivot: środek pnia na gruncie, korzenie
  schodzą do −8.
- Drzwi od południa (−Z w Roblox): ostrołuk ok. 14 szer. × 25 wys.; pomost z = 1.3; galeria z ≈ 28.6.

## Do Roblox (dla `dyrektor-tech` / `teren-kompozytor`)
- Nazwy `<Część>_<Kolor>__<MaterialRoblox>`. `_K` = CanCollide true: Pien_K, Korzen_1..5_K (PreciseConvexDecomposition,
  łuki do przechodzenia), Konary_K, Konar_martwy_K, Pomost_K, Schody_K, Galeria_K, Rama_K, Kamienie_K, Wnetrze_K.
  Reszta CanCollide false: Korona_*, Pnacza, Grzyby, Kamienie_Runy, Latarnie, Okna, Korzenie_male, Wnetrze_*.
- Neon: Grzyb #7EF0DC, Runy #7CD6FF, Ogien (latarnie, okna, ogarki) #FFB35C.
- Światła do dodania w Studio: PointLight ciepły (#FFB35C, Range 16, Brightness 1.5) w każdej latarni (6) i oknach (3);
  1 mocny ciepły PointLight w dziupli (Range 30, Brightness 2) — wnętrze ma świecić z daleka; 3 chłodne PointLight
  (#73FFEB, Range 16) przy kępach hubek; po 1 słabym (#7CD6FF, Range 10) przy kamieniach run. Zero skryptów.
- Trakt podchodzi od południa między dwoma kamieniami run prosto na schodki pomostu.

## Proponowane wpisy
- `docs/zespol/swiat/R04/karty.json`: karta `swiat.serce-puszczy` v2, obraz `R04/serce-puszczy/serce-puszczy_v02_montaz.png`.
- `docs/zespol/GUST.md` (jeśli v2 przejdzie): „Wielkie drzewa = kilka dużych mas liści z wcięciami, widoczne konary;
  nie talerze. Zimne świecenie tylko jako 2–3 celowe akcenty, ciepłe światło mieszkańców na pierwszym planie”.

---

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
