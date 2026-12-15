# WPISY: dostosowanie (HUD R02 fala 1), gałąź `zespol/hud/dostosowanie-r02`

Tryb „Układ HUD”: gracz przesuwa, ukrywa i skaluje każdy zarejestrowany element HUD, osobno PC i telefon.

## Net/Definitions
- Brak zmian. `SetSetting` ma już `rate = 2`; edytor wysyła co najwyżej 2 zapisy na sekundę (tylko po „Gotowe”).

## Config / Data/UiArtSheets
- Brak.

## Localization (dopisane w moim bloku `-- HUD R02 dostosowanie`, pl + en)
- `hud.layout.*` (tytuł, podpowiedzi, przyciski, licznik ukrytych, ostrzeżenie o nakładaniu) i `hud.layout.el.<id>`
  dla każdego id z `Logic/HudLayout.ELEMENTS` (test hudlayout sprawdza oba języki).

## Pliki poza listą pakietu (minimalne dopiski)
- `Controllers/ScreenController.luau`: `HudEditor.mount(scope, UIController.GetLayer("Modals"), { CloseWindows,
  SetEscape, SetHotkeys })` zaraz po zamontowaniu HUD (+ require).
- `Services/SettingsService.luau`: "hud" zapisuje `HudLayout.normalize(value)` (stary płaski zapis staje się
  układem obu urządzeń); walidacja nadal `HudLayout.valid`.

## DECYZJE (propozycje, 1–3 linie)
- R02 dostosowanie: `account.settings.hud` = `{ pc = { [id] = Entry }, phone = { ... } }`, Entry
  `{ x?, y?, w?, h?, s?, hidden? }` (miejsce ułamkiem ekranu, skala 0,70–1,30 krok 0,05, `hidden` tylko gdy element
  można ukryć). Stary płaski zapis (S156) czyta się jako oba urządzenia. Nie można ukryć: portret/życie, pasek akcji,
  belka menu z ☰, przycisk ataku na telefonie.
- R02 dostosowanie: tracker zadań nie ma skali (minS = maxS = 1), zmienia szerokość i wysokość (uchwyt ↘ w edytorze).
- R02 dostosowanie: edytor ostrzega o nakładaniu (czerwona ramka + licznik), nie blokuje zapisu; upuszczenie na
  zarezerwowane miejsce (pas celu, strefa komunikatów, karta łupu; strefy telefonu) zsuwa element do najbliższego
  wolnego, jak dotychczasowe przeciąganie.

## SESJE (propozycja sekcji)
- HUD R02 dostosowanie: `Logic/HudLayout` (ELEMENTS 33 elementów, per urządzenie, skala, ukrycie, snap, overlaps,
  normalize, canScale), `UI/HudSlots` (Draft/Pending/Layout, `bind`, `register`, `shown`, `hidden`, `scale`, kolumna
  pomija ukryte), `UI/HudDrag` (czyta układ urządzenia, zapis per urządzenie, rejestracja, uchwyty chowają się w
  edytorze), `UI/Screens/HudEditor` (nakładka), montaż w ScreenController, normalizacja w SettingsService; testy
  `tests/hudlayout.spec.luau`.

## PROGRESS (niedokończone)
- W edytorze widać na razie tylko elementy zarejestrowane: panele wydarzeń (boss świata, wydarzenie, Krwawy
  Księżyc, turniej, minutniki) i tracker zadań. Portret, minimapa, pasek akcji, cel, czat, EXP, belka menu i
  przyciski telefonu rejestrują pakiety fal 2–3 (przepis niżej). Wejście z ☰ i z Ustawień: pakiety `pasek`/`kontrolki`
  wołają `HudEditor.open()`.
- Brak przeglądu w Studio (bez MCP).

## Przepis: rejestracja elementu HUD (dla fal 2–3; propozycja hasła „element HUD w układzie gracza” do JAK-DODAC)
1. Id elementu musi być w `Logic/HudLayout` (`SPECS`: `zone`, `phone`, `hide = false` dla nieukrywalnych, `only`
   dla jednego urządzenia) i mieć klucz `hud.layout.el.<id>` w pl i en. Wszystkie obecne elementy HUD już tam są.
2. Element ma JEDEN korzeń (`GuiObject`) o stałym rozmiarze bazowym, stojący w warstwie HUD (Screens Root albo
   `HudGate.Layer`) lub w jej ramce bez własnego UIScale.
3. Po zbudowaniu korzenia: `HudSlots.bind(scope, "<id>", root)`. Od tej chwili:
   - pozycja gracza (lewy-górny róg, trzymany w całości na ekranie) wygrywa z `Position`/`AnchorPoint` elementu,
     a bez wpisu wraca wbudowane miejsce (element dalej ustawia własne `Position` jak zwykle);
   - skala idzie przez UIScale korzenia (istniejący UIScale jest mnożony, nie nadpisywany);
   - ukrycie wygrywa z `Visible` elementu;
   - edytor rysuje nad nim ramkę z nazwą, uchwytem, −/+, „Ukryj”, „Przywróć”.
   Opcje: `{ place = false }` (element sam stawia się z `HudSlots.entry`), `{ scale = false }`, `{ hide = false }`.
4. Element z kolumny (`HudSlots.join`) nie musi nic robić z ukryciem: ukryty wypada z kolumny sam. Element, który
   liczy swoje `Visible` w Computed, może zamiast opcji `hide` użyć `HudSlots.shown(scope, id, ownVisible)`.
5. Element, który sam stosuje swój wpis (jak `UI/HudDrag`): `HudSlots.register(scope, id, root)` i czytanie
   `HudSlots.entry/scale/hidden(scope, id)`; zapis tylko przez edytor (albo `HudLayout.setEntry` na
   `HudSlots.Value` + `HudSlots.SetPending` + `SetSetting "hud"`).
6. Nie zakładaj pozycji sąsiadów: element może stać gdziekolwiek i mieć skalę 0,7–1,3.
