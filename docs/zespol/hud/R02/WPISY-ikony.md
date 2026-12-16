# WPISY hud ikony (fala 4) dla dyrektor-tech

## Data/UiArtSheets.luau (dopisać obok wierszy F0c)
```
	["ui_hudicons_02.png"] = "",
```
Arkusz 1 zmienił zawartość (74 ikony alfabetycznie, 64 na arkusz): jeśli `ui_hudicons_01.png` był już wgrany,
wgraj go ponownie. Paczka: `art/zespol/hud/_wgranie/R02/` (5 plików).

## Dodane ikony (`hudicons/<nazwa>`, 24 nowe + 1 przerysowana)
- `menu` przerysowana: trzy belki (była druga zębatka). Przycisk zębatki (id `menu`) bierze `settings`
  (`Logic/UiArt` MENU_HUD_ICON `menu = "settings"`).
- Medaliony kolumny (całe, z obręczą): `md_boss`, `md_event`, `md_moon`, `md_tourney`, `md_arena`, `md_timers`, `md_quests`.
- Herby rodzin (Data/Families): `crest_animal`, `crest_humanoid`, `crest_undead`, `crest_beast`, `crest_elemental`,
  `crest_dragon`; TargetFrame podaje je w medalionie (po bossie i herbie klasy, litera do czasu wgrania).
- Przyciski: `hunt` (AutoGrindButton), `auto_potion` (AutoPotionButton), `walk` (NavBar w drodze, WalkPill), `guide`
  (NavBar), `layout` (kafel „Układ HUD” w szufladzie).
- Kafle menu, które po wgraniu spadały do starych sylwetek: `bloodmoon`, `achievements`, `wardrobe`, `emotes`, `vip`,
  `whatsnew`.

## Poprawki cudzych plików (minimalne)
- `UI/Wood.luau`: klucze `hudframes/window_frame` i `hudframes/plaque` (nie istniały w atlasie) → `window`, `ribbon`
  (slice 44/256).
- `UI/UiArtState.luau`: klucz obszaru (hudframes/hudfx) daje wycinek arkusza, nie cały arkusz (dotąd nikt nie pytał
  `UiArtState` o obszar, bo klucze Wood nie istniały).
- `Hud/TargetFrame.luau` (pole `family`), `Hud/MenuBelt.luau` (przełącznik telefonu `menu`, kafel układu `layout`).

## DECYZJE (propozycja)
- 2026-12-16 HUD R02 ikony: 74 ikony HUD w dwóch arkuszach (`ui_hudicons_01/02.png`, 64 na arkusz, alfabetycznie);
  `menu` = trzy belki, przycisk zębatki zostaje przy `settings`; herby rodzin potworów w medalionie celu.

## SESJE (propozycja)
- HUD R02 ikony (fala 4): `art/zespol/hud/ikony/gen_ikony.py` (+24 ikony, podgląd `r02/podglad.png`),
  `tools/icons/build_hud_r02.py` (arkusze po 64), `import_ui.py --hud` (komórki arkusza n), `Data/UiArt`, `Logic/UiArt`,
  `tests/uiart.spec`, `UiArtState` (obszary), `Wood`, `AutoGrindButton`, `AutoPotionButton`, `NavBar`, `WalkPill`,
  `TargetFrame`, `MenuBelt`.
