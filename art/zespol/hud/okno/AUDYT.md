# hud.okno: rama każdego okna (R01, audyt)

## Teraz
- Jedna rama dla ~47 okien (`WindowManager.Register`) i modali: `Components/Window` + `UI/Wood` (deski, ćwieki,
  tabliczka tytułu, czerwony ×), treść na ciemnobrązowej desce (`UiPalette.paper`).
- Nagłówek 52 (telefon 44), tytuł na środku na tabliczce, × 44×44 w prawym rogu; Esc zamyka; jedno okno główne naraz.
- Zakładki u góry (`Tabs`: 44, równe szerokości, przewijane z ‹ ›) i z boku (`SideTabs`, 170 szer.), kamienne.
- Stopka przypięta (52) na jednej desce, przyciski na środku; główny zielony (`paper.accent #3E7B2C`).
- Okna NPC jeden rozmiar 1080×700 i środek ekranu, usługa + plecak w parze (`WindowFrame.pair`), na dotyku
  pełny ekran pod paskiem Robloxa, przełącznik „Plecak” / „‹ usługa” w nagłówku.
- Ruch: otwarcie 93%→100% + 16 px w górę (sprężyna), zamknięcie 0,12 s (`UI/Motion`). Działa dobrze.

## Problemy (od najważniejszych)
1. **Drewna prawie nie widać.** Słoje i szwy desek liczą się od wysokości CAŁEGO okna (`Wood.luau:33-55`, szwy co
   12–18%: `Wood.luau:97`), a drewno widać tylko w nagłówku i pasku 8 px dookoła (`Wood.INSET = 8`, `Wood.luau:77`).
   Na 700 px okna pierwszy szew wypada pod nagłówkiem: rama czyta się jak brązowy gradient, nie deski.
2. **Mało „drogiej gry”.** Narożniki to 4 ćwieki 8 px w szarym gradiencie (`Wood.luau:80,140`), tabliczka ma szarą
   krawędź (`UiPalette wood.plaqueEdge #BEB6A9`), brak okuć, nitów, faktury. WoW/Lost Ark mają ciężkie okucia narożne.
3. **Kolory poza stylem C.** Deska ciepło-brązowa, przycisk główny zielony (`UiPalette.luau:60`), drewno #6E4828
   jasne i ciepłe; STYL.md: ciemniejsze, chłodniejsze drewno, bursztyn zamiast zieleni.
4. **„‹ Kowal” stoi tuż obok ×** (`Window.luau:423-446`: jedna lista wyrównana do prawej). Wstecz i zamknij obok
   siebie = pomyłki kciukiem; wszędzie indziej „wstecz” jest po lewej.
5. **Brak (?) pomocy w ramie.** Okna tłumaczą się tekstem w treści albo wcale; zasada „mało tekstu, szczegóły pod (i)”
   nie ma miejsca w ramie (`Window.Props` bez pomocy).
6. **~25 różnych rozmiarów** (`grep size = Vector2.new` w `src/client`: 520×460 … 1240×720), okna „pływają”
   wielkością przy przełączaniu (to samo, co właściciel zgłosił 2026-12-07 dla NPC).
7. **Telefon: zakładki u góry zjadają 44 z ~280 px treści** (`WindowFrame.luau:27`); plecak/ustawienia na 390 px wys.
   mają 2–3 rzędy.
8. Drobne: suwak przewijania 6 px w kolorze tekstu (`Window.luau:232`) ginie na desce; martwa linia `Rule`
   z przezroczystością 1 (`Window.luau:259-267`).

## Propozycja
- **P1 (M) Rama „ciemny dąb z mosiądzem”:** stojaki ze słojami pionowymi + oczepy ze słojami poziomymi, mosiężne
  okucia w 4 narożnikach, nity w połowie boków, jeden obraz 9-slice (atlas, `SliceCenter`) zamiast gradientu.
  Kolory: drewno #3E2C1F/#57402C/#24180F, mosiądz #F3D9A0→#B98A4A→#4E3416.
- **P2 (S) Plakietka-wstęga:** granatowa tabliczka w mosiężnej wstędze ze ściętymi końcami, 2 bursztynowe oczka,
  listwa mosiężna przez nagłówek. Tytuł 22 znaki jak dziś (TextMeasure zostaje).
