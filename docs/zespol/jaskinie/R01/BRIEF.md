# Jaskinie R01: wspólny brief modelarzy

Przeczytaj najpierw: `docs/zespol/jaskinie/KARTA.md` (cel, styl, budżety, miejsce), `docs/zespol/GUST.md`,
`docs/wyglad/STYL.md`, `docs/ZESPOL.md` §5, `.claude/agents/modelarz-blender.md`. Wzór jakości: modele ocenione na 100 w
`art/zespol/swiat/` (obejrzyj `*_montaz.png` np. `kryjowka-przemytnikow`, `obozu-goblinow`, `chaty-trolli`), wspólne funkcje
bpy: `art/zespol/kit.py`.

## Jak pracujesz
1. Eksport sceny: `lune run tools/maps/caveview.luau <mapa> /tmp/<rzecz>/view.json` (2 s; `export PATH=~/.local/bin:$PATH`).
   Miejsca: `python3 tools/maps/cavespots.py /tmp/<rzecz>/view.json` (dla każdego kąta: ściana, wolna głębokość, wysokość,
   gotowy `rot`, przejścia).
2. Modele: jeden skrypt `build.py` (bpy) buduje wszystkie Twoje GLB. 1 jednostka = 1 stud, Z w górę, **front = −Y** (patrzy na
   środek sali), plecy +Y wchodzą w skałę, początek = podłoga w środku podstawy. Podłoga przy ścianach faluje ±2 st. i
   ściana jest krzywa: podstawy schodzą 2–3 st. pod ziemię, plecy modelu 3–5 st. w skałę. Siatki
   `<prefiks>_<część>__<Materiał Roblox>`, płaskie kolory, bez tekstur. Model wiszący: początek na wysokości podłogi pod nim
   (sam ma Z 14+), żeby ustawiało się go tak samo.
3. Ustawienie: `place.json` = lista `{ "glb": ścieżka od korzenia repo, "p": [x, y, z] (studia gry, y = podłoga), "rot": stopnie, "s": skala
   albo [x, y(głębokość), z(wysokość)], "lights": [{ "p": [x, y, z] w osiach modelu Blendera, "c": "#hex", "range": st, "b": jasność }] }`.
   To samo `place.json` posłuży do wstawienia do gry, więc musi przejść:
   `python3 tools/maps/cavespots.py view.json --check place.json` → 0 bad.
4. Podgląd w prawdziwej jaskini: `python3 tools/maps/caveview.py view.json /tmp/<rzecz>/v --place place.json --cam nazwa:ex,ey,ez:lx,ly,lz:fov`.
   `--drop Nazwa,Nazwa` usuwa stare klocki, które zastępujesz (nazwy buildów w view.json, pole `b`; zwykle wszystkie poza portalem,
   rudami i ramą wyjścia). Kamera jak u gracza: 11 st. nad podłogą, przed nią stoi postać 5,6 st. dla skali.
   Szkice: `--size 640x360 --samples 8` (ok. 20 s). **Maszyna ma 4 rdzenie na 4 agentów**: jedna Twoja renderka naraz, zawsze
   szkice, pełny rozmiar (`--size 1280x720 --samples 24`) tylko na końcowe ujęcia. Modele oglądaj w scenie, nie osobno.
5. Światło jaskini: możesz zaproponować `light.json` (`--light`): `ambient`, `outdoorAmbient`, `fogColor`, `atmosphere`, `tint`,
   `saturation`, `colors` (kolory materiałów terenu tej mapy, np. ciemniejsza skała). Granice (test): jasność względna
   ambient ≥ 0,10, outdoorAmbient ≥ 0,06, fogEnd ≥ 380, density ≤ 0,42, haze ≤ 0,4.
6. Teren jaskini: wolno Ci zmienić **tylko wpis `byMap.<mapa>`** w `src/shared/Data/CaveShapes.luau` (cechy: pool, terrace, pillar,
   stalactites, pit, niche, paint, materiały podłóg sal), żeby zniknęła równa miska. Rdzenie sal zostają suche i płaskie. Potem
   `lune run tests/run.luau cave` musi przejść (bez zmian nazw i liczby sal). Jeśli coś wymaga innego pliku: `WPISY.md`.
   Nie ruszaj innego kodu w `src/`.

## Skały wspólne
Agent `skaly` kładzie na `/mnt/project-files/zespol/jaskinie/skaly/` GLB o stałych nazwach (najpierw szkice, potem gotowe, te same
wymiary). Używaj ich obficie (różne obroty i skale), odwołuj się ścieżką `art/zespol/jaskinie/skaly/<nazwa>.glb` (skopiuj plik do siebie
pod tą ścieżkę, nie commituj go):
`cave_rock_column_01/02` (kolumna podłoga–strop, wys. 40, śr. 12–16) · `cave_rock_buttress_01/02` (żebro ściany 26 × 12 × 30) ·
`cave_rock_arch_01` (rama przejścia, światło 20 × 17, całość 34 × 10 × 26) · `cave_rock_spikes_01/02` (stalagmity 12 × 10, wys. 6–12) ·
`cave_rock_hang_01/02` (stalaktyty śr. 18, długość 14, początek na stropie: `p.y` = wysokość stropu) ·
`cave_rock_boulders_01/02` (głazy 14 × 10 × 7) · `cave_rock_ledge_01` (półka skalna 24 × 8, wys. 10) · `cave_rock_rubble_01` (płaski rumosz 16 × 12 × 0,45).

## Zanim oddasz
Obejrzyj swoje rendery krytycznie: czy sala nie jest dalej pusta? czy widać z 60 studów, czyje to miejsce? czy jest widok „wow”? czy światło
prowadzi wzrok? Popraw najsłabszy punkt, dopiero wtedy oddaj. Zrób przynajmniej dwie wersje głównej sceny i zostaw lepszą.

## Oddajesz
- W `art/zespol/jaskinie/<rzecz>/`: `build.py`, GLB, `place.json`, `light.json` (jeśli jest), `WPISY.md` (krótko: co zastępuje które buildy, kolizje,
  ryzyka), `v01_1.jpg`…`v01_4.jpg` (1280 × 720 z oczu gracza, różne sale) i `v01_karta.jpg`: jeden pionowy montaż 1280 szerokości (na górze małe
  „dziś” obok „nowe” z tej samej kamery, niżej 2–3 najlepsze ujęcia; podpisy po polsku). Maks. 2400 px wysokości.
- Montaż skopiuj też do `/mnt/project-files/zespol/jaskinie/R01/<rzecz>_karta.jpg` (dysk sieciowy: ukośnik na końcu katalogu, nie przeszukuj
  całości).
- Commit tylko swoich ścieżek (GLB też) na swojej gałęzi, `git push -u origin <gałąź>`. Nie pushuj na `main`. Stopka commita:

      Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
      Claude-Session: https://claude.ai/code/session_01RZoNmf1ibjMiC5KwxUXSnr
- Nie uruchamiaj innych agentów ani Studio. Ostatnia wiadomość = RAPORT z briefu roli.
