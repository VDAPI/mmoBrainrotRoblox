# Questy w otwartym świecie: plan dla wątku świata (Q-otwarty-swiat, 2026-12-16)

Podstawa: audyt `otwarty-swiat.md`, plan `docs/zespol/swiat/PLAN.md` (§2 przejścia i posterunki, §5 co się psuje,
§10 sceny expowisk). Decyzje właściciela (przyjęte rekomendacje): **przełęcz = mała scena (jedna na przełęcz)**,
**odkrycie miejsca = drobne złoto + wpis w atlasie, za całą krainę kosmetyk**. Ten plik to plan, nie kod.

## 0. Co już jest (Q-otwarty-swiat)

- `Data/QuestPlaces`: 67 nazwanych miejsc questów (`<kraina>.<miejsce>`, trasy eskort `<kraina>.route.<nazwa>`),
  każde liczone od budynku (`site`), miejsca NPC (`spot`, `town`), kotwicy albo wylotu jaskini, z przesunięciem
  `dx`/`dz`, albo na gołych x/z, gdy nic nie stoi blisko (obozy zwiadowców, trakt, ruiny bez budynku).
- Fabuła i poboczne piszą `at = "<id>"` (`reachAt`, `Talk.hintAt`, `Talk.escortAt`, `Talk.joinAt`, spotkania
  `{ at = ... }`). Mapa i x/z liczą się przy wczytaniu, więc dziś gra wygląda tak samo; czytelnicy (`QuestText`,
  `Logic/Companion`, `Logic/QuestSpawns` → `QuestEncounterService`) czytają najpierw `at` przez `Logic/QuestPlace`.
- `lune run tools/quest_places.luau`: 0 punktów questów na gołych x/z; lista 88 ze 122 kotwic `use` z `Data/Areas` na
  gołych x/z (do przeniesienia przy przebudowie krain, pkt 1). `... list`: wszystkie miejsca z wyliczonymi x/z.
- `tests/questplace.spec`: każde miejsce stoi tam, gdzie quest miał je przed zmianą (tabela `BEFORE`); przebudowa
  krainy, która przesuwa miejsce celowo, poprawia jego linię w tym samym commicie.
- Teksty z portalami i kierunkami: `OTWARTY-SWIAT-TEKSTY.md` (133, przepisać w S2/S4, nie teraz).

## 1. Przebudowa krainy (S4) krok po kroku

1. Najpierw `sites` i `npcSpots` krainy w `Data/Areas/<kraina>` na nowych miejscach: miejsca z `site`/`spot` jadą same.
2. `lune run tools/quest_places.luau list`: przejrzeć miejsca na gołych x/z tej krainy (obóz zwiadowcy =
   `scoutPost`, trasy `route.*`) i ustawić je od nowych budynków albo posterunku.
3. Kotwice `use` z listy narzędzia (`free(...)`, `{ id = ..., x = ... }`) przepisać na `anchor(site, ...)` albo
   przyszłe `onRoad(droga, t, bok)` (audyt, propozycja 2).
4. Trasy eskort `route.*`: przy drogach w świecie zastąpić je trasą z grafu dróg (`NavPath`); do tego czasu poprawić
   punkty, żeby szły drogą.
5. Poprawić tabelę `BEFORE` w `tests/questplace.spec` (tylko linie, które się celowo przesunęły) i teksty z
   `OTWARTY-SWIAT-TEKSTY.md` tej krainy.

## 2. Przełęcz jako scena (S5; jedna scena na przełęcz)

- Nowe miejsca `przelecz.<nazwa>` (np. `przelecz.wilczyWawoz`) w `Data/QuestPlaces` z promieniem strefy; cel `reach`
  z `at` zalicza się w strefie przejścia (obie krainy, bo histereza `RegionWatcher` może dać każdą z nich).
- Scena przy pierwszym wejściu (raz na postać): wieża / ognisko z PLAN §9, 1–2 kwestie NPC posterunku (Locale),
  karta krainy na ekranie (nazwa, poziomy), odblokowanie miejsca w atlasie. Bez filmiku i bez blokady ruchu.