- **P3 (S) Stałe miejsca w nagłówku:** × zawsze prawy róg (czerwony w mosiężnym pierścieniu); lewy róg: „◀ usługa”
  na dotyku albo (?) pomoc (nowe pole `Help` w `Window.Props` → `InfoTip`, 1–3 zdania, limit (i) 240).
- **P4 (S) Bursztyn zamiast zieleni** (zmienia decyzję z 2026-12-09: „główny przycisk zielony”): przycisk główny
  bursztynowy z mosiężnym rantem, deska granatowa (`paper.surface` → kit `--board`), zakładka wybrana z bursztynową
  górną krawędzią i licznikiem.
- **P5 (M) Trzy rozmiary:** Małe 520×460, Średnie 860×640, Duże 1080×700 (`WindowFrame.SIZES`, test w
  `uiframe.spec`). Treść się przewija, rama nie zmienia rozmiaru.
- **P6 (M) Telefon:** zakładki boczne jako kolumna ikon 56 px (cel 44), rama 7 px, mosiężny suwak, cień „jest
  więcej” na dole tablicy.
- Wariant B „Portal z belki” (do wyboru): belka szersza niż okno z profilowanymi końcami i żelaznymi opaskami,
  tytuł wypalony w drewnie, zakładki jako zawieszone szyldy, kamienny próg pod przyciski. Mocniej „miasto”, ale
  trudniejszy 9-slice (belka wystaje) i mniej miejsca na treść.

## Co zostawić
Ruch otwarcia/zamknięcia, `WindowFrame` (prostokąty, `clampDrag`, para NPC+plecak, `npcPlace`), jeden rozmiar NPC,
`tabFit` (zakładki zmniejszają się, potem przewijają), stopka przypięta, × 44 / 52 na telefonie, Esc.

## Pytania do właściciela
1. Rama A (dąb z mosiądzem, makieta_pc) czy B (portal z belki)? **Rekomendacja: A** dla wszystkich okien, B tylko
   dla okien NPC z budynków (kuźnia, karczma) jako wyróżnik.
2. Przycisk główny bursztynowy zamiast zielonego (zmiana decyzji z 2026-12-09)? **Rekomendacja: tak**, zgodnie ze stylem C.

## Wdrożenie
- Pliki: `UI/Wood.luau` (9-slice ramy, okucia, plakietka), `Components/Window.luau` (lewy slot: Help/HeaderAction,
  suwak, usunąć `Rule`), `Tabs.luau`/`SideTabs.luau` (kolumna ikon na telefonie), `Data/UiPalette.luau`
  (wood, stone, paper.accent), `Logic/WindowFrame.luau` (SIZES), rejestracje okien (rozmiar → klasa).
- Wspólne: `Modal` dziedziczy ramę; `InfoTip` dla (?); atlas UI (hud.ikony) dostaje ramę 9-slice + okucie (2 obrazy).
- Ryzyka: obrazy trzeba wgrać (folder `do_wgrania`), 9-slice skaluje się z `Scale` (sprawdzić ostrość na telefonie);
  zmiana rozmiarów 25 okien rusza ich układ (testy `uiframe.spec`, układ treści); kontrast tekstu na granatowej
  desce przelicza `tests/uipalette.spec`.

## Poprawki po krytyku
- Rama to teraz prawdziwe deski: `deski_h.svg` (4 deski po 24 px, szpary 2 px, słoje, sęki, styki z gwoździami) i `deska_v.svg` (stojaki), ton cieplejszy; mosiężne okucia, nity i mosiężna listwa wokół tablicy.
- Wnętrze: nocne płótno (szum ~3,5 %, splot), cień 8 px od ramy; nagłówki sekcji grawerowane z mosiężną linią, wiersze z rycinowymi medalionami zamiast płaskich kart. Pusta prawa kolumna w dzienniku wypełniona blokiem „Zleceniodawca” (kto, gdzie, odległość).
- Ikony: zero emoji. `ryciny.js` = 30 rycinowych symboli (kremowe lub w kolorze żywiołu, ciemny kontur), ikony menu z `ikony/svg/A`; ikona zajmuje ~70 % slotu.
- Tekst min. 12 px (liczniki, ilości na ciemnej plakietce z obrysem, podpisy, mini okna w zbliżeniu); na telefonie złoto i „23/40” na plakietkach 13 px.
- Dymek (?) w zbliżeniu otwiera się w wolnym miejscu pod zakładkami, tytuł i lista widoczne; objaśnienia telefonu przeniesione nad okno (pasek Robloxa).
