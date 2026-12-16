# hud.ikony · audyt R01 (grafik 2D)

## Teraz
- Pasek nad minimapą i menu gry biorą obraz z atlasu `ui_hud_01` (43 białe sylwetki, `UiArt.STYLE.hud.tint = true`,
  `Logic/UiArt.luau:91`), barwione jednym kolorem glifu. Bez obrazu zostaje glif (`Components/ArtIcon.luau`).
- Sylwetki są dość szczegółowe (rycerz, smok, zakapturzone postacie). W 32–44 px zlewają się w plamę, a jeden kolor nie
  daje akcentu ani światła.
- Wcale nie mają obrazu: Auto (`Hud/AutoGroup.luau:98`, glif ⚙), przynęta (`LureButton.luau:32`, ◎), Auto‑polowanie
  (`AutoGrindButton.luau:32`, ⚔), wierzchowiec (`MountButton.luau:34`, 🐎), nagroda logowania (`LoginButton.luau:60`, ☆;
  kafel `ScreenController.luau:154`), emotki ✋ (:133), nowości ✽ (:161), „⋯” (`Hud/init.luau:605`) i szuflada ≡
  (`Hud/init.luau:1143`).
- Znak „!” to tekst na czerwonym kółku (`Hud/init.luau:706`), a licznik poczty to osobny rysunek. Nie ma wspólnego
  znaku stanu „nowe / czeka / zablokowane / uwaga / info”.

## Problemy (od najgorszego)
1. **Ten sam znak dla różnych rzeczy**: ⚙ = Auto i Ustawienia (`AutoGroup:98`, `ScreenController:220`); ◎ = mapa
   i przynęta (`:214`, `LureButton:32`); ⚔ = arena, PvP i Auto‑polowanie (`:102`, `PvpToggle:132`, `AutoGrindButton:32`);
   ❖ = umiejętności, przepustka i toast osiągnięcia (`:208`, `:142`, `AchievementToast:141`); ★ = osiągnięcia i VIP (`:113`, `:160`).
   W atlasie arena i PvP to te same skrzyżowane miecze (komórki 17 i 37).
2. Przyciski akcji HUD (Auto, przynęta, koń, Auto‑polowanie) nie mają obrazu. Właśnie ich gracz szuka kciukiem.
3. Atlas jest jednokolorowy (tint), więc nie da się zrobić bursztynowego akcentu „gotowe/aktywne” jak w WoW czy Lost Ark.
   Każda ikona ma kolor glifu, a nie kolor rodziny.
4. Sylwetki mają za dużo detalu na 32 px (party = 3 kaptury, premium = głowa smoka). Gust: „jeden gruby symbol, mocny kontur”.
5. Komórka 5 atlasu (hełm rycerza) jest bez klucza, a `menu_menu` to zębatka, choć „menu” znaczy dziś „ustawienia”.

## Propozycja
- **P1 (M)** Nowa rodzina 30 ikon w stylu A „grawerowany metal”: jasny symbol z konturem 5/64, bursztyn tylko na jednym
  elemencie, światło z góry‑lewej, kształt widać w 32 px. Każda rzecz ma inny obrys (koło, sztandar, łuk, róg, strzałka).
- **P2 (S)** Żeton (żelazna płytka z bursztynowym rantem i nitami) rysuje przycisk, nie atlas. Ikona leży na
  przezroczystym tle, więc pasuje do każdej rodziny A/B/C. Stan aktywny = bursztynowa poświata rantu, nieaktywny = szarość.
- **P3 (S)** Wspólne znaki stanu jako obrazy w rogu (46% ikony): „Nowe” (bursztynowe !), „Czeka” (klepsydra),
  „Zablokowane” (kłódka + „poz. 20”), „Ostrzeżenie”, „Info”. Liczba (poczta 2) zostaje czerwonym kółkiem.
- **P4 (M)** Nowy atlas `ui_hudicons_01` (kolorowy, `tint = false`): 30 × 128 px, mieści się w jednym 1024².
  Stary `ui_hud_01` zostaje dla slotów ekwipunku i kategorii osiągnięć.
- **P5 (S)** Każda rzecz dostaje własny znak: Auto i Auto‑polowanie = strzałki w kółko (to jedna grupa), ustawienia =
  zębatka, przynęta = róg, mapa = złożona mapa, arena = amfiteatr, PvP = skrzyżowane miecze, przepustka = bilet z
  gwiazdą, nagroda dnia = skrzynia, menu telefonu = trzy sztaby z nitami.
