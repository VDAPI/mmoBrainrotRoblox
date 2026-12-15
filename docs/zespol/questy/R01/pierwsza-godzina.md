# Pierwsza godzina gry (samouczek + questy poz. 1-15)

Autor: dyrektor-gameplay + dyrektor-swiat · R01 · tylko audyt

## Jak jest teraz

- Samouczek: 6 kroków w stałej kolejności: ruch → kapitan (quest) → plecak → mikstura → atak → umiejętność + „Gotowe” (`src/shared/Logic/Tutorial.luau:66-74`). Atak czeka na expowisko (`travel`, `:71`, `:258-265`).
- Fabuła startu: `arrival` → `healer` (wypij miksturę + Mirela) → `smith` (ulepsz do +1) → `portal` → `firstHunt` (5 królików + łup) (`src/shared/Data/Quests/Main.luau:139-187`). Pierwszy potwór dopiero w 5. queście.
- Questy fabularne do poz. 15: 16, w tym 7 czystych „zabij/zbierz N” (`firstHunt, wolves, wolfFangs, boars, banditRoad, banditOrders, goblinCamp`), ok. 32 strony dialogu (`pages` 2-3 każdy). Haczyk fabularny (szron latem) dopiero w `frostRuins`, poz. 7 (`Main.luau:244-272`).
- Pierwszy łup „wow”: Heroiczna kopia broni z pierwszego zabitego potwora (`src/shared/Data/Tutorial.luau:47-49`, okno odkrycia).
- Prezenty poz. 2-10 (mikstury, kamienie, błogosławieństwa) i nagroda poz. 5 (tytuł + 3 kamienie + 10 mikstur) (`Data/Tutorial.luau:16-24, 33-42`) idą jako zwykłe toasty (`src/server/Services/TutorialService.luau:289-300`).
- Złoty przewodnik prowadzi do poz. 15 (`src/shared/Config.luau:599-601`, `Logic/StoryGuide.luau:75-129`); fabuła otwiera się 2 poziomy wcześniej (`Main.luau:1504`).
- Odblokowania na awansie: tylko 3 (loch, wierzchowce 20, arena) (`src/shared/Logic/Unlocks.luau:32`).
- Lejek analityki kroków 1-17 już jest (`Tutorial.luau:108-116`).

Szacunek ścieżki (spacer 16 st/s, dialogi, sceny): kapitan + scena rozdziału 0:30-2:00, plecak/mikstura 2:00-2:30, Mirela 2:30-3:30, kowal 3:30-5:00, brama ~400 st. 5:00-5:40, scena Miry 5:40-6:30, **pierwszy cios ok. 6:30-7:00**.

## Problemy

1. **[duży] Pierwsza walka po ~7 minutach.** Cztery questy miejskie (rozmowy, mikstura, kowal) zanim gracz kogokolwiek uderzy. Gracz Roblox decyduje w 1-2 minuty. `Main.luau:139-177`.
2. **[duży] Moment „wow” (Heroiczna broń) przychodzi za późno** i ginie, bo jest powiązany z pierwszym zabójstwem (`Data/Tutorial.luau:47`). Ulepszanie +1 u kowala dzieje się na starej broni, którą za 2 minuty i tak zmienisz (`Main.luau:164`) – lekcja bez sensu.
3. **[duży] Mikstura uczona przy pełnym HP.** Krok 4 i quest `healer` każą wypić miksturę w mieście; `PotionService.luau:56-93` nie sprawdza HP, więc gracz marnuje miksturę i nie wie po co.
4. **[średni] Sprzeczne wskazówki.** W mieście krok ataku mówi „Idź za złotą strzałką na Łąki” (`pl.luau:11498`), a strzałka prowadzi do Mireli, potem do kowala (`Tutorial.luau:295`, `TutorialController.luau:355`).
5. **[średni] Haczyk fabularny dopiero po ~30-40 min** (poz. 7). Wcześniej tylko króliki, wilki, dziki – nic nie budzi ciekawości.
6. **[średni] Prezenty poziomów są niewidzialne.** Toast „Prezent za poz. 3: 1× …” ginie obok banera awansu i toastu questa; gracz nie wie, że na poz. 5 coś czeka. Nagroda poz. 5 to mikstury, nic do pokazania.
7. **[średni] Monotonia 4-15.** 7 z 16 questów to liczenie zabójstw; brak pierwszego „mini-bossa” przed jaskinią (poz. 16).
8. **[mały] Mira (zwiadowczyni) i Mirela (lekarka)** – dwa prawie identyczne imiona w pierwszych 10 minutach (`pl.luau:2175, 2181`).
9. **[mały] Dużo czytania:** 2 strony na każdy quest samouczkowy + pytanie z „złą odpowiedzią” (`pl.luau:11725-11733`).

