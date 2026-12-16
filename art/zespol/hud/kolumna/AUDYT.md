# hud.kolumna: kolumna paneli (Cele, Minutniki, wydarzenia), audyt R01

## Teraz
- PC: prawa kolumna pod minimapą, od y 356 do podłogi nad rogiem (PvP, poczta), czyli ok. 530 px wirtualnych.
  Na 1280×720 to ok. 355 px ekranu i 200 px szerokości (`HudStack.RIGHT_TOP`, `HudStack.luau:92`).
- Kolejność z góry: arena, boss świata, wydarzenie, Krwawy Księżyc, turniej, (Elity II na dotyku), Minutniki, Cele
  (`HudStack.ORDER`, `:61–73`).
- Każdy panel ma nagłówek `PanelHeader` (strzałka, nazwa, jedna wartość po zwinięciu, „i”). Zwinięcie jest
  zapisane na koncie (`Data/Folds/Hud.luau`: PC otwarte, telefon zwinięte).
- Brak miejsca: Cele kurczą się do nagłówka i 2 linii, potem panele zwijają się od dołu, potem chowają za „+N”.
- Cele: questy od najwyższego poziomu, śledzony ma →, grupy Questy / Zlecenia łowieckie / Osiągnięcia się zwijają.
  Minutniki (od 2026-12-10) to osobny panel: zlecenia dnia i tygodnia, Elity II.
- Każdy panel ma zawsze widoczny uchwyt „≡” na zakładce z boku i „↘” w rogu (`HudDrag.luau:306, 325`).
- Telefon: lewy stos z liniami po 52 px. Na 844×390 mieści się **jedna** linia, a chip „+N” stoi obok niej
  (`tests/phonehud.spec.luau:133`).

## Problemy (od najważniejszego)
1. **Kolumna to 4–6 osobnych pudełek o różnych szerokościach**: Cele 300, panele 280, Elity 240
   (`HudStack.luau:112–115`). Lewa krawędź jest poszarpana. Każdy panel ma też własny kolor ramki
   (`WorldBossPanel.luau:318`). Razem wygląda to jak stos okienek, a nie jedna część HUD.
2. **Szum uchwytów**: przy 4 panelach widać 8 znaków „≡” i „↘”, cały czas, choć gracz przesuwa panel raz na kilka
   tygodni. Zakładki „≡” wystają w stronę środka ekranu.
3. **Telefon ma 1 linię**: boss, wydarzenie, Cele i Minutniki walczą o nią. Reszta to „+N” z samą liczbą, więc gracz
   nie wie, co jest schowane (`StackChip.luau:66`). Żadna reguła nie wybiera, co ma być na tej jednej linii.
4. **Ikony to emoji w tekście tytułu** („🌙 Krwawy Księżyc”, „⚜ Turniej”, „👑”; `BloodMoonPanel.luau:197`,
   `TourneyPanel.luau:127`). Każda ma inny styl i nie pasuje do żelaznego HUD. Rodzaju panelu nie da się poznać
   w zwiniętej linii.
5. **Trzy poziomy zwijania w Celach**: panel „Cele”, potem grupa „Questy”, potem wpis. UI-ZASADY §4 mówią „jeden
   poziom zwijania”. Nagłówek grupy „Questy” pod nagłówkiem „Cele” to podwójny tytuł.
6. **Minutniki stoją nad Celami** (`HudStack.luau:72`). Gdy brakuje miejsca, Cele (główna rzecz gracza) kurczą się
   pierwsze, a minutniki zostają otwarte, choć mówią tylko „ile jeszcze”.
7. Chip „+N” (72×32) to goły napis „+2”. Lista otwiera się na lewo od niego, w głąb świata.

Porównanie: WoW (Objective Tracker) to jedna kolumna bez ramek z jednym nagłówkiem, a wydarzenia są jej sekcjami.
Lost Ark pokazuje wydarzenia jako ikony z licznikiem przy minimapie. Albion na telefonie ma jedną linię celu.
Margonem ma mało i blisko. Nasza kolumna działa (nic na siebie nie wchodzi), ale nie wygląda jak jedna rzecz.

## Propozycja
- **P1 (M) Jedna kolumna, jedna listwa.** Wszystkie panele mają jedną szerokość (320 PC, dziś 280–300) i odstęp 6, a wiszą na żelaznej
  listwie z nitami przy krawędzi ekranu (w rodzinie C: świetlna nić). Ramka jest wspólna (żelazo), a rodzaj panelu
  pokazuje pasek 3 px z lewej i medalion.
- **P2 (S) Medalion rodzaju zamiast emoji**: boss (korona, czerwień), wydarzenie (miecze, bursztyn), Krwawy Księżyc
  (sierp, karmin), turniej (puchar, błękit), Minutniki (klepsydra, stal), Cele (zwój, złoto). Jeden atlas 6 ikon
  128 px. Nazwa w nagłówku bez glifu.