- **P6 (S)** Wariant B „ilustrowany” (każda rzecz ma własny kolor) do kafli menu gry w drewnianym oknie, jeśli właściciel
  zechce więcej koloru. Kształty są te same, więc wybór dotyczy tylko palety.

## Co zostawić
- Mechanizm `ArtIcon`: obraz, a bez niego glif. Hotkey w rogu, przypinanie prawym klawiszem, „⋯” z listą.
- Klucze `hud/menu_<id>` (nowa rodzina używa tych samych id), kolejność `HudBar.DEFAULT`.

## Pytania do właściciela
1. Styl A (metal, spójny z żelaznym HUD) czy B (kolorowe)? **Rekomendacja: A na HUD, B może w kaflach okna menu.**
2. Przynęta jako róg myśliwski (wabi potwory) czy płaszcz (bo to „Płaszcz przynęty”)? **Rekomendacja: róg**, bo płaszcz
   myli się z garderobą.

## Wdrożenie
- Pliki: `tools/icons/import_ui.py` (nowy atlas z `art/zespol/hud/ikony/svg/A`, render SVG → PNG 128),
  `Data/UiArt` i `Data/UiArtSheets` (generowane), `Logic/UiArt.luau` (STYLE `hudicons = {tint=false}`, klucze
  `auto`, `lure`, `drawer`, `more`, `login`, `jump`, `target`, `st_*`, `character`), `Components/IconButton.luau`
  (rant aktywny, znak stanu jako obraz), `Hud/AutoGroup`, `LureButton`, `LureTouchButton`, `AutoGrindButton`,
  `MountButton`, `LoginButton`, `Hud/init.luau` (⋯, ≡, „!”).
- Wspólne: `IconButton` + `ArtIcon` (wszystkie przyciski HUD), atlas 1024².
- Ryzyka: (1) obraz z `tint=false` ignoruje kolor glifu, więc trzeba sprawdzić przyciski, które dziś barwią ikonę
  stanem (szary = zablokowany). Rozwiązanie: `ImageColor` dla stanu wyłączonego. (2) Ikony trzeba wgrać przez Bulk
  Import właściciela, a do tego czasu zostaje glif.

## Poprawki po krytyku
- Akcent grupy w stylu A: okna bursztyn, społeczność stal, akcje czerwień; plecak skóra, postać stal, nagroda brąz,
  więc w 32 px nie mają już jednej wagi. PvP przerysowane: tarcza na skrzyżowanych mieczach (Atak = jeden miecz).
- PC: klawisz na ciemnej plakietce 16 px z tekstem 12 px, licznik poczty/czatu 18 px; ramka postaci = medalion z
  `hud/postac`, płyty z kutego żelaza (`.iron` w `ikony.css`), pasek umiejętności bez emoji (symbole `sk_*`).
- Telefon: szuflada ☰ od prawej krawędzi pod przyciskiem, sprint/koń/przynęta w łuku nad joystickiem, środek wolny.
- wariant_b: dolny pasek 4 grupy, nic się nie ucina. Nowe: `settings.svg`, `chat.svg`, `sk_*` (10), `it_*` (8),
  arkusz `symbole.png`. `menu.svg` zostaje jako ta sama zębatka (stara nazwa, nie usuwać).

## Poprawki po krytyku (przegląd 2)
- Telefon przebudowany na układ `hud/telefon` (Atak w rogu, 2 łuki, Koń/Przynęta/☰ w górnym rzędzie, joystick w lewym
  dole, kontrola kolizji `tel.js`: OK). Szuflada ☰ ma 2 rzędy (x 274–530, y 62–174) na lewo od łuków, nic nie zasłania.
- Poczta: mały żeton pod minimapą przy prawej krawędzi, poza łukiem (≥ 8 px odstępu, sprawdzone jako „ściana”).
- PC: pasek umiejętności w pełnym kryciu, cyfry 1–0 na ciemnych plakietkach jak w pasku menu.
- `sk_curse` przerysowana: ciemniejszy fiolet, kanciaste oczodoły, rycinowa kreska na czaszce (jak Trucizna). Zmieniły
  się tylko pliki `svg/*/sk_curse.svg`; nazwy bez zmian.
