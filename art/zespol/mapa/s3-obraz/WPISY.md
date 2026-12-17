# WPISY s3-obraz (malowany obraz mapy M i minimapy)

## DECYZJE.md
- S3 obraz mapy (audyt R01 mapa-okno P2): relief mapy M i minimapy wygląda jak malowana mapa w stylu C „chłodny zmierzch”,
  nadal liczony z terenu na urządzeniu: własna paleta farb materiałów (`MapLooks.MAP_PAINT`, `mapPaintOf`, `relief`,
  `reliefSnowOf`; kolory terenu w świecie bez zmian), ciepłe światło z NW i granatowe cienie, korony lasu, śnieżne czapy
  na szczytach (Popielne Pustkowia bez śniegu), piana i linia fali przy brzegu, tuszowy kontur lądu i wybrzeży, plamy
  i ziarno papieru, winieta poza krawędzią lądu. Szkic: drogi złoto-brązowe z ciemnym obrzeżem, budynki jako ciemne dachy
  z konturem i jasną kalenicą, mury z jasnego kamienia.
- Na później: drzewa z generatora (WorldGen trees) jako symbole lasu; miasto nie ma reliefu (szkic TownSketch).

## SESJE.md
- s3-obraz: `Logic/MapRelief` (siatka z ramką 3 punkty, 13-punktowe zmiękczenie, szum hash, nowe cieniowanie),
  `Data/MapLooks` (farby mapy), `UI/MapSketch` (obrzeża dróg, dachy), `tools/maps/relief_png.luau` + `.py` (podgląd
  PNG reliefu regionów i świata wg `WorldLayout.PROTO_OFFSETS`). Koszt: ok. +8% czasu na piksel (Lune), plaster klatki
  bez zmian (MapReliefState 2 ms).

## Wiki
- `tools/wikirelief.luau` używa `MapRelief`: wiki potrzebuje ponownego `npm run data` / reliefów map
  (scripts/map-relief.mjs), żeby pokazać nowy wygląd (nie uruchamiano npm).
