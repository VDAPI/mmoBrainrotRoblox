# Brief R02: niedźwiedź, dzik, mamut, wiwerna (tylko to, co słabe)

Czytasz: `docs/zespol/potwory/KARTA.md`, `docs/zespol/GUST.md`, `CLAUDE.md`, dotychczasowy styl swojego potwora
(`Data/QuadStyles.luau` albo `Data/BipedStyles.luau`: grep po nazwie; tylko czytasz) i górę swojego silnika.
Kilku agentów pracuje w JEDNYM katalogu repo, każdy na jednym pliku: `src/shared/Data/MonsterStyles/<Nazwa>.luau`
(`return function(base, mirrored): {a, b}`, dziś kopia). Podmieniasz w nim tylko wskazane ruchy; reszta stylu (chody,
zdolności, nazwy akcji i kluczy) zostaje. Silniki, rejestry i git (commit, checkout, stash) są Producenta.
Zepsuty plik psuje film innym: szkic w `/tmp`, `lune run`, potem kopia na miejsce. Nie wracaj z niedokończonym plikiem.

- Siatki `/tmp/mm` (tylko czytasz). Film: `lune run tools/anim/film/mobs/sim.luau /tmp/mm /tmp/r2_ID/f.json 24 ID:death`
  (`ID@b:...` = wersja b), potem `python3 -I tools/anim/film/mobs/render.py --meshes /tmp/mm --film /tmp/r2_ID/f.json
  --out /tmp/r2_ID --size 220 --cols 12 --views bok,gra`. Najpierw nakręć obecny ruch i zobacz (Read), co jest źle.
- Czasy: zwykły cios trafia 0,55 s po starcie (zapowiedź + `strike`), złota ramka = trafienie. Śmierć (strike + follow +
  recover) najwyżej 1,45 s, upadek widoczny w całości; na końcu ciało LEŻY na ziemi: najniższe punkty siatki na 0 (±0,1
  studa), ani w powietrzu, ani pod ziemią; policz to z siatki na ostatniej klatce, nie tylko okiem.
- `a` = najlepsza, `b` = wyraźnie inny pomysł. Min. 3 przebiegi film → najsłabszy punkt → poprawka.
- Koniec: `stylua` na swoim pliku, `luau-lsp analyze --platform=roblox --sourcemap=sourcemap.json
  --definitions:@roblox=globalTypes.d.luau <plik>` bez TypeError. Filmy do `/mnt/project-files/zespol/potwory/R02/`:
  `ID@teraz`, `ID@a`, `ID@b` (render `--mp4 --size 420 --views gra,bok --label @a`, stany ze zlecenia; `@teraz` nakręć PRZED
  zmianami). Procesor jest wspólny: jeden render naraz, małe klatki w trakcie.
- Testy: tylko `lune run tests/run.luau quad` (wiwerna: `biped`), gdy kończysz. Bez podagentów.

RAPORT krótko: co było źle, pomysł `a` i `b` po zdaniu, zmienione nazwy (najlepiej żadne), największa słabość.
