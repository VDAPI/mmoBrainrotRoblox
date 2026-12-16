# WPISY hud minimapa (fala 2) dla dyrektor-tech

Gałąź `zespol/hud/minimapa-r02`. Definitions, Config, UiArtSheets: bez zmian. HudZones/PhoneHud/HudStack: bez zmian
liczb w kodzie.

## Localization (dopisane, blok `-- HUD R02 minimapa` na końcu pl/en)
`hud.clock.{dawn,day,dusk,night}`, `hud.clock.toDusk` / `toDawn` („{part} · do zmroku {n} min”), `hud.minimap.zoomIn`
/ `zoomOut`, `hud.bar.group.{character,social,rivalry,rewards}`, `hud.bar.pin` / `unpin`.

## Poza listą plików pakietu (małe, potrzebne do P6; do akceptacji)
- `Logic/HudBar`: `DEFAULT` = 6 widoków (bez Smoczego Sklepu i zębatki), `GEAR = "menu"` (zawsze ostatnia, nie jest
  pinezką), `beltPins`, `belt(pinned, w, w2, icon, gap, fixed, sep)`, `GROUPS` / `GROUP_OF` (grupy listy ☰). Testy
  `hudbar.spec` (nowy blok „HudBar.belt”).
- `Logic/DayCycle`: `period(clock)`, `hhmm(clock, step?)`, `untilTurn(now, offset, hold, length, share)`; testy w
  `daycycle.spec`.
- `tests/hudzones.spec`: strefa `menuBar` przy 1920 = (1486,22)-(1898,74) (wynika z DEFAULT 6 + jedna komórka; było
  1366), sprawdzenie liczb Minimap na `FRAME_W/FRAME_H` (rozmiar ramy bez zmian, 264×266).

## Nowe API (dla innych pakietów)
- `Hud/GameClock.new(scope, { Position?, AnchorPoint?, ZIndex?, Hidden? })`: kapsuła zegara (wysokość
  `GameClock.HEIGHT` 22, odświeżanie `GameClock.REFRESH` 10 s, ukryta na mapach bez cyklu dnia).
- `UI/MenuAttention`: `Mark` ("new" | "waiting" | "urgent"), `flash(scope, state, seconds?)` (jeden błysk 2 s przy
  przyjściu znaku zamiast pulsu), `count(scope, marks)`.
- `Hud/Minimap` Props: `Position?`, `AnchorPoint?` (stoi sam w warstwie HUD).
- Belka i minimapa to elementy HUD: `HudSlots.bind(scope, "menuBar", belt)` i `"minimap"` (w pełnoekranowych ramkach
  `BeltLayer` / `MinimapLayer`, bo `HudSlots.bind` mierzy rodzica, a `Folder` nie jest GuiObject). Lista `Menu` trzyma
  ich miejsce (`Buttons`, `MinimapRoom`), więc prowadzenie i rząd „czeka” nie ruszają się.

## Dla innych pakietów
- **dostosowanie / HudEditor**: na telefonie „menuBar” jest związany z niewidoczną belką (telefon ma ☰ szuflady
  `MenuToggle`); jeśli edytor rysuje ramkę elementu niewidocznego, warto pominąć `drawn == false` albo związać
  `MenuToggle` jako telefonowe „menuBar”.
- **WaitingRow** (nie mój): łańcuszek medalików na obręczy mapy (P6 audytu) czeka; LoginButton/SeasonButton mają już
  iskrę/liczbę i błysk zamiast pulsu. MailButton i 🌙 w rzędzie nadal z czerwonym „!” (Badge).
- **UiPalette**: kolory pór dnia z istniejących ról (Accent.Hot, Brass.Bright, Glow.Lamp, Brass.Light); różowy świt
  z makiety wymagałby roli `clock.dawn`.

## DECYZJE (propozycja)
- 2026-12-15 HUD R02 minimapa: belka 6 przypiętych + ☰ + zębatka (stałe, zębatka ostatnia, nie da się jej przypiąć);
  domyślnie bez Smoczego Sklepu (jest w ☰ → Nagrody); lista ☰ w grupach Postać/Społeczność/Rywalizacja/Nagrody z
  pinezką w wierszu; klawisz tylko w dymku. Zmienia 2026-12-07 (8 domyślnych) i 2026-12-09 (zębatka jako pinezka).
- 2026-12-15 HUD R02 minimapa: znaki menu: bursztynowa iskra (nowe), liczba na ☰ (czeka), czerwień tylko gdy coś
  przepada (przepustka w dniach łaski); jeden błysk 2 s zamiast stałego pulsu ☆/❖.
- 2026-12-15 HUD R02 minimapa: minimapa jako żelazny medalion (tarcza 188 zamiast 220, jedna obręcz z podziałką,
  nit N, tarcza strefy na obręczy, zoom jako nity); pod nią zegar gry (DayCycle, co 10 s) i tablica obszaru (nazwa
  stałej wielkości + chip poziomów w kolorze pasma). Na telefonie tablica znika, zegar w skali 1.

## SESJE (propozycja)
- HUD R02 minimapa: `Screens/Hud/{Minimap,MenuBelt,GameClock (nowy),LoginButton,SeasonButton}`, `UI/MenuAttention`,
  `Logic/{HudBar,DayCycle}`, Localization (blok), testy `daycycle`, `hudbar`, `hudzones`.

## PROGRESS (niedokończone)
- Brak przeglądu w Studio (medalion, belka, zegar na 667×375, lista ☰). Ikony `hudicons` (drawer, more, login,
  season) czekają na wgranie atlasu; do tego czasu glify ☰ ⋯ ☆ i stara sylwetka przepustki.
