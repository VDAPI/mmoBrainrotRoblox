# hud.kontrolki: audyt R01 (2026-12-15)

## Teraz
- Okna mają 15 wspólnych kontrolek (`src/client/UI/Components/`), ale gracz widzi głównie trzy: `Button`, `Section`, `ListRow`.
- `Toggle` (▣/□ + tekst) i `Select` (lista) są tylko w oknie dewelopera (DevWindow) i jednym modalu; `Slider` tylko w kreatorze ciała (`LookPicker`).
- Ustawienia (`Screens/GameMenu.luau`) budują własne zamienniki: wł./wył. to przycisk 150×44, który zmienia kolor
  (`GameMenu.luau:148-170`), wybór to przycisk „w kółko” (`:111-138`), głośność to „− 80% +” co 10% (`:198-243`).
- Przycisk: 4 odmiany (główny zielony, kamienny, czerwony, tekstowy), najechanie/wciśnięcie/wyłączenie są, ale wyłączony różni się tylko kolorem (`Button.luau:133-134`).
- Sekcja „▶ Tytuł” to kamienny pasek 32/44 z (i) i jedną linią podsumowania pod spodem (`Section.luau`).
- Waluty to ikony z atlasu, a bez niego znaki ◉ ❖ ◆ ⚔ ↗ (`CurrencyIcon.luau:31-37`); koszt umiejętności to `CostBadge` na slocie.
- Telefon: większość kontrolek ma 44 px, ale pola i przyciski mają 52, a liczba 44 (różne wysokości w jednym wierszu).

## Problemy (od najważniejszego)
1. **Ustawienia nie używają kontrolek.** Wł./Wył. jako przycisk zielony/szary: nie widać, że to przełącznik. Wybór „w kółko” (Jakość, Liczby obrażeń, Szepty): nie widać innych opcji, trzeba klikać na ślepo (`GameMenu.luau:111`). Głośność co 10% przez dwa przyciski zamiast suwaka (`:198`).
2. **Kontrolki z kodu nie są gotowe dla gracza.** `Toggle` to pole wyboru ze znaków ▣/□ (`Toggle.luau:34`), bez wyglądu „wyłączony” poza kolorem tekstu. `Select`: strzałka ▼ przyklejona do tekstu (`Select.luau:118`), lista zawsze 220 px nawet dla 3 opcji (`:163`), wiersze z domyślnym podświetleniem Robloxa (`AutoButtonColor = true`, `:74`, `:114`), brak stanu wyłączonego.
3. **Suwak nie pokazuje liczby** i nie zna powierzchni: kolory na sztywno z „papieru” (`Slider.luau:48,72`), brak stanu najechany/wciśnięty, brak wartości obok.
4. **Pola mają różne miary.** Tekst 52 px i pismo 24 (`TextInput.luau:104`, za duże do kodu nagrody), liczba 44 z przyciskami 38 (`NumberInput.luau:56`), bez „Max”, bez blokady „−” na minimum, bez dźwięku kliku.
5. **Przycisk wyłączony nie mówi dlaczego.** Tylko blednie; brak miejsca na powód („Brakuje 3 120 złota”) i na cenę w przycisku: każde okno skleja cenę po swojemu.
6. **Znaki strzałek.** Zasady piszą „▸ Tytuł” i „Więcej ▸”, a Roblox nie rysuje ▸ (UI-ZASADY §7); kod ma „›” i obrócony ▲. Na makietach strzałka to jedna ikona (szewron), obracana.
7. **Zielony główny przycisk** gryzie się z kierunkiem C (STYL.md: „bursztynowe akcenty zamiast zieleni tam, gdzie się da”).

Porównanie: WoW i Lost Ark mają w ustawieniach suwaki z liczbą i przełączniki/pola wyboru, listy rozwijane z ✓; Albion na telefonie daje segmenty dla 2–3 opcji. Margonem ma proste pola, ale zawsze widać wszystkie opcje. U nas jest „przycisk do wszystkiego”.

