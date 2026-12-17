# WPISY s3-minimapa (S3 otwarty świat, audyt R01 minimapa P1 / P2 / P7)

## docs/DECYZJE.md
- S3 minimapa ciągła (tylko z włączonym otwartym światem; wyłączony = bez zmian): krainy w zasięgu tarczy rysują się w jednej warstwie świata, która przy przejściu granicy tylko się przesuwa (bez przebudowy i mignięcia); sąsiad przygaszony za cienką przerywaną granicą, jego nazwa na krawędzi tarczy ze strzałką kierunku („Mroczny Bór →”); nazwa nowej krainy u góry tarczy przez 3 s po wejściu pieszo (tego nie było w HUD: AreaController nazywa tylko okolice). Logika: `Logic/MinimapWorld`.
- S3 strzałki na krawędzi: jeden budżet maks. 5 (quest > „Idź do” > drużyna > boss > posterunek > kupiec), gwiazdka questa z odległością „320 m”, cel/drużyna/boss/kupiec w sąsiedniej krainie wskazywane wprost (kierunek w świecie, nie przez wyjście); nowa strzałka do najbliższego posterunku z odblokowanym wozem. Strzałki elit (Oko Zwiadowcy), łowców i list gończych zostają poza budżetem (osobne mechaniki).
- S3 drogi: drogi z `Data/WorldWays` jako trakty (jasne, grubsze, z ciemnym poboczem); dane nie mają rodzaju drogi, więc „boczne” to ścieżki ze szkicu mapy. Przełęcze (drogi region–region) jako symbol `pass` z nazwą w podpowiedzi (klucze `minimap.pass.<id>`); posterunki wszystkich otwartych krain jako ⊕.

## Na później
- Rodzaj drogi w `Data/WorldWays` (trakt / boczna / ścieżka) → trzy grubości; symbole sąsiada (NPC, portale) poza posterunkami i przełęczami nie są rysowane; kierunek do celu w innej krainie jest prosty (po świecie), nie po drogach (MapRoute).
