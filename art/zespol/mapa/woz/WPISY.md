# WPISY: mapa.woz (okno podróży wozem, posterunki na mapie)

## DECYZJE (do docs/DECYZJE.md)
- Okno wozu = okno „Podróż” z zakładkami Wóz / Kamienie (audyt teleporty P1+P4, makieta_1): po lewej (telefon: u góry) mapka trasy z krainami, kropkami posterunków, „tu jesteś” i przerywaną linią do wyboru; po prawej posterunki według krain (nagłówek: nazwa i poziomy), wiersz = sama nazwa; „tu jesteś”, nieoczyszczony szlak szary „Oczyść szlak”, lądowanie ponad poziom szare „od poz. X”, ★ dla poziomu (domyślny wybór, inaczej pierwszy dostępny). Rozwinięcie: poziomy okolicy i najbliższe expowisko albo powód blokady. Stopka: „Jazda ok. 3 s” + „Jedź” z ceną w złocie (Logic/WagonList).
- Zakładka Kamienie: kamienie teleportu z plecaka (odpoczynek po prawej), „Użyj” działa jak z plecaka (ItemController.Use → wybór Kamienia Podróży); bez osobnego wyboru miejsc w samym oknie.
- Posterunki na mapie M i minimapie: symbol ⊕ (kategoria outpost, filtr Podróż) tylko w prototypie otwartego świata; nieoczyszczony przygaszony; karta: nazwa, „Wóz jeździ” albo „Quest woźnicy: Oczyść szlak wozu”, odległość/trasa, „Idź do” (do woźnicy), „Wyśrodkuj”. Tekst „Quest”, nie „Zadanie” (słownik UI-ZASADY).

## SESJE (do docs/SESJE.md)
- mapa.woz: nowe `Logic/WagonList.luau` (+ `tests/wagonlist.spec.luau`), przebudowane `UI/Screens/WagonWindow.luau`, `NpcController` (UseStone), `WorldMap/Canvas.luau` i `Cards.luau` (ikona i karta outpost), `Hud/Minimap.luau`, klucze `wagon.*` pl/en (usunięte nieużywane wagon.group.*, closedInfo, line, atWagon).

## Na później
- Komentarz w `Logic/MapMarkers` („outpost … no data yet”) i nagłówek `WagonService` („Client today … VendorShop”) są nieaktualne: nie ruszałem (pliki innych wątków).
- Symbol ⊕ nie ma jeszcze sylwetki w atlasie mapy (P7: koło wozu, grafik-2d). Mapka trasy nie ma nazw krain (są w nagłówkach listy).
