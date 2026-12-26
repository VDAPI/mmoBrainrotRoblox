# Wpisy do plików wspólnych: mapa.swiat-okno

## docs/DECYZJE.md
- Mapa (M): jedno płótno całego świata dla każdego zbliżenia (1 px płótna = 1 stud); płótna krain, sąsiednie kwadraty i mgła usunięte. Jaskinie i lochy zostają na `WorldMap/Canvas`.
- Podpis „Następny: 14:00” przy kurhanie bossa świata schodzi z mapy (zostaje na karcie); przebudzony boss widać od najdalszego zoomu.

## docs/MAPA-KODU.md
- Okno mapy: `WorldMap/World` (płótno świata), `Ground` (obraz / kafle / rysunek zastępczy), `Atlas` (które znaki i jak wyglądają), `Marks` (pula przycisków), `Route` (droga do celu), `Canvas` (tylko jaskinie i lochy). Logika: `Logic/WorldAtlas`, `Logic/WorldMapView`.

## docs/JAK-DODAC.md
- Obraz świata: id w `Data/WorldPicture` (`overview`, `tiles`, `city`); ramka tylko tam. Puste `overview` = rysunek z danych.
- Znak na mapie świata: `Logic/WorldAtlas.marks` + wygląd w `WorldMap/Atlas.look`.