## Propozycja
- **P1 (M) Przełącznik** w miejsce `Toggle` i przycisku „Wł./Wył.”: rowek 58×28, mosiężna gałka, na włączonym bursztyn + „WŁ”. Cały wiersz 44 px klika.
- **P2 (M) Segmenty** dla 2–3 opcji (Jakość, Kamera, Liczby obrażeń), **lista** dla 4+ (szewron w osobnej komorze, lista tak wysoka jak opcje, wybrana z ✓ i paskiem bursztynu).
- **P3 (S) Suwak z liczbą**: rowek z kreskami co 10%, wypełnienie bursztynem, gałka z żarem, okienko wartości, znacznik środka (`Mid`); kolory z ról powierzchni. Głośność, czułość kamery, odczucie trafień.
- **P4 (M) Przyciski**: główny bursztynowy z mosiężnymi czopami, zwykły kamienny, niebezpieczny czerwony, tekstowy; wyłączony szary + 🔒 + linia powodu pod spodem; **przycisk z ceną** („Kup | 🪙 1 250”, brak = czerwona cena). Wysokość 40 PC / 52 telefon.
- **P5 (S) Pola**: tekst 40/52 px, pismo 20, licznik „8/20”, błąd = czerwona ramka + linia „⚠ …”; liczba „− n + Max”, „−” wygaszony na minimum.
- **P6 (S) Sekcja i drobne**: podsumowanie zwiniętej sekcji w tej samej linii po prawej (szeroko) albo pod tytułem (wąsko), plakietka „+3 pkt” na bursztynie; plakietki stanu (NOWE, GOTOWE, ZABLOKOWANE, ZAŁOŻONE, −20%, Wym. Lv, czas) jako jedna klasa; waluty jako monety/klejnot rysowane, nie znaki.
- Układ Ustawień na PC: dwie kolumny (Dźwięk + Grafika | Walka + zwinięte), stopka z kodem nagrody i „Gotowe”. Telefon: te same kontrolki, wiersze i nagłówki 44, bez stopki.
- Wariant B („rzeźbione w desce”): głośność jako 10 płomyków, klejnot zamiast przełącznika, wybór jako wycięte słowo z żarem, przyciski ze ściętymi rogami. Mniej „aplikacji”, bardziej „gra”, ale słabiej czytelne na telefonie.

## Co zostawić
- Zasadę jednego komponentu na typ, `Section.state` i zapis zwinięcia na koncie, `InfoTip` jako jeden dymek w warstwie Tooltip, `Details` z kluczem sesji.
- Pomiar napisu w przycisku (`TextMeasure`, bez „…”), lekkie zapadanie przy wciśnięciu, dźwięk kliku.
- `FoldRow` (sama nazwa, klik rozwija) i `ListRow` (48/64, pasek wybranego) – dostają tylko nowe kolory.

## Pytania do właściciela
1. Główny przycisk: bursztyn zamiast zieleni? **Rekomendacja: tak** (zmienia decyzję z 2026-12-09 „główny przycisk zielony”; kierunek C chce bursztynu, zielony zostaje dla „Gotowe ✓” w plakietkach).
2. Wariant A (kamienne płytki, suwak, przełącznik) czy B (rzeźbione, płomyki, klejnot)? **Rekomendacja: A** jako baza, z B wziąć ścięte rogi głównego przycisku i świecący klejnot przy „WŁ”.

## Wdrożenie
- Pliki: `Components/Toggle.luau` (przepisać na przełącznik), `Select.luau` (szewron, wysokość listy, hover, Disabled), `Slider.luau` (Surface, wartość, stany), `NumberInput.luau` (52/40, Max, blokady, dźwięk), `TextInput.luau` (pismo 20, licznik), `Button.luau` (odmiana „price”, `Reason`, ikona 🔒), nowy `Components/Segmented.luau`, `Screens/GameMenu.luau` (toggle/cycle/stepper → Toggle/Segmented/Select/Slider). `Data/UiPalette.luau` + `Theme` (rola bursztynu głównego przycisku); `Localization` (tylko nowe krótkie etykiety, np. „Z góry”).
- Wspólne: szewron jako jeden obrazek w atlasie UI (obrót 0/90/180) dla Section, FoldRow, Select, Details; 9-slice rowka i gałki (≤ 4 małe obrazy).
- Ryzyka: `uifit.spec` / `TextCaps` pilnują szerokości: segmenty muszą mieścić en (np. „Medium”); ustawienia wysyłają `SetSetting` przy każdym ruchu suwaka – wysyłać dopiero po puszczeniu (limit 2/s, DECYZJE W28).

## Poprawki po krytyku
- Ustawienia (PC, telefon, wariant B) stoją teraz w ramie okna z `hud/okno` (deski, mosiężne okucia, plakietka, ×, (?)); zbliżenie też w tej ramie, więc nity i okucia są duże i widoczne.
- Z wariantu B do A: przyciski to tablice ze ściętymi rogami 8 px w mosiężnej obwódce (cień i poświata idą po kształcie), nagłówek sekcji bez paska: romb + tytuł + linia (romb pełny = otwarta, pusty = zwinięta), przełącznik z klejnotem.
- Tekst min. 12 px (WŁ/WYŁ, nagłówki kolumn, licznik 8/20, powód blokady 13 px), plakietki 11 px pogrubione, przełącznik 64 px; „Wym. Lv 24” → „Poz. 24”.
- Bez emoji: kłódka, ostrzeżenie, zegar, ✓, głośnik, nuta, oko, kamera to jednobarwne SVG (`ikony.js`), ikony umiejętności to ryciny z `hud/okno/ryciny.js`.
- Nic nie nachodzi: rozwinięta lista ma własne miejsce nad wierszem Tekst, objaśnienia telefonu są na pasku nad oknem.
