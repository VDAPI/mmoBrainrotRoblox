# hud.minimapa: audyt R01 (prawy górny róg)

## Teraz
- Nad minimapą belka przypiętych ikon (`Logic/HudBar`): domyślnie 8 (plecak, umiejętności, questy, mapa, drużyna,
  gildia, Smoczy Sklep, ⚙), potem „⋯” z resztą. Co nie mieści się w 1. rzędzie, idzie do 2. rzędu na lewo od minimapy
  (`HudZones.luau:526`). Na warstwie 1920 to do 13 ikon + „⋯” na wierzchu.
- Każda ikona ma stałą plakietkę klawisza w rogu (`Components/IconButton.luau:125`) i czerwone „!” jako jedyny znak
  „coś jest” (`IconButton.luau:145–157`).
- Minimapa: tarcza 220 px w mosiężnej ramie + drugi pierścień w kolorze strefy PvP (`Minimap.luau:1038`, `1050–1061`),
  „N”, + / − po najechaniu (PC) w martwym pasie 44 px po lewej.
- Pod tarczą jeden podpis: obszar „Nazwa · 12–18” w kolorze pasma + ikona profilu, `TextScaled` do 11 px (`:918–946`).
- Belka prowadzenia „→ Cel · 84 m ×” (`NavBar.luau`), pod nią rząd „coś czeka” do 4 przycisków 44 px: list z liczbą,
  ☆ logowanie, ❖ przepustka, 🌙 wyniki Krwawego Księżyca (`WaitingRow.luau`).
- Zegara gry ani pory dnia na HUD nie ma (`Logic/DayCycle` jest, `ClockText` tylko w oknach).
- Telefon: minimapa ×0,6 (158 px) / ×0,5, obok ☰ 52 px, szuflada 3×3 (`PhoneHud.luau:194–195`, `HudBar.PHONE_SLOTS`).

## Problemy (od najważniejszego)
1. **Za dużo ikon tej samej wagi.** 8–13 ikon + „⋯”, wszystkie równe, z plakietkami klawiszy: róg wygląda jak pasek
   narzędzi strony www. WoW/Lost Ark: 6–8 małych ikon w jednej listwie, klawisz w dymku.
2. **⚙ „wędruje”.** Jest ostatnim przypiętym (`HudBar.luau:37`), więc zależnie od szerokości stoi na końcu 1. rzędu,
   w 2. rzędzie przy minimapie albo w „⋯” (`HudBar.rows`, `:180–205`). Ustawienia i wyjście muszą mieć stałe miejsce.
3. **„!” krzyczy wszędzie tak samo.** Czerwone „!” = nowa umiejętność, punkt statystyk, osiągnięcie, poczta. Do tego
   ☆ i ❖ pulsują bez końca co ~2 s (`LoginButton.luau:36`, `SeasonButton.luau:43`, Heartbeat). Brak różnicy „nowe” /
   „czeka” / „przepada”.
4. **Dwa pierścienie wokół mapy** (mosiądz + kolor strefy) dają pstrokatą ramę; kolor strefy nic nie mówi bez legendy.
5. **Brak zegara**, choć gra ma noc (nocne życie miasta, światło, wydarzenia). Gracz nie wie, ile do świtu.
6. **Drugi rząd ikon na lewo od minimapy** wchodzi w środek-górę ekranu (miejsce pasma wiadomości) i rozbija róg na dwie
   bryły.
7. Drobne: nazwa obszaru skaluje się do 11 px (nieczytelna); + / − marnują 44 px szerokości; komentarze w
   `HudMenu.luau` i `GameMenu.luau:2` wciąż mówią o ≡ i kafelkach (menu kafelków nie ma od 2026-12-09).

## Propozycja
- **P1 (M) Jedna żelazna belka:** domyślnie 6 przypiętych ikon 40 px + separator + ☰ + ⚙, ⚙ zawsze ostatni (stały,
  nieprzypinalny), ☰ zawsze przed nim. „⋯” → ☰. Klawisz tylko w dymku („Mapa świata M”) i w liście ☰. Drugi rząd
  tylko gdy gracz sam przypnie > 6 (zostaje jako opcja; zmienia domyślny układ z 2026-12-07, nie limit z 2026-12-09).
- **P2 (S) Ciche „nowe”:** bursztynowa iskra 9 px na ikonie (nowe w środku), bursztynowa liczba na ☰ (ile czeka pod
  spodem). Czerwień tylko gdy coś przepada (list wygasa, nagroda kończy sezon). Zamiast stałego pulsu: jeden błysk
  2 s przy przyjściu, potem spokojna obwódka.
