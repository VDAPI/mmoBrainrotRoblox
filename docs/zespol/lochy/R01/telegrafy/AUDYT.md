# Audyt: czytelność mechanik bossów (telegrafy, pasek rzucania, ostrzeżenia)

Werdykt: technicznie bardzo dopracowane (krąg wypełnia się do środka, brzeg widać na śniegu i na lawie, pociski mają pas lotu), ale **kolor mówi „jaki żywioł”, a nie „co zrobić”**. Gracz musi się nauczyć każdego bossa osobno, a kilka sygnałów sobie przeczy.

## Stan teraz (co gracz widzi)
1. Atak bossa lub Elity rysuje na ziemi obszar (krąg, stożek, pas, pierścień), który wypełnia się od brzegu do środka; brzeg pulsuje coraz szybciej, w chwili ciosu błysk.
2. Kolor obszaru: czerwony (cios fizyczny), pomarańczowy (ogień), błękitny (lód), zielony (trucizna); złoty = „stańcie razem”, fioletowy = piętno na graczu, ciemny karmazyn = śmiertelny cios Elity II. Wielki cios do uniknięcia ma tylko grubszy brzeg.
3. Nad bossem pasek rzucania z nazwą ataku; przy wielkim ciosie dodatkowo jedna linia alarmu u góry („Uciekaj z obszaru!”, „Unikaj pocisków!”, „Śmiertelny cios, odskocz!”) i dźwięk alarmu.
4. Pociski, fale, ściany, bomby: widać pas lotu albo krąg lądowania od pierwszej klatki; boss robi gest.
5. Mechaniki drużyny mają tekst w linii alarmu: „Wszyscy do złotego kręgu!”, „Piętno! Odejdź od grupy!”, „Przerwijcie zaklęcie ciosami” plus fioletowy pasek przerwania w miejscu paska bossa.
6. Pasek bossa u góry: nazwa · „Faza 2/3” · HP; pod nim czas do końca próby (15 min). Fazy ogłasza linia alarmu („Grimrok wzywa wojowników!”).
7. Kto stoi 5 s w miejscu, dostaje krąg pod nogi (bez nazwy, bez wyjaśnienia).