- **P3 (S) Uchwyty tylko na żądanie**: „≡” i narożnik widać po najechaniu na nagłówek (PC) albo w trybie „Układ HUD”
  z menu (dotyk). Przesuwanie działa jak teraz.
- **P4 (S) Minutniki pod Celami** (zmienia decyzję z 2026-12-10 tylko w miejscu: „nad tropicielem”). Zwijają się
  pierwsze, do linii „2/3 · 0:52”. W Minutnikach mały pierścień czasu zamiast samego tekstu.
- **P5 (M) Cele: jeden poziom.** Bez nagłówka grupy „Questy”. Wpisy questów są od razu pod „Cele”, sortowane od
  najwyższego poziomu, z plakietką „Lv 38”. Śledzony wpis świeci bursztynem i ma →. Inne grupy (Zlecenia,
  Osiągnięcia) to cienki podpis „ZLECENIA 1” i zwinięcie w nagłówku panelu.
- **P6 (M) „+N” z medalionami.** Na PC chip pokazuje medaliony schowanych paneli i „+2”. Na telefonie jedyna linia
  pokazuje to, co najpilniejsze (boss świata > wydarzenie > Krwawy Księżyc > śledzony quest > minutnik, który się
  skończył), a chip „+3” ma medaliony reszty.
- Wariant B (`wariant_b.png`) to pionowy rząd medalionów z pierścieniem postępu i jedna otwarta karta naraz.
  Kolumna ma wtedy stałą wysokość i „+N” nie jest potrzebne, ale każdy odczyt to jedno kliknięcie więcej.

## Co zostawić
- Logikę `HudStack.place` (najpierw kurczy, potem zwija, potem chowa; nic za podłogą) i jej testy.
- `PanelHeader`: jedna linia, wartość tylko po zwinięciu, cała linia jest przyciskiem, stan na koncie.
- Przesuwanie i skalę paneli (`HudLayout`) oraz chowanie pod oknem (`HudCover`).
- Rozdział Cele / Minutniki (2026-12-10) i sort od najwyższego poziomu.

## Pytania do właściciela
1. Kolumna z paneli na listwie (makieta) czy rząd medalionów z jedną kartą (wariant B)? **Rekomendacja: makieta**,
   bo wszystko widać bez klikania. Medaliony warto wziąć na telefon.
2. Minutniki pod Celami, żeby zwijały się pierwsze? **Rekomendacja: tak.**

## Wdrożenie (R02+)
- Pliki: `Logic/HudStack.luau` (jedna szerokość `PANEL_PC = TRACKER = 320`, ORDER: „timers” za „questTracker”,
  priorytet linii telefonu), `Hud/PanelHeader.luau` (medalion `Icon`, pasek rodzaju, bez glifów w tytułach),
  `UI/HudDrag.luau` (uchwyty widoczne na hover i w trybie układu), `Hud/StackChip.luau` (medaliony), `Hud/QuestTracker.luau`
  (bez grupy „Questy”, plakietka Lv, wiersz śledzony), `Hud/TimerPanel.luau` (pierścień), panele wydarzeń (tytuł
  bez emoji, `Kind`), nowa ramka kolumny z listwą (`Hud/init` albo `UI/HudSlots`).
- Komponenty wspólne: `PanelHeader` z medalionem i `KindStrip`, atlas 6 medalionów (dla `hud.ikony`), listwa kolumny.
- Ryzyka: (1) testy `hudlayout.spec` i `phonehud.spec` liczą szerokości i kolejność, więc trzeba je zmienić razem
  z kodem. (2) Tryb „Układ HUD” na dotyku to nowe wejście w menu: bez niego gracz z telefonu nie znajdzie uchwytów.

## Poprawki po krytyku
- Tekst min. 12 px (PC) i 11 px (telefon): nagłówki 13,5, wartości 13, wiersze 13 px przy wysokości 22 px; „ZLECENIA 1”,
  plakietka Lv, liczba na pasku bossa i podpis podłogi 12 px; podpisy medalionów w wariancie B 12,5 px pogrubione na plakietce.
- Płytki to kute żelazo (profil 2 px z jasną krawędzią górną, nity w rogach, pasek rodzaju 5 px), medalion rodzaju ma żelazną obręcz.
- Ramka postaci w makietach to medalion z `hud.postac` (kopia CSS/JS w `pk/`), menu z ikon `ikony/svg/A`, umiejętności jako ryciny SVG; zero emoji.
- Telefon: „+3” to osobny kafel 44×44 z medalionami, odstęp 6 px od linii bossa; podpis strefy gałki 11 px na plakietce.
- Boss: faza w pasku („64% · faza 2/3”), udział i czas w jednym wierszu; kolumna 232 px; objaśnienia rozsunięte (odstęp ≥ 12 px).
