# hud.komunikaty: audyt R01 (2026-12-15)

## Teraz
- Jedna kolejka na wszystko (`UI/Notify` + `Logic/NoticeQueue`): 12 klas z drabiną ważności, ×N, odstęp błędów,
  czekanie w walce, pauza na ekranie śmierci. Logika jest dobra i dojrzała.
- Miejsca: pas pod ramką celu (alarm, baner, 2 toasty, zaproszenie), karta w prawym dolnym rogu (318 px), dymek NPC
  na lewej krawędzi pod drużyną, telefon: 1 linia + 1 panel w strefie M (`TopBand.slots`, `HudZones.messageZone`).
- Czasy: toast 3,5 s, błąd 4,5 s, baner 5 s, mityk 8 s, boss świata 15 s, karta 8 s, legenda 20 s.
- Głośność: 168 wywołań `Toast.push` w 73 plikach, 13 `Notify.push/alert`, 3 `Announcement.push`.

## Problemy (od najważniejszego)
1. **Poziom w górę to zwykły toast.** `EffectsController.luau:314` toast „Poziom {level}! +{stat} pkt statystyk”
   (5 s), a zaraz po nim do 2 kolejnych toastów (`:275`, `:279`: punkty ścieżki i umiejętności). Najważniejsza
   chwila gry wygląda jak „Za mało many”, a trzeci toast czeka, bo naraz są 2 (`NoticeQueue.CAPACITY`).
2. **Wszystko wygląda tak samo.** Toast, baner obszaru, strefy i ogłoszenie to ta sama płytka `Iron.Sunken` z tekstem
   (`AreaBanner.luau:32`, `ZoneBanner.luau:44`, `Announcement.luau:94`); rodzaj toastu to tylko kolor obwódki
   (`Toast.luau` ACCENT), bez ikony: daltonista nie odróżni błędu od sukcesu. Hierarchia jest w kodzie, nie na ekranie.
3. **Legenda nie robi „wow”.** Karta w rogu tej samej ramki co karta walki (`HudZones.CARDS` 152 px), odsłonięcie
   tylko z „Szczegóły” (DESIGN §5.5, pytanie UI 10). Oko jest na środku, róg jest 600 px dalej.
4. **Dwa banery przy wejściu.** Strefa (3,5 s) i obszar (3 s) idą jeden po drugim przez 1 miejsce banera: 6,5 s
   napisów; obszar powtarza podpis minimapy (komentarz `AreaBanner.luau:4–6`).
5. **Toasty stoją tam, gdzie walka.** Pas pod ramką celu to środek góry, czyli w polu widzenia w walce; sygnał walki
   jest zgadywany z utraty HP i ataku (`Notify.luau:78`, `HOLD_ALL`), więc część toastów i tak wpada w walkę.
6. **Osiągnięcie jest ciężkie:** 440×104 z liniami nagród, zabiera miejsce banera i czeka na zamknięcie okna.
7. Teksty z nawiasem: „+{n} pkt umiejętności (w każdej puli broni)” (pl.luau:10173) łamie §3 (reszta pod (i)).

## Propozycja
- **P1 (M) Cztery głośności** jako cztery wyglądy (zblizenie.png): KRZYK (poziom, alarm, boss świata, błysk legendy)
  = medal/wstęga, światło, środek góry, max 1; GŁOS (obszar, osiągnięcie, ogłoszenia) = napis filmowy lub wstęga pod
  pasmem celu; MOWA (toasty, zaproszenia) = pigułka z ikoną ✓ ! ✕ i; SZEPT (dymek NPC, karty, łup) = krawędzie.
- **P2 (M) Fanfara poziomu:** jeden komunikat zamiast 3 toastów: medal z liczbą, promienie, wstęga „Poziom w górę!”,
  3 żetony nagród (czerwona kropka = do wydania). 2,5 s + 1 s wygaszania, klasa nad banerem, nie czeka w walce
  (jest krótka). Telefon: linia M z medalem.