## Propozycja

1. **Walka w 2. minucie.** Kapitan: jedna strona („Pod bramą wilki szarpią wóz. Pomóż Mirze.”) i od razu do wschodniej bramy. Pierwszy potwór 50-80 st. za bramą.
2. **Heroiczny łup = pierwsza nagroda „wow” ok. 2:00**; krok „plecak” zamienia się w „Załóż nowy miecz” (plecak + zakładanie w jednym, quest `gearUp` wcześniej).
3. **Uczenie w chwili potrzeby:** mikstura pojawia się, gdy HP spadnie poniżej 60% (pierwsza walka z wilkiem); umiejętność – gdy pasek energii jest pełny przy 2. potworze (podświetlony przycisk).
4. **Miasto wraca później z sensem:** poz. 3 „Wróć do miasta” – kowal ulepsza *twoją nową* broń do +1, Mirela (po zmianie imienia) daje zioła i miksturę na drogę. Usługi miasta poznajesz, gdy masz łup i złoto.
5. **Haczyk w 4. minucie:** martwy wilk pokryty szronem w środku lata, krótka linia Miry („Szron? W lipcu?”). `frostRuins` przesunąć na poz. 4-5.
6. **Pierwszy mini-boss poz. 6-7:** Basior watahy (elita z imieniem) w miejscu `wolfFangs`; mocny łup, okno odkrycia.
7. **Droga do poz. 10:** pasek z 9 sakiewkami przy oknie postaci (i)/tracker; awans = sakiewka „pęka” na banerze, jedna linia. Widać, co da następny poziom.
8. **Nagroda poz. 5 widoczna:** kosmetyczna „Latarnia wędrowca” na plecach (pasuje do stylu C) + tytuł; mikstury zostają drobne.
9. **Nowy czasownik co 2-3 poziomy:** walka (1) → zakładanie (1) → zbieranie ziół (3) → eskorta (5) → elita (7) → użycie kotwicy/przedmiotu (9) → loch (12-16). Liczniki „zabij N” skrócić o ~30%.
10. **Questy samouczkowe: 1 strona + „Opowieść ▸”,** bez „złych odpowiedzi” do poz. 5.
11. **Mierzyć przed i po:** z lejka (kroki 1-17) liczyć czas do pierwszego zabójstwa i odpływ na kroku; cel: zabójstwo < 2:30, poz. 5 < 20 min.

## Szybkie wygrane vs Duże zmiany

Szybkie (<1 h każda):
- Tekst `tutorial.attack.travel` w mieście: „Idź za złotą strzałką” (bez „na Łąki”) albo nazwa celu questa.
- Krok mikstury warunkowy (HP < 60%) albo przeniesiony po ataku.
- Toast prezentu z dopiskiem „Następny: poz. X”.
- Questy 1-7: `pages` 2 → 1.

Duże: przebudowa kolejności 1-5 (pkt 1-4), haczyk + mini-boss (5-6), Droga do 10 i latarnia (7-8), różnorodność celów (9).

## Otwarty świat

- Miasto w dolinie Łąk = brama tuż przy pierwszych potworach; to *ułatwia* pkt 1. Quest `portal` („przejdź przez portal”) traci sens – zamienić na „wyjdź wschodnią bramą”.
- Do zablokowania przed planem świata: warunek `away = zoneMap == Config.StartingMap` (`TutorialController.luau:355`), zapasowy cel `meadows -672,0` (`:321`), `reach(meadows)` w `portal` i współrzędne eskort (`Main.luau:255-260`) – zależą od mapy, nie od expowiska. Zmienić na „czy jestem w strefie expowiska”.
- `tools/diag/audit_first_hour.luau` sprawdza `MeadowsTerrain.rim` – po złączeniu przepiąć na nowy teren.

## Ryzyka i testy

- `tests/tutorial.spec.luau`: kolejność 6 kroków, lejek 7-16 = pierwsze 10 questów, teksty `.travel`, cele przewodnika.
- `tests/onboarding.spec.luau:130` (tempo: poz. 2 w mieście, 3 po łowach) i pierwszy łup.
- `tests/storyguide.spec.luau` (prezenty), `story.spec`, `quest.spec`, `questtalk.spec`, walidacja `Data/Cutscenes`.
- Ryzyko: zmiana kolejności rozjeżdża lejek analityki (porównania przed/po) – nowe klucze kroków, nie przenumerowanie starych.

## Pytania do właściciela

1. Zmienić imię lekarki Mireli (myli się z Mirą)? Rekomendacja: tak, np. „Lekarka Hedwiga”.
2. Pierwsza walka przed miastem (kowal i lekarka na poz. 3)? Rekomendacja: tak.
