# WPISY hud uklad (fala 1) dla dyrektor-tech i pakietów fal 2–3

Gałąź `zespol/hud/uklad-r02`. Lokalizacja, Definitions, Config, UiArtSheets: bez zmian (klucz `menu.hudLayout` już był).

## Rozcięcie `Screens/Hud/init.luau` (bez zmiany zachowania)
- `Hud/Portrait.luau` `(scope, _props?) -> Instance`: portret, kropka PvP (przełącznik na PC), imię, paski.
- `Hud/ExpBar.luau` `(scope, _props?) -> Instance`: pasek EXP, procent na najechanie, kostka zamrożenia.
- `Hud/EffectsRow.luau` `(scope, { Model }) -> Instance`: błogosławieństwo, herb gildii, eliksiry, efekty, '+N'.
- `Hud/MenuBelt.luau` `(scope, MenuBelt.Props) -> Instance` (Folder "MenuBelt"): model paska (HudBar), menu nad
  minimapą, drugi rząd, szuflada telefonu, lista „⋯”. `Hud.MenuEntry = MenuBelt.MenuEntry` (ScreenController bez zmian).
- Testy czytające kod (hudbar, hudmenu, hudtips, hudlayout, hudzones, textargs, TextScan) wskazują nowe pliki.

## Nowe strefy (Logic/HudZones, PC; tablet zostaje jak przed R02)
- `CONSOLE` (P2): portret 300×94 na lewym końcu paska akcji, cel 300×66 na prawym, linia rzucania 300×22
  (`CAST_BAR.pc`) między nimi, wszystko GAP nad paskiem; nad portretem rząd efektów 34, Auto 36 w medalionie
  (`autoAt` 66,54; `HudZones.INSIDE.auto = "portrait"`), popover Auto nad rzędem efektów; nad celem jego efekty
  (196) i „Akcje” 96×34. `Zones.console = true`, a target/targetEffects/targetActions mają strefę Z1.
- Pas u góry: tylko pasek bossa 612×96 i niska ramka adda 280×38 pod nim (miejsce trzymane zawsze) albo panel areny
  na górze; strefa komunikatów zawsze od 172 przy 1080p (jak przed R02). `BAND_TABLET` 720×112 dla tabletu.
- `PARTY_PC` 312×72 co 78 od `HudStack.PARTY_TOP` (lewa krawędź, wysokość oczu); lewy górny róg pusty.
- `EXP_BAR` na PC tak szeroki jak pasek akcji, pod nim. `DEATH` 396×510. `CORNER_PC = {}` (PC nie rysuje PvP ani
  poczty w rogu), `menuSpace(w, touch?)` / `menuSpace2(w, touch?)` (tablet: szerszy pas).
- 1920×1080: portret (501,836)-(801,930), cel (1119,864)-(1419,930), linia (810,908)-(1110,930), pasek akcji
  501–1419, karta (1580,838)-(1898,990). HUD w walce 23–26% ekranu (≤ 30% na ekranach planu; 1024×600 do 31%).

## Telefon (Logic/PhoneHud, audyt telefon P2+P3)
- `ARCS.tall` (warstwa ≥ 400): Atak 84, 5 umiejętności 58 na łuku r 156 (kąty 184…85), odstępy ≥ 8, miejsce
  `jump` 52 w łuku (kąt 147, r 76). `ARCS.short` (< 400, pasek Robloxa 58 na 844×390 / 667×375): 80 / 52, r 128,
  odstępy 6,7 (było 2), bez skoku: łuk 58 nie mieści się pod minimapą.
- Mikstury 180×56 zaraz za łukiem (najbliższa ~188 pt od środka Ataku, było ~290), „1/2” i „Cel” 52×52 obok nich
  w dolnym rzędzie, pierścień sprint/koń/płaszcz nad miksturami (krok 72), poczta 52 na jego końcu. Strefa M kończy
  się 8 nad całą grupą. `MIN_TOUCH_PT = 44`, `GAP_TOUCH = 8`, `PhoneHud.points(v)`, `PhoneHud.arc(h)`,
  `skillCenter(i, h?)`.
- Stałe `ATTACK/SKILL/RADIUS/ANGLES` = łuk krótki (pasuje wszędzie). **Pakiet telefon (fala 3)**: `MobileSkills`
  ma czytać `PhoneHud.arc(h)` / `skillCenter(i, h)` i rysować skok w miejscu `jump`; przycisk strony ma 52×52
  (napis „Umiejętności 1/2” się nie zmieści: „1⇄2” z kropkami, P3 audytu).

## Dla pakietów fali 2 (czytają strefy, liczb nie zmieniają)
- **postac**: `Portrait` ma UIScale = strefa/340×110 (≈0,85) jako tymczasowe dopasowanie do `CONSOLE.portrait`;
  po przerysowaniu do 300×94 usuń skalę. AutoGroup czyta `auto` (36) i `autoPopover` (nad efektami).
- **cel**: `TargetFrame` rysuje dziś 420×92 z efektami pod ramką i „Akcje” z prawej; na PC ma czytać
  `HudSlots.sizeOf("target")` (300×66), efekty w `targetEffects`, „Akcje” w `targetActions` (nad ramką), add w
  `addFrame` 280×38 pod paskiem bossa 612×96.
- **pasek**: `CastBar` czyta `castLine` (300×22 na PC); `ExpBar` czyta `expBar` (szerokość paska akcji).
- **grupa**: `PartyFrames` na PC: `HudZones.PARTY_PC` (312×72, wiersz 78).
- **TutorialTile.OVER_BAR** liczy od starej linii rzucania: kafel samouczka może wejść na konsolę (uklad-2).

## DECYZJE (propozycja)
- 2026-12-15 HUD R02 uklad: na PC „konsola” nad paskiem akcji (portret, linia rzucania, cel), u góry tylko pasek bossa
  z ramką adda / panel areny, lewy górny róg pusty; strefy ~85% makiet, HUD w walce ≤ 30% ekranu. Tablet bez zmian
  do uklad-2.
- 2026-12-15 HUD R02 uklad: telefon, strefa prawego kciuka: łuk 84/58 r 156 ze skokiem na warstwach ≥ 400, krótki
  80/52 r 128 niżej; mikstury tuż za łukiem; miara dotyku 44 pt = 52, odstęp 8.
- 2026-12-15 HUD R02 uklad: `Hud/init` rozcięty na Portrait, ExpBar, EffectsRow, MenuBelt; „Układ HUD” w liście „⋯”
  i w szufladzie telefonu (`HudEditor.open()`).

## SESJE (propozycja)
- HUD R02 uklad: `Logic/HudZones` (CONSOLE, PARTY_PC, ADD_FRAME, BAND_TABLET, CORNER_PC, INSIDE, pas PC, EXP PC,
  DEATH), `Logic/PhoneHud` (ARCS, arc, points, JUMP, nowa grupa kciuka), `Screens/Hud/{init,Portrait,ExpBar,
  EffectsRow,MenuBelt}`; testy hudzones (karta vs róg, 30% i pusty środek), phonehud (strefa kciuka), hudmenu (wpis
  układu), hudbar/skillcostbadge (tablet, łuk warstwy).

## PROGRESS (niedokończone)
- Brak przeglądu w Studio (konsola PC, łuki telefonu). Do fali 2: TargetFrame/Portrait/CastBar rysują stare rozmiary
  w nowych miejscach. Tablet: osobny układ (uklad-2). Telefon < 400: łuk krótki bez skoku.
