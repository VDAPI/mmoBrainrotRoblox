# WPISY s3-mapa (mapa świata M w otwartym świecie, audyt R01 mapa-okno P1, P3, P9)

## DECYZJE.md
- S3 mapa M (otwarty świat włączony): jedno okno, trzy poziomy — Świat (wszystkie krainy na miejscach z WorldLayout,
  ich mała rzeźba, nazwy i poziomy, drogi z WorldWays jasną linią, przełęcze z „od N” i czerwonym „!” gdy za nisko,
  posterunki z wozem), Kraina (mapa krainy z sąsiednimi krainami przygaszonymi na krawędziach) i Okolica; kółko,
  szczypanie i + − przechodzą płynnie między poziomami, przyciski Świat / Kraina / Okolica / ◎ Ja z boku mapy. Na PC
  lista map zastąpiona rzędem krain nad mapą + Szukaj + „≡ Mapy” (szuflada z jaskiniami i lochami). Wyłączony
  przełącznik: okno bez zmian.
- P3 mgła: kraina pod mgłą, gdy postać jej nie odwiedziła (character.visitedMaps albo mapa, na której stoi) i leży
  ponad 5 poziomów nad nią (Logic/WorldMapView.FOG_GAP); kontur, nazwa, poziomy i drogi widoczne.
- Na później: RegionWatcherService (wątek świata) nie zapisuje visitedMaps przy przejściu pieszo — jedna linia tam
  dałaby mgłę „byłeś / nie byłeś” (uwaga: visitedMaps steruje też Kamieniem Podróży). Malowany obraz świata w
  kafelkach (P2) zamiast rzeźby liczonej na urządzeniu. Karta przełęczy ma tylko „Wyśrodkuj” (Prowadź po MapRoute
  zrobi wątek nawigacji).

## SESJE.md
- s3-mapa: nowe `Logic/WorldMapView` (+ `tests/worldmapview.spec`), `WorldMap/Canvas` (płótno świata, sąsiedzi,
  `Canvas.project` / `worldOf`), `WorldMap/init` (poziomy, przejścia zoomu, rząd krain, szuflada list na PC),
  `WorldMap/Overlay` (gracz, grupa, cel, znaczniki przez `Canvas.project`), `WorldMap/Cards` (karta przełęczy),
  `UI/MapReliefState` (małe rzeźby krain: `requestThumb` / `thumb`), klucze `worldmap.level.*`, `worldmap.world.*`,
  `worldmap.pass.*`, `worldmap.jump.*`.