- **P3 (M) Medalion minimapy:** jedna żelazna obręcz z podziałką i nitem „N”, bez kolorowego pierścienia; strefa jako
  mała tarcza na obręczy (zielona / bursztynowa / czerwona, dymek: „Strefa PvP”). + / − jako dwa nity na obręczy
  (najechanie), bez martwego pasa.
- **P4 (S) Zegar gry:** kapsuła na obręczy (lewy dół): ikona pory (świt / słońce / zmierzch / księżyc) + „21:40” z
  `DayCycle.clock`; dymek „Noc · do świtu 6 min”. Kliknięcie nic nie robi.
- **P5 (S) Tablica obszaru:** nazwa Merriweather 14 px stałej wielkości + osobny chip poziomów w kolorze pasma; długa
  nazwa ucina się „…”, pełna w dymku.
- **P6 (S) Rząd „czeka” jako medaliki 36 px** na łańcuszku pod belką prowadzenia; na telefonie znika w ☰ (liczba na ☰),
  list zostaje przy ataku jak dziś.
- Lista ☰: grupy (Postać / Społeczność / Rywalizacja / Nagrody), klawisz i pinezka w wierszu, iskra przy nowym.
- Wariant B „Astrolabium”: ikony na łuku wokół mapy, nad mapą łuk nieba z wędrującym księżycem, „czeka” jako kamienie
  w obręczy. Ładniejszy, ale trudniejszy w Roblox (pozycje po łuku, mniej miejsca na przypięte).

## Co zostawić
- Przypinanie prawym klikiem / przytrzymaniem i zapis na koncie (`hudBar`), wszystkie klawisze.
- Klik w mapę = mapa świata na graczu; jeden podpis pod mapą; chowanie pod oknem (`HudCover`).
- Rząd „czeka” jako jedno miejsce; belka prowadzenia z odległością i ×.

## Pytania do właściciela
1. Ile ikon domyślnie na wierzchu? **Rekomendacja: 6 + ☰ + ⚙** (więcej tylko gdy sam przypniesz).
2. Kierunek: makieta A (belka + medalion) czy B (astrolabium)? **Rekomendacja: A** teraz, łuk nieba z B jako późniejsza
   ozdoba zegara.

## Wdrożenie
- Pliki: `Logic/HudBar.luau` (⚙ i ☰ poza listą przypiętych, DEFAULT 6), `Logic/HudZones.luau` + `HudStack` (szerokość
  belki, medalion, zegar), `Screens/Hud/init.luau` (belka, ☰), `Components/IconButton.luau` (iskra / liczba / pilne
  zamiast „!”, klawisz do dymka), `Screens/Hud/Minimap.luau` (obręcz, tarcza, nity zoomu, tablica), nowy
  `Screens/Hud/GameClock.luau` (+ `DayCycle`), `WaitingRow`, `LoginButton`, `SeasonButton` (błysk zamiast pulsu),
  `MenuAttention` (rodzaj znaku: nowe / czeka / pilne), Locale (pora dnia, dymki).
- Wspólne: obręcz i nity jako 9-slice w atlasie HUD (`hud.ikony`), znak „iskra/liczba” dla wszystkich IconButton.
- Ryzyka: testy `hudbar.spec`, `hudzones.spec`, `hudlayout.spec` liczą szerokości i rzędy; zapisane paski z „menu”
  (LEGACY) trzeba odfiltrować; zegar = kolejny Heartbeat (wystarczy co 10 s); telefon 667×375 ma mało miejsca na kapsułę.

## Poprawki po krytyku
- Wnętrze mapy: nowy `teren.svg` (nocna mapa: 2–3 tony łupku, ziarno, poziomice, las z koronami, rzeka z mostem, drogi
  z obrysem, osada z budynkami w bursztynie i poświatą latarni, winieta przy ramie); ten sam plik na PC, telefonie i w B.
- Ikony belki, ☰ (drawer), zębatki (menu), „czeka” (mail, login, season) i listy ☰ z `ikony/svg/A`; zero emoji.
- Róg krótszy: „czeka” przeniesione na obręcz mapy (lewy dół), zegar na lewo od mapy z dala od pierścienia; róg kończy
  się na ~334 px (było ~385). W B zębatka 16 px nad wstęgą.
- Tekst ≥ 12 px na PC (chip poziomów, liczniki, N), ≥ 11 px na telefonie; belka i prowadzenie jako kute żelazo z nitami.
