# HUD R02 fala 1: pakiet kontrolki (wpisy do plików wspólnych)

Gałąź `zespol/hud/kontrolki-r02`. Pliki: `UI/Screens/GameMenu.luau`, `UI/Components/NumberInput.luau`, `TextInput.luau`,
`Details.luau`, `FoldRow.luau`, nowy `UI/Components/Chevron.luau`, testy `uifit.spec` (F1 próg, F8, F9),
`worldlayout.spec` (test „cycling buttons” przepisany na Segmented/Select). Lokalizacja: blok `-- HUD R02 kontrolki`
(dopisane w tym commicie: `ui.number.max`, `menu.hudLayout.open`, `menu.hudLayout.editInfo`).

## Dla pakietu okno (rejestracja rozmiaru)
- Okno `settings` (`Controllers/ScreenController`, dziś `Vector2.new(640, 700)`) powinno dostać rozmiar **L**
  (WindowFrame ~970×630): GameMenu przechodzi na dwie kolumny od `TWO_COLUMNS = 820` wirtualnych px szerokości treści.
  Przy M (≈774) zostaje jedna kolumna, też poprawnie (przewija się). Nic więcej nie trzeba zmieniać.

## DECYZJE (propozycja, 1–3 linie)
- 2026-12-15 HUD R02 kontrolki: Ustawienia na wspólnych kontrolkach: wł./wył. = `Toggle`, 2–3 krótkie opcje =
  `Segmented` (Jakość, Dekoracje, Kamera, Kto może dołączyć), lista = `Select` (Liczby obrażeń, Szepty, filtry łupu),
  liczba = `Slider` z wartością (głośności, czułość kamery 0,2–3,0×, wstrząsy). Suwak wysyła `SetSetting` raz, po
  puszczeniu (W28: 2/s); kontrolka po 1,5 s pokazuje zapisaną wartość, gdy serwer odrzucił/zgubił zapis.
- 2026-12-15 HUD R02 kontrolki: wiersz ustawień 44 px (MinTouch), etykieta Small z (i) zaraz za nią (do 2 linii, bez
  „…”), kontrolka po prawej, cienka linia pod wierszem. Szerokie okno: dwie kolumny (Dźwięk, Grafika, Interfejs |
  Walka, Łup, Społeczność, Skróty), kod nagrody w stopce (PC) albo ostatnim wierszem (telefon). Język obok „Zmień
  postać” w jednej linii.
- 2026-12-15 HUD R02 kontrolki: sekcja Interfejs ma „Układ HUD”: „Ustaw” (główny) zamyka ustawienia i otwiera
  `HudEditor.open()`, „Reset” (tekstowy) jak S156 czyści `hud`. Stary `menu.hudLayout.info` (opis ≡ / ↘) zostaje w
  lokalizacji nieużywany; nowy opis w `menu.hudLayout.editInfo`.
- 2026-12-15 HUD R02 kontrolki: jedna strzałka zwijania `Components/Chevron` (szewron z atlasu `hudframes/chevron`,
  0° zwinięte / 90° otwarte; bez id ▲ obrócone jak dotąd). Używają jej `Details` (słowo „Więcej”/„Mniej” bez
  własnego › / ▼, które zdejmuje kod) i `FoldRow`. `NumberInput`: kamienne płytki „−”/„+” wygaszone na granicy,
  `ShowMax` (płytka „Max”), `Disabled`, klik z dźwiękiem; `TextInput`: pismo Body (20), `Counter` „8/24”.

## SESJE (propozycja)
- HUD R02 fala 1 kontrolki: GameMenu przepisane na Toggle/Segmented/Select/Slider (dwie kolumny, stopka z kodem,
  Układ HUD → HudEditor), NumberInput (Max, blokady, Disabled), TextInput (Body, licznik), nowy Chevron w Details
  i FoldRow (kłódka z `hudicons/st_locked`, 🔒 jako zapas), testy uifit F8/F9, worldlayout. Pliki jak wyżej.

## PROGRESS (Niedokończone)
- HUD R02 kontrolki: brak przeglądu w Studio (dwie kolumny przy L, lista Select rozwinięta w kolumnie, etykiety pl/en
  przy 667×375). Okno `settings` czeka na rozmiar L z pakietu okno.
- Skala UI jako Slider: w grze nie ma dziś ustawienia skali UI (brak klucza w ustawieniach konta), więc nie dodano.

## JAK-DODAC (propozycja wpisu „strzałka zwijania”, HUD R02)
- Strzałka zwijania/rozwijania: `Chevron(scope, { Open = open, Size = 16, Color = kolor_zapasu })` z
  `UI/Components/Chevron`; nie pisz własnego ▲/▸/›. Kandydaci do przejścia w falach 2–3: `Select` (dziś ▼ w komorze),
  `Hud/PanelHeader`, `Section` nie (ma romb z F0b-1).
- Ustawienie z kontrolką: w `GameMenu` `toggle(scope, name, default)`, `segmented(scope, name, default, values,
  prefix)` (2–3 opcje; `uifit F8` mierzy pl/en ≤ 260 px), `choice(...)` (lista), `slider(...)` (wysyła po puszczeniu),
  każde opakowane w `row(scope, order, label, control, infoKey?)`.
