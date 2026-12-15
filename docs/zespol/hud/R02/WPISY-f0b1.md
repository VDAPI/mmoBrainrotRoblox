# WPISY pakietu F0b-1 (wspólne komponenty okna), dla dyrektor-tech

## F0a (UiPalette / Theme): role, których brakuje
`UI/Wood.luau` trzyma je jako `Wood.Tokens` z `TODO(F0a)` (wartości z `_kit/kit.css` rodziny A i `okno/okno.css`).
Po scaleniu F0a: wskazać każdy token na rolę Theme i usunąć lokalną stałą.

| Token (`Wood.Tokens`) | Hex | Proponowana rola |
|---|---|---|
| BrassHi / BrassMid / BrassLo | #F3D9A0 / #B98A4A / #4E3416 | `brass.hi/mid/lo` (rampa mosiądzu) |
| BrassEdge | #120A04 | `brass.edge` (ciemny obrys okuć, nitów) |
| PlaqueTop / Plaque / PlaqueLow | #232A3E / #141823 / #0A0D16 | `wood.plaque*` (granatowa wstęga tytułu) |
| PlaqueText | #F6E7C4 | `wood.plaqueText` (dziś #FFFFFF) |
| Amber / AmberDeep / AmberText | #E5A54A / #C9862F / #1B1206 | `paper.accent2` / `paper.accent` / `paper.accentText` |
| Raised | #262B3C | `paper.raised` (wybrana zakładka = jaśniejszy granat deski) |
| Heading / Label | #F4DDA6 / #D9C39A | `paper.heading` / `paper.label` |
| Danger / DangerEdge | #C4473A / #8E2A20 | `wood.danger` (rama i poświata modala „danger”) |

- `Theme.Wood.Base/Light/Dark/Seam` czytane z zapasem (#3E2C1F / #57402C / #24180F / #120C07), gdyby F0a zmienił klucze.
- Pary WCAG do `uipalette.spec`: `Heading` na `Raised` (wybrana zakładka), `AmberText` na `Amber` (licznik),
  `Label` na `paper.surface` (tytuł sekcji), `PlaqueText` na `Plaque`, `iron.text` na `itemTip.surface` (dymek prosty
  i (i) przeszły z żelaza na granat dymków).

## F0c (atlas `hudframes`): klucze, których szuka `Wood.ART`
Brak klucza w `Data/UiArt` albo pusty id w `UiArtSheets` = rysunek kodem (dziś zawsze).

| Klucz | Obraz | 9-slice |
|---|---|---|
| `hudframes/window_frame` | rama okna 256² (deski + okucia) | SliceCenter 72 z każdej strony; rysowany margines 26 px (telefon 13) |
| `hudframes/plaque` | plakietka-wstęga 256×64 | poziomy, 32 px z boków |
| `hudframes/corner` | okucie narożne 64² (lewy górny; reszta obrócona, barwione `ImageColor3`) | bez |

- `UiArtState.Look.size` dla komórki atlasu to dziś stałe `UiArt.CELL` (128). Ramy 256² i 256×64 potrzebują rozmiaru
  komórki w rejestrze (`Cell.w/h`) i `Look.size` z niego; `Wood` bierze `Look.size`, a przy zerze rozmiar z `Wood.ART`.

## okno (fala 1): `Controllers/WindowManager.luau`
- Przekazać pomoc okna: w `openWindow` dodać `Help = parts.Help,` (pole `Window.Parts.Help` i `Window.Props.Help` już
  są). Teksty pomocy (1–3 zdania, ≤240 zn.) → klucze `ui.help.<okno>` w Localization (pl/en).
- `HeaderAction` stoi teraz w LEWYM rogu (stałe miejsca: × prawy róg, „‹ usługa” / (?) lewy).

## Localization (pl/en), propozycje
- `ui.modal.hold` = „Przytrzymaj, aby potwierdzić” / „Hold to confirm”: podpis pod przyciskiem modala z `Hold`
  (dziś wywołujący musi to napisać w `ConfirmText`, np. „Przytrzymaj: Zniszcz”).

## Nowe opcjonalne API (dla pakietów fal 1–3)
- `Window.Props/Parts.Help: UsedAs<string>?` — (?) w lewym rogu nagłówka, otwiera `InfoTip`.
- `Modal.Spec`: `Icon: string?` (glif pieczęci), `IconKey: string?` (klucz UiArt), `Hold: number?` (sekundy
  przytrzymania; Enter w polu wtedy nie potwierdza); `Variant = "danger"` = czerwona rama i poświata.
- `Tabs.Tab.count` / `SideTabs.Tab.count: UsedAs<number?>?` — bursztynowy licznik (0/nil ukrywa, >99 = „99+”).
- `Tooltip.attach(scope, obj, text, details?, rarity?)` i `InfoTip.Props.Rarity` — rama i narożniki w kolorze rzadkości
  (`Rarities.get(id).hex`), domyślnie mosiądz. `InfoTip.Props.Glyph` / `Ring` — (?) nagłówka okna.
- `Wood`: `frame`, `board`, `rim`, `boardShadow`, `rule`, `plaque`, `close`, `corners`, `rivet`, `brass`, `badge`,
  `countText`, `badgeWidth`, `SEAM`, `Tokens`, `ART`. Usunięte: `grain`, `seams`, `studs`, `shelf` (nikt poza
  Window/Modal ich nie wołał).

## DECYZJE (propozycja wpisu)
- HUD R02 F0b-1: rama okna i modala rysowana kodem jako deski + stojaki + mosiężne okucia (9-slice z `hudframes` po
  wgraniu); zakładka wybrana = granat deski z bursztynową krawędzią; nagłówek sekcji = romb (pełny otwarta / pusty
  zwinięta) + linia; dymki proste i (i) na granacie dymków z ramą w kolorze rzadkości. Zmienia 2026-12-09 (kamienna
  belka sekcji, mosiężna kreska pod zakładką).
