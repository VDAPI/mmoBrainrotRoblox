# Questy w otwartym świecie (R01, `questy.otwarty-swiat`)

Autor: dyrektor-swiat + dyrektor-tech. Podstawa: `docs/zespol/swiat/PLAN.md` (§2, §4, §5, §10). Makieta: `img/otwarty-swiat.png`.

## Jak jest teraz

- **Liczba questów:** 70 fabularnych (`Data/Quests/Main.luau`), 109 pobocznych w 34 łukach (`Side.luau`), 99 kontraktów
  (`Contracts.luau`, `map` + `area`), dzienne/tygodniowe po numerze regionu (`Daily.luau:16`, `Weekly.luau:49`).
- **Cele związane z miejscem** (zliczone grepem):
  - `reach` z x/z: 13 (Main 7, Side 6). Do tego `reach` samej mapy: 21, czyli 4 wejścia do krain (`Main.luau:175, 418, 726, 1008`) i 17 jaskiń.
  - `escort` z punktami `via`: 11 (Main 6, Side 5), np. `Main.luau:254`, `Side.luau:1212`.
  - towarzysze `Talk.follow/lead`: 18, a każdy chodzi tylko po **jednej mapie** (`Logic/Companion.luau:184`).
  - podpowiedzi `Talk.hint(map,x,z)`: 25. Pola `where`: 30, prawie wszystkie z `area`.
- **Kotwice `use`:** 121 na 4 mapach (`Data/Areas/*`, `QUEST_ANCHORS`). Tylko 31 jest liczonych względem miejsca
  (`atSite`/`anchor(SITES…)`, `duskwood.luau:54`), a **90 stoi na sztywnych x/z** (`meadows.luau:66-85`, `frostpeak.luau:139-154`).
- **Liczenie celu:** `QuestLogic.luau:102-111` porównuje `data.map` z `objective.map` i odległość we współrzędnych mapy.
  Wejście do krainy liczy `ZoneChanged` (`QuestService.luau:931`). Pozycję sprawdza co chwilę `SideQuestService.luau:555-590`.
- **Prowadzenie:** `Logic/MapRoute.luau:1-5,39` szuka drogi BFS po grafie portali (`Data/Portals`). Z niego korzystają
  `StoryGuide` („through portals”, `StoryGuide.luau:6,121`), `GuidePointerController`, `NavController`, minimapa,
  `QuestTracker` i `WorldMap/CardKit`.
- **Audyt lądu:** `tools/diag/audit_first_hour.luau:3-15` sprawdza tylko Łąki do poziomu 20 (`MeadowsTerrain.rim`).

## Problemy

1. **[duży] Współrzędne przepisywane ręcznie z `SITES`.** `reach("duskwood", -130, -436…)` z komentarzem „SITES.manor”
   (`Main.luau:513`, podobnie `:583, :671, :1024, :1263, :1353`). Po przebudowie krainy (PLAN §2: Łąki ok. 4×) te liczby
   zostaną w starym miejscu, a gracz dostanie cel w skale albo poza lądem.
2. **[duży] 90 kotwic na sztywnych x/z.** Stosy drewna, latarnie, wnyki i drogowskazy stoją „przy drodze”, ale tylko
   według liczb (`duskwood.luau:109-111` dw_lantern). Kiedy zmieni się droga, kotwica wyląduje w lesie albo w grupie potworów.
3. **[duży] Prowadzenie zna tylko portale.** `MapRoute` nie zna przełęczy, więc po S2 (portale krain znikają) złota
   strzałka i „Idź do” nie znajdą drogi do innej krainy. To uderza w pierwszą godzinę gry (`StoryGuide`).
4. **[średni] Towarzysz trzyma się jednej mapy.** Eskorta przez przełęcz zgubi NPC na granicy: dziś zmiana mapy go
   odsyła (`companion.spec.luau:246`, `Companion.luau:184`).
5. **[średni] Teksty mówią o portalach.** `quest.portal.*` („Przejdź przez portal…”, `pl.luau:2181, 5692`),
   `toDuskwood.bark` (`:5843`), `ashen.bark` (`:6144`), `side_ash_*` (`:7432, 7450, 7455`). Sam quest nazywa się `portal`
   (`Main.luau:170`).
6. **[średni] Wejście do krainy to pusty krok.** 4 cele „wejdź na mapę” zaliczają się w chwili teleportu. W ciągłym
   świecie przejście przez przełęcz powinno być nagrodą, a zostanie niewidoczną linią.
7. **[mały] Audyt lądu obejmuje tylko Łąki**, a punkty `via` i `hint` w pozostałych krainach nikt nie sprawdza.

## Propozycja

1. **Rejestr miejsc `Data/World/Places`.** Każde miejsce ma id `kraina.miejsce`: SITES, npcSpots, jaskinie, posterunki,
   przełęcze, odcinki dróg. Cel pisze `at = "bor.dwor"` (z opcjonalnym przesunięciem), a mapę i x/z wylicza walidator.
   Zmieniamy 13 `reach`, 11 `escort`, 25 `hint` i `from` towarzyszy.
2. **Kotwice zawsze od czegoś.** Albo `atSite(miejsce, lx, lz)`, albo nowe `onRoad(droga, t, bok)`, czyli ułamek długości
   drogi. Kotwica wtedy przesuwa się razem z drogą lub budynkiem. Cel: 0 kotwic na gołych x/z.