- Fabuła: 4 cele „wejdź na mapę” (`Main`: `portal`, `toDuskwood`, `ashen`, `frostpeak`) zamienić na
  `reachAt("przelecz.<nazwa>")` razem z usunięciem portali (S2). Id questów zostają (zapis postaci).
- Przykład łańcucha „Wilczy Wąwóz” (18–21) z audytu: kapitan → wataha na trakcie → zrabowany wóz i jeniec → eskorta
  wozu z zasadzką → sygnał na wieży (scena przełęczy + wóz) → zejście do Boru.

## 3. Questy odkrywania (`discover`)

- Nowy typ celu `discover` (n = 1): wejście w promień nazwanego miejsca (`at`); liczy go ten sam serwis co `reach`.
- Nagroda za miejsce: **drobne złoto** (liczba w `Data/Config`, wpis w `tools/balance_reasons.luau`) i wpis w atlasie
  krainy. Za wszystkie miejsca krainy: **kosmetyk** (np. ramka mapy albo płaszcz kartografa krainy, `reward.cosmetic`).
- Łuk „Kartograf” w każdej krainie: 6–8 punktów orientacyjnych (wiatrak, krąg kamieni, Serce Puszczy, wulkan, Iglica),
  każdy jako miejsce `Data/QuestPlaces`; bez walki, ale prowadzi obok expowisk i przełęczy.
- Atlas: lista miejsc krainy z odkrytymi / nieodkrytymi (okno mapy robi wątek „mapa świata”; dane z rejestru).

## 4. Posterunek jako węzeł questów

Na każdym posterunku i wiosce z PLAN §2 (Posterunek Wąwozu, Wieś Młyńska, Przystań Rybaka, Osada Leśna, Oaza Karawan,
Obóz Traperów, Schronisko) stoją:

| Kto | Co daje | Skąd |
|---|---|---|
| tablica kontraktów | kontrakty łowieckie po `area` (bez zmian, `tools/contracts_gen.luau`) | dziś zwiadowca przy portalu |
| dowódca posterunku | łuk przełęczy (3–4 questy, kończy się sceną przełęczy z pkt 2) | nowy NPC |
| woźnica | „oczyść szlak wozu”: zabij 8–15 potworów na odcinku od poprzedniego posterunku → wóz (PLAN §2) | nowy NPC |
| 2–3 zleceniodawców | poboczne łuki tego miejsca: frakcja okolicy (bandyci / wilki / gobliny, PLAN §10), wydarzenia drogowe | dzisiejsi NPC łuków, przesunięci na posterunek, albo nowi |

- Miejsca NPC posterunku jako `spot` w `Data/Areas/<kraina>.npcSpots`, posterunek jako miejsce
  `<kraina>.posterunek<Nazwa>` w `Data/QuestPlaces` (dziś `scoutPost` każdej krainy to zalążek: tam dołącza Mira).
- Odrodzenie po śmierci w najbliższym posterunku (PLAN §5) = to samo miejsce z rejestru.

## 5. Wydarzenia drogowe i frakcje (po S4 danej krainy)

- Typ `event` już jest; wydarzenia drogowe (zasadzka na wóz, wataha na trakcie, goblin z workiem złota) stoją na
  odcinkach dróg (`onRoad`) przy trakcie, nie w expowiskach. Kilka pod rząd odblokowuje herszta / przewodnika stada.
- Łuki frakcji (3–4 questy) przywiązane do sceny expowiska z PLAN §10; questy „zabij X” zastępować spotkaniami
  (`packLeader`, `defend`, `track`) z `at`, zgodnie z audytem `zabij.md`.

## 6. Czego ten wątek nie ruszał

`MapRoute`, `TravelService`, portale, `Data/Areas` (kotwice, sites), treści questów. Strzałka i „Idź do” dalej
prowadzą przez portale do S2/S3 (audyt, problem 3).
