# R01 · cele: tracker HUD „Cele” i panel „Minutniki” (projektant-ui)

## Jak jest teraz

- Tracker `Hud/QuestTracker.luau` (1284 linie), szerokość 300 (PC, `:84`), na telefonie `PhoneHud.TRACKER_WIDTH` = 260−44−6 = **210** (`PhoneHud.luau:111-112`). Rośnie do podłogi prawej kolumny, lista przewija się w środku (`HudStack.trackerBody`, `QuestTracker.luau:988`).
- Grupy: Questy (fabuła + do **5** pobocznych, potem „+N w Questach”, `:97,:925`), Zlecenia łowieckie (do **3**, `Config.luau:607`), Osiągnięcia (do **3**, telefon **1**, `Config.luau:1158`). Domyślnie zwinięte: zlecenia, osiągnięcia (`TrackerFold.luau:16`). Treść danych: 70 questów fabuły, 109 pobocznych, 99 zleceń, 12 dziennych, 10 tygodniowych (`Data/Quests/*`).
- Wpis = 1 linia 22 px (PC) / 28 px (dotyk) (`:94`): znak (brak / ◆ / ◈ / ! / ★), nazwa, licznik „2/3” albo „✓”, trójkąt rozwijania, przycisk „→” (`:621-651`). Klik w wiersz tylko rozwija cele (`:575-582`). Fabuła i śledzony poboczny otwarte na start (`:821,:845`).
- Nagłówek „Cele”: uchwyt ≡, tytuł, „→” prowadź, ▲ kompas do celu (`:1129-1201`); róg ↘ zmienia rozmiar (`:1243`).
- Ukończony cel: 1 s pulsu obrysu, potem zielona poświata (`:90-91,:410-433`); gotowy quest dokłada złotą linię „Wróć do: NPC” z osobnym „→” (`:497-552`).
- Kolejność: śledzony na górze, potem fabuła, poboczne od najwyższego poziomu (`:778-789`); zlecenia pod questami, chyba że śledzone (`:732`, `QuestText.luau:541-547`).
- Minutniki `Hud/TimerPanel.luau`: 280 / 240 px, nad trackerem (`HudStack.luau:72`), dzienne i tygodniowe („2/5 · 5:12”), timery Elit II; nagłówek „⌛ Minutniki”, na telefonie zwinięty (`Folds/Hud.luau:16`).
- Telefon: lewy stos od y=153 do 8 px nad strefą gałki (`PhoneHud.luau:132-139`). Wyliczone dla 3 telefonów testowych i pasków 0/36/58: **1 linia (52 px)**, tylko 932×430 bez paska ma 2.

## Problemy

1. **[duży] Na telefonie trackera praktycznie nie ma.** Stos mieści 1 linię, a dzieli ją z grupą, panelami wydarzeń, prowadzeniem i Minutnikami, więc tracker to sam napis „Cele ▸” albo chowa się za „+N” (`HudStack.luau:642`, `PhoneHud.luau:137`). Gracz na telefonie nie widzi, co ma zrobić.
2. **[duży] Nie widać „co teraz”.** Zwinięty wpis to tytuł i „1/3” (`:633`), otwarty wymienia wszystkie cele, także te zrobione, w tym samym rozmiarze (`:440-495`). Karta questa w oknach ma jedną linię „co teraz” (`QuestCard.luau:7`), tracker jej nie używa.
3. **[duży] Cztery strzałki, dwa znaczenia.** „→” w wierszu raz ustawia strzałkę, raz prowadzi (`:640-648`), „→” w nagłówku prowadzi, „→” przy „Wróć do” też prowadzi, a ▲ to kompas. Różnicę mówi tylko dymek (`:651`). Klik w nazwę, czyli najbardziej naturalny gest, tylko rozwija.
4. **[średni] Cele dotyku za małe:** wiersz 28 px, „→” 30×26, uchwyty 22–30, róg 18×18 (`:88,:94,:626,:1247`) przy zasadzie min. 44 (UI-ZASADY §5).
5. **[średni] Nadmiar na PC:** fabuła + 5 pobocznych + „+N” + 3 zlecenia + osiągnięcia z innym wierszem (40 px z paskiem, `:136`) daje 14–18 linii. Kolumna zjada prawą połowę ekranu na 1366×768. Cztery znaki (◆ ◈ ★ brak) bez legendy.
6. **[średni] Ukończenie bez nagrody dla oka:** 1 s obrysu, bez dźwięku, bez „Gotowe!”, wpis stoi dalej na zielono (`:90`). Najważniejszy moment pętli przechodzi niezauważony.
7. **[mały] Teksty mylące:** „+N w Questach” użyte też dla zleceń (`pl.luau:5146`, `:670`); „Jeszcze {n}” dla osiągnięć; „Minutniki” to inne słowo niż reszta (słownik §3 go nie ma).
8. **[mały] Dwa stany zwinięcia Minutników:** nagłówek z `Section` „hudTimers”, grupy z `TrackerFold` („daily”, „weekly”, „e2”) (`TimerPanel.luau:57-73`), a gracz widzi to jako jeden panel.