3. **Graf miejsc zamiast grafu portali.** `MapRoute` dostaje krawędzie-przełęcze (z poziomem z PLAN §2) i drogi. Strzałka
   prowadzi „do Wilczego Wąwozu”, a nie „do portalu”. Portale jaskiń zostają jako krawędzie.
4. **Eskorta po drogach.** `escortTo(miejsce)` bierze trasę z grafu dróg (`NavPath`), a nie z ręcznej listy `via`.
   Towarzysz może przejść granicę (`map` = lista krain albo `"world"`).
5. **Przełęcz to scena.** Wejście do krainy zastępuje cel `reach at="przelecz.wilczyWawoz"`: wieża, ognisko, krótka
   kwestia NPC, karta krainy na ekranie, odblokowanie wozu.
6. **Questy odkrywania (`discover`).** Wejście w promień nazwanego miejsca daje wpis w atlasie krainy i drobną nagrodę.
   Łuk „Kartograf” w każdej krainie prowadzi przez 6–8 punktów orientacyjnych (wiatrak, krąg kamieni, Serce Puszczy).
7. **Posterunek jako węzeł questów.** Na każdym posterunku stoją: tablica kontraktów (dziś zwiadowca przy portalu),
   dowódca z łukiem przełęczy i woźnica. Kontrakty dalej idą po `area`, więc się nie psują.
8. **Wydarzenia na drodze.** Typ `event` już istnieje (`Types.luau`, S98/S101). Dodajemy wydarzenia drogowe: zasadzka
   bandytów na wóz, wataha na trakcie, goblin z workiem złota uciekający ścieżką. Kilka takich pod rząd odblokowuje
   herszta lub przewodnika stada (PLAN §10).
9. **Frakcje potworów jako łuki.** Bandyci (wóz, jeniec, herszt), wilki (wataha, legowisko, wycie wieczorem), gobliny
   (kradzione błyskotki, alarm zwiadowcy). Każda frakcja to łuk 3–4 questów przywiązany do swojej sceny z §10.
10. **Przykładowy łańcuch „Wilczy Wąwóz” (18–21, makieta):** kapitan → wataha na trakcie → zrabowany wóz i jeniec w obozie
    → eskorta wozu z zasadzką → sygnał na wieży (odkrycie + wóz) → zejście do Boru, start rozdziału II.

## Szybkie wygrane vs Duże zmiany

**Do 1 h każda:**
- pole `site` w `reach` rozwiązywane przez `Areas.byMap[m].sites` i zamiana 7 przepisanych celów,
- test: „żaden nowy cel/kotwica bez `site`/`atSite`” (lista dzisiejszych wyjątków zamrożona),
- `audit_first_hour` na wszystkie 4 krainy (rim każdej),
- lista kluczy tekstów z „portal” do przepisania w S2.

**Duże:** rejestr miejsc i migracja 90 kotwic, `MapRoute` po przełęczach, eskorta po drogach i towarzysz między
krainami, typ `discover` i atlas, wydarzenia drogowe, łuki frakcji.

## Otwarty świat

- **Zablokować przed S1:** nowe questy z gołym x/z (test z listą wyjątków). `RegionWatcher` (PLAN §4) musi dawać
  `location.map` **i x/z lokalne dla krainy**. Wtedy `QuestLogic` się nie zmienia.
- **Przełęcz na granicy:** cel w przełęczy przyjmuje obie krainy albo id miejsca, bo histereza `RegionWatcher`
  inaczej da „nie zaliczono”.
- **S2:** `MapRoute` + przepisanie tekstów o portalach w tym samym kroku co usunięcie portali krain.
- **S4 każdej krainy:** najpierw rejestr miejsc i drogi, potem kotwice. Kontrakty przeliczyć `tools/contracts_gen.luau`.
- **Zapis:** postęp celu jest po indeksie, więc zostaje. Trwająca eskorta wraca do startu (jak dziś po śmierci).

## Ryzyka i testy

- Testy dotknięte zmianą:
  - `sidequests.spec` (`:135` kotwice istnieją, `:1271` kotwice na Szczytach, `:537` reach z miejscem),
  - `story.spec` (`:437`, `:650`, `:795`, `:1278`), `companion.spec` (`:246`, `:276`),
  - `storyguide.spec`, `maproute.spec`, `guidepointer.spec`, `questpath.spec`, `regionrim.spec`,
  - `meadows`/`duskwood`/`ashen`/`frostpeak.spec`, `contracts.spec`, `questbudget.spec`, `wikidump.spec`,
  - `tools/diag/audit_first_hour.luau`.
- **Ryzyko:** cicha zmiana pozycji kotwic przy migracji. Test porównuje stare i nowe x/z każdej kotwicy przed przebudową
  krainy (tolerancja 1 stud), a dopiero potem pozwala przebudować krainę.
- **Ryzyko:** pusta droga. Łańcuchy przełęczy i wydarzenia drogowe mają realizować zasadę „co 45–60 s coś” (PLAN §3).

## Pytania do właściciela

1. Czy wejście na przełęcz ma być małą sceną (wieża, kwestia NPC, karta krainy)? *Rekomendacja: tak, jedna na przełęcz.*
2. Czy questy odkrywania mają dawać nagrodę, czy tylko wpis w atlasie? *Rekomendacja: drobne złoto + wpis, a za całą krainę kosmetyk.*
