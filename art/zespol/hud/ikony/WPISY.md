# hud.ikony · wpisy do plików wspólnych (do zrobienia w R02, po wyborze stylu)
- `Logic/UiArt.luau` STYLE: `hudicons = { tint = false }`; ATLAS_NAMES + "hudicons"; FIXED.hudicons = id plików z
  `art/zespol/hud/ikony/svg/A/*.svg` (30: inventory … st_info); `UiArt.menu(id)` najpierw szuka `hudicons/<id>`.
- `tools/icons/import_ui.py`: nowy region `hudicons` z SVG (render 128 px, np. `rsvg-convert -w 128`) i bez nadpisywania
  MAP_FRAMES innych regionów; `Data/UiArtSheets`: wiersz `ui_hudicons_01.png` = "" do wgrania.
- `docs/DECYZJE.md`: „Ikony HUD/menu: rodzina A grawerowany metal, żeton rysuje przycisk, znaki stanu jako obrazy (hud.ikony R01)”.
