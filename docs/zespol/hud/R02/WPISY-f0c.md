# WPISY hud F0c (atlasy HUD R02) dla dyrektor-tech

## Data/UiArtSheets.luau (4 wiersze, po wgraniu przez właściciela wpisać id)
```
	["loading__brama.jpg"] = "",
	["ui_hudframes_01.png"] = "",
	["ui_hudfx_01.png"] = "",
	["ui_hudicons_01.png"] = "",
```
Bez wierszy wszystko działa jak dziś (`UiArt.idOf` = nil). `tests/uiart.spec` dopuszcza brak wiersza tylko dla tych
plików; `import_ui.py --check-ids` liczy je jako „do wgrania”. Zwykły import grafik (run) sam dopisze `""`.

## Jak czytać w kodzie (dla pakietów fal 2–4)
- Ikona: `UiArt.hudIcon(name)` → klucz `hudicons/<name>` (komórka ICONS, `tint = false`), działa w `ArtIcon` jak inne.
  `UiArt.menu(id)` zwraca `hudicons/<id>` (mounts → `mount`) dopiero, gdy arkusz ma id; inaczej `hud/menu_<id>`.
- Rama / efekt: `local id, r = UiArt.regionArt(UiArt.hudFrame("window"))` → `Image = id`,
  `ImageRectOffset = Vector2.new(r.x, r.y)`, `ImageRectSize = Vector2.new(r.w, r.h)`; przy `r.slice`:
  `ScaleType = Slice`, `SliceCenter = Rect.new(r.slice[1], r.slice[2], r.slice[3], r.slice[4])`. `id == nil` → rysuj kodem.
- Nazwy: `UiArt.HUD.icons / frames / fx / loading`. Ramki: window, corner, ribbon, wedge, plate, medallion, chevron,
  slider_groove, slider_knob, buff, debuff, rarity_<common|unique|heroic|legendary|mythic>. Efekty: clock_half,
  rays, edge_flash (9-slice 96), vignette, lantern_<lit|dim|out>, plank (kafel: `ScaleType = Tile`).
- Ekran wczytywania: `UiArt.single(UiArt.loading("brama"))` / `UiArt.fileOf(...)` → `loading__brama.jpg`.

## DECYZJE (propozycja)
- 2026-12-15 HUD R02 F0c: atlasy HUD rysowane w SVG (`tools/icons/build_hud_r02.py`, Chrome), import `import_ui.py --hud`
  do `state["hud"]` i `Data/UiArt.REGIONS`; zwykły import grafik ich nie rusza.

## SESJE (propozycja)
- HUD R02 F0c: `tools/icons/render_svg.sh`, `build_hud_r02.py`, `import_ui.py --hud`, `Data/UiArt` (REGIONS, hudicons,
  loading), `Logic/UiArt` (HUD, hudIcon/hudFrame/hudFx/loading, region/regionArt, menu z hudicons), `UiArtKeys`,
  `tests/uiart.spec`; paczka `art/zespol/hud/_wgranie/R02/`.
