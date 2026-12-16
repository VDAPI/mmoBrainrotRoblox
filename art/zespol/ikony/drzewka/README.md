# Ikony drzewek umiejętności (ikony-R01, 2026-12-16)

Zastępują emoji w oknie K: węzły drzewek 4 klas (`drzewka/node_<id>`), nagłówki kierunków/gałęzi
(`drzewka/dir_<Klasa>_<id>`) i 8 umiejętności bez obrazka (`umiejetnosci/skill_<id>`).

- Symbole: biblioteka game-icons.net (CC BY 3.0, autorzy: Lorc, Delapouite i inni, https://game-icons.net).
  Wymaga podpisu w napisach gry / wiki. Mapa węzeł → symbol: `mapa/<Klasa>.json`, zmiany po krytyku `mapa/ZMIANY-v2.md`.
- Wariant A (polecany): `heightmaps2.py full_spec.json <h>` → `emblem3d.py full_spec.json <h> <out> 256`
  (bpy 5.3 jako moduł, Cycles CPU, ~4 s na ikonę). Wariant B: `render_icon.py`. Arkusze: `sheets.py`.
- PNG 256 px: `/mnt/project-files/zespol/ikony/R01/png_A/` (i `png_B/`).
- Kod (klucze UiArt, TreeTab, import_ui) na gałęzi `zespol/ikony/R01-kod`, scalenie po ocenie właściciela.