- **P3 (S) Legenda:** złoty (mityk: czerwony) błysk krawędzi ekranu 0,6 s + karta z poświatą i ruchomym połyskiem;
  przyciski „Odsłoń ▸” i „Załóż” od razu na karcie. Okno nadal nie otwiera się samo (decyzja UI 10 zostaje).
- **P4 (S) Jeden baner wejścia:** nazwa obszaru jako napis bez pudełka (Fondamento, linie złota), pod nią „Lv 34–39”
  i żeton strefy (bezpiecznie / PvP za zgodą / PvP). Strefa bez zmiany obszaru: sam żeton.
- **P5 (M) Łup do szeptu:** „+N przedmiot / złoto” nie jako toast, tylko cicha kronika 2 linii nad kartą w rogu
  (kolor rzadkości, ×N, 3 s). Zwalnia toasty na zdarzenia.
- **P6 (S) Osiągnięcie jako wstęga 420×72:** medal, nazwa, punkty; nagrody pod kliknięciem w oknie osiągnięć.

## Co zostawić
- Całą kolejkę, drabinę ważności, ×N, czekanie w walce, pauzę śmierci, limity naraz (2 toasty PC, 1 linia telefon).
- Miejsca stref (pas pod celem, karta w rogu, dymek po lewej) i zasadę „nic na pasku tytułu okna”.
- Zaproszenia z paskiem czasu i ✓ × (dobre, tylko nowa skórka); karta legendy jako jedyna droga do odsłonięcia.

## Pytania do właściciela
1. Fanfara poziomu: medal na środku (makieta_pc) czy pas światła przez cały ekran (wariant_b)? **Rekomendacja:
   medal**: mniejszy, nie zasłania walki, działa na telefonie jako linia.
2. Łup (+przedmiot, +złoto) przenieść z toastów do cichej kroniki w rogu? **Rekomendacja: tak** (mniej toastów
   o ~połowę przy farmie).

## Wdrożenie
- Pliki: `Components/Toast.luau` (pigułka + ikona rodzaju), `Announcement.luau` (wstęga), `Hud/AreaBanner.luau` +
  `ZoneBanner.luau` (jeden baner), `Hud/AchievementToast.luau`, `Screens/LegendReveal.luau` (karta, `summary`),
  nowy `Hud/LevelUpBanner.luau` + `EffectsController.luau:314–315` (jedno push zamiast trzech),
  `Logic/NoticeQueue` (klasa/ton `levelUp`, czasy), `Logic/TopBand.BANNERS` (wysokości), loot: `LootComfortController`.
- Wspólne: ikona rodzaju i wstęga przydadzą się `hud.modal`/`hud.okno`; promienie i błysk to ImageLabel z atlasu
  (2 obrazy 256 px), nie Frame'y.
- Ryzyka: (1) wysokości w `TopBand`/`HudZones` i specy Lune (`hudzones`, `noticequeue`) trzeba przeliczyć przy
  nowym rozmiarze fanfary; (2) napis filmowy bez tła musi być czytelny na jasnym śniegu: obrys + cień, sprawdzić na
  mapach zimowych.

## Poprawki po krytyku
- PC: medal poziomu 120 → 96 px, promienie 40% krycia i węższe; toast tuż pod banerem (bez przerwy); objaśnienia nie zasłaniają fanfary.
- Telefon: poziom i legenda już nie razem; poziom = linia M 44 px, legenda czeka jako język przy prawej krawędzi (przycisk się nie łamie).
- Zero kolorowych emoji: menu z `ikony/svg/A`, umiejętności/przedmioty/boss/NPC jako rycinowe symbole SVG (`ik/`), medalion 28 px we wstęgach, zaproszeniu i kartach.
- Rodzina: ramka postaci = medalion `hud.postac` (kopia `pf.css`/`pf.js`), płytki z kutego żelaza (klasa `.iron`: profil 2 px, jasna górna krawędź, nity).
- Tekst min. 12 px (podpisy, klawisze na plakietkach, liczby na paskach, żetony nagród); wariant_b: pas poziomu skrócony (190 px od krawędzi), nie dotyka minimapy ani kart.
