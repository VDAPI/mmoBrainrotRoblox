# mapa / swiat-odkrywanie: wpisy do plików wspólnych

## docs/DECYZJE.md
- 2026-12-25 (mapa, odkrywanie): `character.foundPlaces` trzyma klucze miejsc `Logic/WorldAtlas` (bez kroku schematu). Stara postać bez tego
  pola dostaje raz `map:<kraina>` z `visitedMaps` (jaskinia bez swojej krainy: tylko jej wejście), nowa zaczyna z pustym.
  Miejsca odkrywa `RegionWatcherService` (co ok. 1 s, po ruchu o 10 studów); wejście do jaskini odkrywa jej wejście.
