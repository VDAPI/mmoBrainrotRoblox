# HUD R02: paczka do wgrania (F0c)

Wgraj 5 plików naraz (Bulk Import albo MCP `upload_image`) i wpisz id do `src/shared/Data/UiArtSheets.luau`
(klucz = nazwa pliku, wartość `rbxassetid://<cyfry>`). Nazwy plików zostaw bez zmian.

| Plik | Rozmiar | Co to |
|---|---|---|
| `ui_hudicons_01.png` | 1024², siatka 8×8 po 128 px | WGRANY (stary układ F0c, 50 komórek, 43 klucze); nie przerysowywać |
| `ui_hudicons_02.png` | 1024², siatka 8×8 po 128 px | WGRANY: st_info … whatsnew (10 ikon fali 4) |
| `ui_hudicons_03.png` | 1024², siatka 8×8 po 128 px | DO WGRANIA: 21 ikon fali 4 spoza 01/02 (md_*, crest_*, hunt, menu-belki …); układ zamrożony |
| `ui_hudicons_04.png` | 1024², siatka 8×8 po 128 px | DO WGRANIA: 20 ikon R02b w miejsce kolorowych emoji (crown, rest, search, streak, dice, gift, scroll, trash, book, notice, calendar, medal_1–3, title, surrender, freeze, cue_run, cue_together, fishing) |
| `ui_hudframes_01.png` | 1024² | rama okna (9-slice 72), okucie, plakietka-wstęga, obręcz medalionu, klin z grotem, żelazna płytka (9-slice 24), 5 ramek rzadkości, ramki buff/debuff, szewron, rowek i gałka suwaka |
| `ui_hudfx_01.png` | 1024² | półkole zegara odnowienia, promienie poziomu, błysk krawędzi, winieta, 3 latarnie (śmierć), kafel desek |
| `single/loading__brama.jpg` | 1280×720 | tło ekranu wczytywania (brama) |

Dokładne obszary (x, y, w, h, SliceCenter) są w `hud_r02.json` i w `Data/UiArt.luau` (`REGIONS`, `ICONS`).
Dopóki id jest puste, gra rysuje wszystko kodem jak dotąd. Bez krwi, ran i gore.

Stan 2026-12-16: 01, 02, ramki, fx i brama są wgrane; czekają `ui_hudicons_03.png` i `ui_hudicons_04.png` (R02b). Podgląd kluczy:
`kontrola/hudicons_0N_kontrola.png`. Wgrany obraz pilnuje `tests/uiart.spec.luau` (UPLOADED: id + sha pliku).

Odtworzenie: `python3 tools/icons/build_hud_r02.py --keep-uploaded` (wgrane arkusze zostają bez zmian, render Chrome, `tools/icons/render_svg.sh`), potem
`python3 tools/icons/import_ui.py --hud art/zespol/hud/_wgranie/R02/hud_r02.json` (art/ui + Data/UiArt).
