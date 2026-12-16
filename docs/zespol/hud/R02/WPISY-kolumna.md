# WPISY: kolumna (HUD R02 fala 2), gałąź `zespol/hud/kolumna-r02`

Kolumna paneli (Cele, Minutniki, wydarzenia) jako jedna rzecz: żelazne płytki jednej szerokości, medaliony rodzaju,
jeden poziom zwijania, Minutniki pod Celami.

## Net/Definitions, Config, Data/UiArtSheets
- Brak zmian.

## Localization (dopisane w moim bloku `-- HUD R02 kolumna`, pl + en)
- `hud.kolumna.arenaQueue` = „{mode} · {time}” (pigułka kolejki areny; medalion zastępuje „⌛” z `arena.panel.queue`,
  stary klucz zostaje nieużywany — do usunięcia przy sprzątaniu).
- `tracker.group.quests` nie jest już wyświetlany (Cele bez nagłówka grupy) — zostaje, `TrackerFold` go zna.

## Pliki poza listą pakietu (minimalne)
- `Logic/HudStack.luau` (logika, bez liczb): `ORDER` — `"timers"` za `"questTracker"` (P12), a element rosnący
  (tracker) w `place` zostawia pod sobą miejsce na pokazane elementy po nim (suma ich wysokości w bieżącym trybie +
  GAP). Minutniki zwijają się i chowają za „+N” pierwsze; kolejność chowania daje też priorytet jednej linii telefonu
  (boss > wydarzenie > Księżyc > turniej > Cele > Minutniki, audyt P6). Testy hudlayout/trackerfold bez zmian, zielone.
- `tests/panelheader.spec.luau`: stub `ArtIcon`; grupy trackera i Minutników to `PanelHeader.caption` (zamiast
  sprawdzenia `KeepValue = true` w trackerze).

## Dla dyrektor-tech / innych pakietów (nie moje pliki)
- **HudStack (uklad-2)**: `TRACKER = PANEL_PC = 280` (jedna szerokość kolumny, ~87% makiety 320). Tracker i panele
  rysują już `PanelHeader.width` = `PANEL_PC`; model `HudZones`/`floorAbove` liczy jeszcze tor 300 (o 20 px szerszy,
  nic nie nachodzi).
- **UI/HudDrag (P3)**: `HudDrag.frame` pokazuje „≡” i „↘” zawsze poza edytorem. Propozycja: `gripsShown` = najechanie
  na panel (PC, z ~0,35 s zwłoki jak w `QuestTracker`) i nigdy na dotyku (dotyk przesuwa w edytorze „Układ HUD”).
  Tracker robi to już sam.
- **cel (WorldBossPanel)**: tytuł bez „👑”, `PanelHeader.new{ Kind = "boss" }`, ciało przezroczyste z
  `PaddingLeft = PanelHeader.PAD_LEFT`, `Content = PanelHeader.plate(scope, { Kind = "boss", Content = body })`,
  szerokość `PanelHeader.width(touch, compact)`.
- **ikony (atlas)**: 6+1 medalionów do `hudicons` (128², kolorowe, `tint = false`): `md_boss` (korona, czerwień),
  `md_event` (miecze, bursztyn), `md_moon` (tarcza krwawego księżyca, karmin — bez sierpa: zakaz symboli religijnych),
  `md_tourney` (puchar, błękit), `md_arena` (tarcza, brąz), `md_timers` (klepsydra, stal), `md_quests` (zwój, złoto).
  Do czasu wgrania `PanelHeader.medallion` rysuje je kodem w żelaznej obręczy (`hudframes/medallion`, gdy wgrana).
- **Elite2Timer (PC, nad rogiem)**: nie jest w kolumnie; może przyjąć `PanelHeader.plate{ Kind = "timers" }`.
- Listwa kolumny z nitami (AUDYT P1, „nowa ramka kolumny”): nie zrobiona — nity są w rogach każdej płytki; jeśli
  właściciel chce listwę, to element `HudSlots`/`init` (uklad-2).

## Nowe API (Hud/PanelHeader)
- `Props.Kind` ("boss" | "event" | "moon" | "tourney" | "arena" | "timers" | "quests"): medalion na początku, kolor
  wartości; strzałka zwijania przeszła na prawy koniec linii.
- `PanelHeader.plate(scope, { Kind?, Content, Name? })`: płytka (granatowe żelazo, jasna krawędź górna, 4 nity, pasek
  rodzaju 4 px); `Content` przezroczysty z własnym układem, `PAD_LEFT` 10 / `PAD_RIGHT` 8.
- `PanelHeader.caption(scope, { Title, Value?, Open, OnClick })`: cienki podpis grupy (kapitaliki 13, krem 80%,
  linia, wartość, mała strzałka), wysokość `captionHeight(touch)` = 20 PC / MinTouch dotyk.
- `PanelHeader.medallion(scope, kind, size, props?)`, `PanelHeader.width/Width`, `PanelHeader.kindLook(kind)`,
  `PanelHeader.KINDS`, `PanelHeader.KIND_OF` (id z `HudStack.ORDER` → rodzaj; StackChip).

## DECYZJE (propozycje, 1–3 linie)
- 2026-12-15 HUD R02 kolumna: panele kolumny to żelazne płytki jednej szerokości (PANEL_PC) z paskiem i medalionem
  rodzaju zamiast emoji w tytule; „+N” pokazuje medaliony schowanych paneli.
- 2026-12-15 HUD R02 kolumna (P12): Minutniki pod Celami (zmienia miejsce z 2026-12-10), zwijają się i chowają
  pierwsze.
- 2026-12-15 HUD R02 kolumna (P5): Cele bez nagłówka grupy „Questy” (questy od razu pod „Cele”, zawsze pierwsze, z
  plakietką „Lv N”, śledzony świeci bursztynem); Zlecenia, Osiągnięcia i grupy Minutników to cienkie podpisy. Śledzone
  zlecenie nie skacze już na górę (zmienia S134k).
- 2026-12-15 HUD R02 kolumna (P3): uchwyty trackera tylko po najechaniu (PC); dotyk przesuwa w „Układ HUD”.

## SESJE (propozycja)
- HUD R02 kolumna: `Hud/PanelHeader` (Kind, plate, caption, medallion, width), `Hud/QuestTracker` (płytka, jeden
  poziom, Lv, śledzony, uchwyty na najechanie, questy pierwsze), `Hud/TimerPanel` (płytka, podpisy), `Hud/StackChip`
  (medaliony), `BloodMoonPanel`, `WorldEventPanel`, `TourneyPanel`, `ArenaPanel` (płytka, bez emoji, jedna
  szerokość), `Logic/HudStack` (ORDER, rezerwa pod rosnącym), Localization `hud.kolumna.arenaQueue`, test panelheader.

## PROGRESS (niedokończone)
- Brak przeglądu w Studio (kształty medalionów rysowanych kodem, rozmiar 20–24 px, kolory pasków). Pierścień czasu w
  Minutnikach (P4) nie zrobiony. Medaliony `md_*` czekają na atlas. WorldBossPanel jeszcze w starym wyglądzie (pakiet
  cel). Uchwyty paneli wydarzeń widoczne stale (HudDrag).