## Problemy (od najważniejszego)
1. **Kolor nie mówi, co robić.** Ten sam czerwony jest na „tank to przyjmuje” (Zamach), „uciekaj natychmiast” (Skok) i „krąg pod nogami za stanie” – różnica to grubość brzegu. Złoty „stańcie razem” (#F2C14E) ma prawie ten sam odcień co Rozłupanie Ziemi Grimroka, przed którym trzeba uciec (#D6A04A, 5° różnicy). Fiolet piętna (#A35BFF) to ten sam fiolet co wszystkie pociski Morvane (#9E6BFF–#C99BFF). Zielony = bezpieczny środek pierścienia (#5BD66B), a zarazem Pole Klątwy Morvane, z którego trzeba wyjść (#7ACB3A). Dla daltonisty (czerwień/zieleń) to zgadywanie. Dowód: `CombatFxController.luau:111-118, 1605-1647`, `Config.luau:507,512`, `HazardPatterns`.
2. **Ciemny karmazyn śmiertelnego ciosu** (#8B0A1E, `Config.Telegraph.lethalColor`) łamie zasadę „bez ciemnoczerwonych poświat” i wygląda jak krew; obszar zostaje w tym kolorze (tylko brzeg jest rozjaśniany).
3. **Ostrzeżenie na ziemi kończy się później niż cios na serwerze.** Krąg na kliencie startuje, gdy dotrze wiadomość, i trwa pełny czas; serwer liczy trafienie po czasie od wysłania, bez poprawki na ping (`Boss.luau:714`, `task.delay(windup)`). Pociski mają już taką poprawkę (`CombatFxController.luau:2090`, do 0,3 s), kręgi nie. Na telefonie (ping ok. 250 ms) gracz widzi „jeszcze się wypełnia”, a już dostał.
4. **Za mało czasu na ucieczkę z ciosów na tanka i Elit.** Licząc reakcję 0,25 s, ping i bieg 16 studów/s: Zamach Grimroka, Płomienne cięcie Azgora, Uderzenie skrzydeł Vaelgratha (1,2 s) i Rozpłatanie Elity (1,0 s) dają na telefonie 0,0 s zapasu, Szarża i Skok Elity 0,1 s. Nie wiadomo też, czy w ogóle trzeba uciekać (patrz p. 1).
5. **Baner mówi nie to, co trzeba.** Pierścień z bezpiecznym środkiem (Pierścień Śmierci, Piekielny Krąg, Lodowy Pierścień) dostaje „Uciekaj z obszaru!”, a trzeba wbiec do środka. Ściana ognia, fala kolców, oddech i głaz dostają „Unikaj pocisków!” (`BossCast.banner`: każdy „big” wzór). Fala Wstrząsu (trzeba przeskoczyć) nie ma żadnej podpowiedzi.
6. **Krąg za bezruch nie ma nazwy, gestu ani tłumaczenia** (`stillQuake`, brak klucza tekstu, więc brak paska i banera). Łowca i Mag, którzy stoją i strzelają, dostają co 5 s czerwony krąg i nie wiedzą czemu.
7. **Pasek bossa nie pokazuje progów faz (70 %/35%) ani szału.** Licznik pokazuje limit 15 min, a szał przychodzi po 8 min i Furia po 9 – gracz widzi „zostało 6:00” w chwili, gdy boss zaczyna zabijać wszystkich. Na telefonie pasek ma 20 px wysokości i tekst 17 px.
8. **Dźwięk: wszystko brzmi tak samo albo wcale.** Zwykłe ostrzeżenie i alarm wielkiego ciosu to ten sam plik (`rbxassetid://12221990`), dźwięki „razem”, „piętno”, „zaklęcie” nie mają plików (`Sfx.luau:196-198`), więc są ciche.
9. **Mechaniki nigdzie nie są opisane w grze.** Teksty „co to jest” (`boss.mechanic.*.about`) idą tylko na wiki; okno bramy i bestiariusz ich nie pokazują.
10. Drobne: Fala Wstrząsu i Wirujące Topory ostrzegają tylko 0,6 s; kule Morvane, które gonią gracza, nie mają pasa; w fazie 3 Vaelgratha komunikat „Lodowiec odpowiada smokowi!” nie mówi „trzymaj się ognisk”; aura Grimroka ma dokładnie kolor telegrafu (#D64A3E).

## Propozycje
Skróty wielkości: S = mała zmiana, M = średnia, L = duża.

- **P1. Język kolorów „co robić” (M, projektant-ui + vfx-artysta + programista).** Brzeg obszaru = polecenie, wnętrze/cząstki = żywioł. Kolory brzegu w całej grze (zgodnie z ustaleniem 4): **pomarańcz = uciekaj** (wszystkie ciosy, także Rozłupanie Ziemi i bomby, zamiast złotawych; piętno „odejdź od grupy” to też pomarańczowy brzeg, ale przerywany i z ikoną ↗), **złoto = stańcie razem** (tylko ta mechanika jest złota, z napisem), **błękit = bezpieczne miejsce** (środek pierścienia, odmarznięty krąg przy ognisku, zamiast zielonego), **śmiertelny cios = biało-czarne paski** zamiast karmazynu. Fiolet (Morvane, piętna) i inne żywioły tylko we wnętrzu obszaru. Zero ciemnej czerwieni, karmazynu i czerwonobrązowych wnętrz. Efekt: gracz rozumie nowego bossa od pierwszej walki.
- **P2. Ikona polecenia na kręgu i na pasku rzucania (S–M, projektant-ui + grafik-2d).** Jeden gruby symbol: 🏃 uciekaj, 👥 razem, ↗ odejdź, ⤒ skacz, ◎ do środka, ⚔ przerwij. Działa bez czytania, na telefonie i dla daltonistów.
- **P3. Poprawka na ping dla kręgów (S, programista).** Serwer wysyła czas startu (jak przy pociskach), klient skraca wypełnianie o opóźnienie; serwer daje 0,1–0,15 s łaski przy sprawdzaniu, kto stał w obszarze.
- **P4. Minimalny czas ostrzeżenia 1,4 s dla wszystkiego, co gracz ma uniknąć (S, balansista).** Ciosy na tanka 1,2 s mogą zostać, ale z ikoną „tank” (tarcza) zamiast „uciekaj”. Elity: Szarża/Rozpłatanie/Skok 1,0–1,2 → 1,3–1,4 s.
- **P5. Poprawne hasła banera (S, pisarz + programista).** Pierścień z bezpiecznym środkiem: „Do środka!”; fala/ściana: „Zejdź z linii!”; niski pierścień: „Skacz!”; pociski zostają „Unikaj pocisków!”. Krąg bezruchu: nazwa „Nie stój w miejscu!” i podpowiedź przy pierwszym razie.
- **P6. Pasek bossa z progami i szałem (S, projektant-ui).** Dwie kreski na 70 % i 35 % z ikoną tego, co przyjdzie (np. 🛡 fala strażników), licznik „szał za 2:10” zamiast limitu 15 min (limit pod (i)). Na telefonie pasek 28 px.
- **P7. Cztery dźwięki sygnałów (S, programista; dźwięki wybiera właściciel).** Osobny dźwięk: uciekaj, razem, piętno, zaklęcie; głośniej, gdy stoisz w obszarze (to już działa).
- **P8. Karta mechanik w oknie bramy (M, projektant-ui + pisarz).** 4–6 ikon ataków bossa z jednym słowem; po kliknięciu (i) jedno zdanie i krótki podgląd kształtu. Bez ściany tekstu.

## Co zostawić
- Wypełnianie od brzegu do środka i przyspieszający puls: czytelne, jak w WoW/Lost Ark.
- Kolory dopasowane do gruntu (ciemny brzeg na śniegu, biały na lawie) i brzeg kręgu rysowany nad trawą i stokiem.
- Pas lotu pocisku od pierwszej klatki, szerokości trafienia; kule „gonią” uczciwie.
- Jeden alarm na 1,5 s, jedna linia na raz, pasek rzucania nad bossem z nazwą.
- Tryb niski zostawia obszar, brzeg i front (to, co ratuje życie).
- Mechaniki drużyny (razem / piętno / przerwij) są dobrym, różnorodnym zestawem.

## Pytania do właściciela
1. Czy kolor ma mówić „co robić” (P1), a żywioł tylko wnętrze i cząstki? **Rekomendacja: tak**, to największy zysk czytelności.
2. Śmiertelny cios Elity II zamiast ciemnego karmazynu: biało-czarne paski? **Rekomendacja: tak** (zgodne z zakazem ciemnoczerwonych poświat).
3. Ikony poleceń na ziemi (P2) czy tylko na pasku rzucania? **Rekomendacja: oba**, na ziemi mała, na pasku duża.

## Tabela ataków (kształt · ostrzeżenie · co zrobić)
Zapas na telefonie = ostrzeżenie − reakcja 0,25 s − ping 0,35 s (z zapasem na serwer) − bieg do krawędzi przy 16 st/s. „!” = problem.

| Boss | Atak | Kształt (kolor) | Ostrz. | Co zrobić | Zapas tel. |
|---|---|---|---|---|---|
| Grimrok | Zamach | stożek 120°, r15, na tanku (czerw.) | 1,2 | tank przyjmuje, reszta z boku | 0,0 ! |
| Grimrok | Skok + Fala Wstrząsu | krąg 8 (czerw. gruby) + niski pierścień | 1,8 + 0,6 | wyjdź, potem przeskocz falę | 0,6 |
| Grimrok | Wir ostrzy (f3) + 4 topory | krąg 10 wokół bossa | 2,0 + 0,6 | odbiegnij, zejdź z linii toporów | 1,1 |
| Grimrok | Rozłupanie Ziemi | fala 6×40 (złotawa !) | 1,8 | zejdź z pasa | 1,0 |
| Grimrok | Głaz Wodza | złoty krąg 6 | 3,0 | wszyscy do kręgu | – |
| Grimrok | Gobliński Ostrzał (f2–3) | 2 bomby, krąg (pomarańcz) | 1,4 | wyjdź z kręgu | 0,6 |
| Grimrok | Wachlarz / Rzut Toporami | 5 / 3 topory, wracają | 1,4 / 1,2 | zejdź z linii 2 razy | 0,6 |
| Morvane | Kule / Salwa Dusz | kula goniąca (bez pasa) / 3 kule (fiolet !) | 1,1 / 0,8 | obiegnij, krok w bok | 0,2–0,5 |
| Morvane | Pole Klątwy | krąg 9 na najbliższym (zielony !) | 1,6 | wyjdź | 0,4 |
| Morvane | Pierścień Śmierci (f3) | pierścień 32, środek 7 | 2,5 | do środka lub daleko (baner mówi „uciekaj” !) | 1,1 |
| Morvane | Żniwo Dusz | stożek 70°, r26 (czerw. gruby) | 1,8 | w bok | 0,5 |
| Morvane | Piętno Krypty | fiolet. krąg 9 idzie za graczem | 5,0 | odejdź od grupy | – |
| Morvane | Requiem | brak kręgu, pasek przerwania | 5,0 | bijcie bossa | – |
| Morvane | Spirala Dusz (f3, tarcza) | 30 kul spiralą (fiolet !) | 0,6–1,2 | szukaj luk | – |
| Azgor | Ściana Ognia | fala 9 szer. (pomarańcz) | 1,8 | zejdź z pasa | 0,9 |
| Azgor | Płomienne cięcie | stożek 110°, r16, na tanku | 1,2 | tank przyjmuje | 0,0 ! |
| Azgor | Deszcz Meteorów | krąg 7 pod każdym | 1,6 | wyjdź, nie stój przy innych | 0,5 |
| Azgor | Erupcja | krąg 7 (gruby) | 2,0 | wyjdź | 0,9 |
| Azgor | Piekielny Krąg (f3) | pierścień 30, środek 8 | 2,4 | do środka lub daleko (baner !) | 1,1 |
| Azgor | Serce Wulkanu | złoty krąg 7 | 3,0 | razem | – |
| Azgor | Popielne Piętno | fiolet. krąg 10, 5 s | 5,0 | odejdź | – |
| Azgor | Kule Magmy / Kule Ognia | 2 / 5 kul | 1,2 / 1,4 | krok w bok | 0,5 |
| Azgor | Lawa (f3) | kurczący się bezpieczny krąg 50→20 | stałe | stój na bazalcie | – |
| Vaelgrath | Mroźny oddech | stożek 70°, r22, na tanku (błękit) | 1,4 | tank, reszta z boku | 0,5 |
| Vaelgrath | Uderzenie skrzydeł (f1) | krąg 14 wokół | 1,2 | odbiegnij | 0,0 ! |
| Vaelgrath | Smagnięcie ogonem | pas 8×26 (gruby) | 1,8 | zejdź z pasa | 0,9 |
| Vaelgrath | Lodowe Komety | krąg 6 pod każdym | 1,8 | wyjdź | 0,8 |
| Vaelgrath | Lodowy Pierścień (f3) | pierścień 34, środek 8 | 2,5 | do środka (baner !) | 1,1 |
| Vaelgrath | Lawina | 5 lodowych kul w stożku 90° | 2,0 | szukaj luki | – |
| Vaelgrath | Lodowa Kometa | złoty krąg 7 | 3,2 | razem | – |
| Vaelgrath | Lodowy Grobowiec | fiolet. krąg 10, 5 s | 5,0 | odejdź | – |
| Vaelgrath | Zero Absolutne (f3) | pasek przerwania | 5,0 | bijcie | – |
| Vaelgrath | Grad z Nieba / Kule Mrozu | 3 odłamki / 3 kule goniące | 1,2 / 0,8 | wyjdź / obiegnij | 0,2–0,6 |
| Vaelgrath | Burza (f3) | ogniska z odmarzniętym kręgiem 9 | co 3 s | stój przy ognisku (brak podpowiedzi !) | – |
| Hrimvald | Pięść Praojca | stożek 80°, r16, na tanku | 1,4 | tank | 0,4 |
| Hrimvald | Rzut Głazem | krąg 6 | 1,6 | wyjdź | 0,6 |
| Hrimvald | Tąpnięcie + Fala | krąg 16 wokół + niski pierścień | 2,2 + 0,6 | odbiegnij, przeskocz | 0,9 |
| Hrimvald | Lodowe Kolce | fala 7×50 | 2,0 | zejdź z pasa | 1,1 |
| Hrimvald | Lawina / Lodowe Bloki | krąg 9 | 2,2 | wyjdź | 1,0 |
| Hrimvald | Kamień Rozbicia | złoty krąg 10 (×64 !) | 3,5 | wszyscy razem | – |
| Hrimvald | Piętno Mrozu | 3 fiolet. kręgi, 5 s | 5,0 | rozejdźcie się | – |
| Hrimvald | Wieczna Zima | pasek przerwania | 6,0 | bijcie | – |
| Hrimvald | Deszcz Odłamków / Salwa / Oddech / Ściany | 13 kręgów / 7 oszczepów / obracający się stożek / 2 ściany z luką | 1,1 / 1,1 / 1,5 / 2,2 | wyjdź / w bok / za plecy / do luki | 0,3–1,0 |
| Wszyscy (lochy) | Bezruch | czerw. krąg 7 pod nogami | 1,3 | rusz się (brak nazwy !) | 0,2 |
| Elita II | Druzgocący Cios | krąg 9 (karmazyn !) | 2,2 | odskocz | 1,0 |
| Elita | Szarża / Rozpłatanie / Skok | pas 6 / stożek 100° / krąg 7 | 1,0 / 1,0 / 1,2 | z boku | 0,0–0,15 ! |
| Wszyscy | zwykły cios (zamach) | brak znacznika, tylko ruch | 0,55 (boss 0,74) | – (blok/unik statystyką) | – |

## Technicznie
- Telegraf: `src/shared/Logic/Telegraph.luau`, `src/client/Vfx/GroundTelegraph.luau`, `Config.Telegraph` (`Config.luau:477-536`: `mechanicColors`, `lethalColor`, `rimWidthAvoid`).
- Kolory: `CombatFxController.luau:111-118` (`TELEGRAPH_COLOR` #D64A3E, `ELEMENT_COLORS`), `1596-1700` (`telegraph()`), `GroundTelegraph.luau:47` (`SAFE` #5BD66B).
- Pasek rzucania i baner: `Logic/BossCast.luau` (`banner`, `nameKeys`), `Vfx/BossCastBar.luau`, `Config.BossCast`; dźwięki `Data/Sfx.luau:194-198,237`.
- Ping: `server/Entities/Boss.luau:714` (`task.delay(attack.windup)`), `CombatService.luau:2175-2230` (zdarzenie `tele` bez czasu serwera); pociski z `t0` (`HazardService.luau:202`, `CombatFxController.luau:2090`).
- Bezruch: `Boss.luau:890-940`, `Bosses.STILL`; brak klucza `stillQuake` w `Localization/pl.luau`.
- Pasek bossa: `client/Controllers/DungeonController.luau:70-230` (bez progów faz i szału), `TopBand.PHONE_BOSS_H` = 20.
- Wzory: `Data/HazardPatterns.luau`, `Data/BossTuning.luau` (`patterns`, `extra`), `Logic/Hazards.luau` (`MIN_WARN` 0,6), `Logic/HazardGesture.luau`; zwykły cios `Logic/BasicBlow.luau`, `Data/Combat.basicWind`.
- Tabela policzona skryptem `/tmp/audyt/lochy-telegrafy/dump.luau` (Lune, `Hazards.expand`) i `zapas.py`.
