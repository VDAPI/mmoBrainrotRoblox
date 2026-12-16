# HUD R02: paczka do wgrania (F0c)

Wgraj 5 plików naraz (Bulk Import albo MCP `upload_image`) i wpisz id do `src/shared/Data/UiArtSheets.luau`
(klucz = nazwa pliku, wartość `rbxassetid://<cyfry>`). Nazwy plików zostaw bez zmian.

| Plik | Rozmiar | Co to |
|---|---|---|
| `ui_hudicons_01.png` | 1024², siatka 8×8 po 128 px | ikony HUD 1–64 (alfabetycznie, `art/zespol/hud/ikony/svg/A`), klucze `hudicons/<nazwa>` |
| `ui_hudicons_02.png` | 1024², siatka 8×8 po 128 px | ikony HUD 65–74 (st_info … whatsnew; fala 4 `ikony`) |
| `ui_hudframes_01.png` | 1024² | rama okna (9-slice 72), okucie, plakietka-wstęga, obręcz medalionu, klin z grotem, żelazna płytka (9-slice 24), 5 ramek rzadkości, ramki buff/debuff, szewron, rowek i gałka suwaka |
| `ui_hudfx_01.png` | 1024² | półkole zegara odnowienia, promienie poziomu, błysk krawędzi, winieta, 3 latarnie (śmierć), kafel desek |
| `single/loading__brama.jpg` | 1280×720 | tło ekranu wczytywania (brama) |

Dokładne obszary (x, y, w, h, SliceCenter) są w `hud_r02.json` i w `Data/UiArt.luau` (`REGIONS`, `ICONS`).
Dopóki id jest puste, gra rysuje wszystko kodem jak dotąd. Bez krwi, ran i gore.

Odtworzenie: `python3 tools/icons/build_hud_r02.py` (render Chrome, `tools/icons/render_svg.sh`), potem
`python3 tools/icons/import_ui.py --hud art/zespol/hud/_wgranie/R02/hud_r02.json` (art/ui + Data/UiArt).
