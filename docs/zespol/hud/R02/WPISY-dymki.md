# WPISY hud dymki (HUD R02 fala 1) dla dyrektor-tech

## Theme (propozycja, plik wspólny)
- `Theme.Size.TooltipWidth = 340` → `300` (właściciel §5: mniejsze; `ItemTooltip` już bierze `math.min(TooltipWidth, 300)`).
  Razem z `tests/uiframe.spec` (`ITEM_TOOLTIP.w`), które dziś liczy miejsce dla 340: przy 300 tylko więcej luzu.

## Keybinds (propozycja do decyzji)
- Brief mówi „szczegóły pod Shift”; dziś klawisz `item_details` = Alt (konfigurowalny). Zostawione Alt (Shift bywa
  sprintem / zaznaczaniem w siatkach); zmiana domyślnego klawisza to jedna linia w `UI/Keybinds`, nie w tym pakiecie.

## Admin (poza pakietem, drobne)
- `src/server/Admin/Items.luau:799` zrzut dymka pisze `TooltipModel.plain(line.text)`: od R02 różnica stoi w `line.delta`;
  przy zrzucie z porównaniem użyć `TooltipModel.lineText(line)` (dziś zrzut nie porównuje, więc nic nie ginie).

## DECYZJE (propozycja)
- 2026-12-15 HUD R02 dymki: różnica liczby w dymku przedmiotu to pole linii `delta` ({ text "▲12"/"▼6"/"=", tone }) w stałej
  kolumnie po prawej (wiersz z dwiema liczbami, szybkość · DPS, zostaje w tekście „▲0,10”); `Model.verdict` =
  `TooltipModel.verdict` (ItemScore.isUpgrade jak karta „Lepszy przedmiot”) jako plakietka „▲ Lepszy” / „▼ Gorszy”.
- 2026-12-15 HUD R02 dymki (PYTANIA P5): rama dymka, pasek nagłówka i plakietki w kolorze rzadkości (zmienia 2026-12-08:
  niebieska rama dla wszystkich), wnętrze granatowe; legendarny/mityczny z poświatą na górnej krawędzi; nagłówek
  przypięty nad przewijaną treścią; szerokość ≤ 300. Telefon: „Pokaż założone” w pasku pod treścią przełącza dymek.

## SESJE (propozycja)
- HUD R02 dymki: `Logic/TooltipModel` (`delta`, `verdict`, `deltaRich`, `lineText`, `UP/DOWN/SAME`, `DELTA_HEX` z
  `UiPalette.itemTip.delta`), `Components/ItemTooltip` (kolumna różnic, plakietki, RarityFrame.panelStroke, poświata,
  nagłówek poza ScrollingFrame, przełącznik założonego na dotyku), `UI/SkillInfo` (nazwa/ranga i koszt w kolorach dymka),
  Localization (`tooltip.verdict.*`, `tooltip.worn.show/back`), testy `itemcompare` (verdict = karta), `tooltip`.

## PROGRESS (Niedokończone)
- HUD R02 dymki: brak przeglądu w Studio (kolumna różnic przy 300 px i zawijanie długich nazw statystyk, plakietka na
  krawędzi, przełącznik „Pokaż założone” na telefonie).