## Propozycja

1. **Linia „Teraz” na górze:** 1 wiersz 32 znaki z akcją bieżącego kroku śledzonego questa („Pokonaj wilki 3/8”, „Wróć do: Mira”) + odległość. Bierze tekst z tej samej funkcji co `QuestCard`. To jest to, co zostaje, gdy tracker jest zwinięty.
2. **Klik w wpis = prowadź** (ustaw strzałkę i drogę). Rozwijanie celów to tylko trójkąt po prawej. Jeden przycisk „Idź” w nagłówku zamiast czterech „→”, kompas ▲ zostaje przy linii „Teraz”.
3. **Telefon: zamiast trackera w stosie jedna pigułka „Teraz”** (52 px, w strefie M pod linią rzucania albo w miejscu paska prowadzenia, który i tak pokazuje cel). Dotyk otwiera listę celów jako nakładkę jak lista „+N”. Wspólna z `NavBar` (jedna belka, nie dwie).
4. **Budżet PC: max 6 wpisów** (śledzony + fabuła + 2 poboczne + 2 zlecenia), reszta jedną linią „+N ▸” otwierającą Questy. Pozostałe poboczne zwijane w „Inne questy (n)”.
5. **Otwarty tylko bieżący krok:** zrobione cele zwinięte w „✓ 2” na początku, przyszłe przyciemnione.
6. **Ukończenie z ceremonią:** kreska przekreślenia + złoty błysk 0,6 s, dźwięk dzwonka, wpis przesuwa się na górę jako „✓ Wróć do: NPC”; po oddaniu zjeżdża w bok i znika.
7. **Jeden wiersz dla wszystkiego:** osiągnięcie jak quest (znak ★, licznik po prawej, cienki pasek 2 px pod spodem tylko dla śledzonego). Legenda znaków pod (i) w nagłówku.
8. **Minutniki → „Odliczanie” w jednym stanie zwinięcia,** na PC zwinięte do linii „Dzień 2/5 · 5:12 | Tydz. 4/10”, na telefonie tylko w liście „+N”. Jedno słowo do słownika §3.
9. **Cele dotyku 44** (wiersze dotyku 44, trójkąt i „Idź” 44×44); na PC wiersz 24.

## Szybkie wygrane vs Duże zmiany

Szybkie (<1 h): osobne klucze „+{n} zleceń” / „+{n} questów” / „+{n} osiągnięć” (7); ROW_TOUCH 28→44 i „→” 44 (4); jeden stan zwinięcia Minutników (8); limit pobocznych SIDE_SHOWN 5→2 (4); dźwięk przy pulsie (6).
Duże: linia „Teraz” i wspólna belka z NavBar (1, 3); klik = prowadź z nowym rozwijaniem (2, 5); animacja ukończenia z przesunięciem (6); ujednolicony wiersz osiągnięć (7).

## Otwarty świat

- `aimPoint` i kompas idą do `MapRoute.nextExit` po portalach (`QuestTracker.luau:120`); po złączeniu krain musi celować w następny punkt drogi albo przełęcz. Nie zmieniać trackera, dopóki `MapRoute` nie dostanie trasy po drogach.
- Kolejność zleceń zależy od bieżącej mapy (`QuestText.contractOrder`, `:724`); w jednym świecie „mapa” = kraina, trzeba to ustalić wcześniej.
- Linia „Teraz” z odległością w metrach zyskuje w otwartym świecie najbardziej: zastępuje „przez: <mapa>”.

## Ryzyka i testy

- Ruch: `trackerfold.spec` (zmiana grup), `hudslots.spec`, `hudlayout.spec` (stałe w źródle, `:507,:791`), `phonehud.spec` (`:284` pudło trackera), `panelheader.spec` (`KeepValue`), `questrows.spec` (`:204`), `hudreveal.spec` (samouczek tylko z grupą quests), `textcaps.spec` (32 znaki linii HUD), `glyphs.spec` (nowe znaki), `tutorial.spec`.
- Ryzyko: klik = prowadź może irytować graczy, którzy chcą tylko rozwinąć; pomaga duży trójkąt 44 px i prowadzenie bez auto-chodzenia.

## Pytania do właściciela

1. Czy na telefonie wystarczy jedna pigułka „Teraz” zamiast listy? Rekomendacja: tak, lista pod dotknięciem.
2. Nazwa „Minutniki” czy „Odliczanie”? Rekomendacja: „Odliczanie” (krótko, jasno), dopisane do słownika.
