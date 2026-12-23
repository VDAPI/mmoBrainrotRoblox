# Krytyka rundy 15 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R14.
„Widać” = klatki i mp4. „Pomiar” = `dump.luau` (60 kl./s) + `kin.py`, odległości od uproszczonych brył ciała. „Przypuszczenie” = nie widać na filmie.
Pomiar: czasy zdarzeń bez zmian, długość najwyżej +0,15 s względem obecnej, stawy sprawdzone w zakresach. „Ekran” = 0,87·x + 0,5·z (ujemne = w lewo).

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| vindicate v1a „sztych sędziego” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| vindicate v1b „szala” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ, po szlifie końcówki |
| drawBead v1a „policzek na kolbie” | 3 | 3 | 4 | 5 | 4 | **3,8** | POPRAWIĆ (powtórka deadlyBolt v1b) |
| drawBead v1b „zasadzka” | 4 | 4 | 3 | 5 | 4 | **4,0** | NA STRONĘ na granicy, lepsza; najpierw punkt 1 |
| counterspell v1a „dość!” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| counterspell v1b „cięcie dyrygenta” | 4 | 4 | 4 | 5 | 3 | **4,0** | NA STRONĘ na granicy |

## Uwagi i szlif
**vindicate v1a.** Miecz pionowo nad tarczą, potem długi wypad i ostrze nad jej krawędzią: przysięga i wyrok, dwa jasne momenty. Zza pleców broń, dłoń i tarcza widoczne osobno. Przenikania broni nie widać. Wypad bliski sunder v1b, ale tarcza i pionowe wzniesienie rozdzielają. Szlif:
1. 0,25–0,28 s: ostrze stoi krawędzią do kamery gracza i robi się cienką kreską (widać). Obrócić je wokół własnej osi o ok. 30° w tych kluczach.
2. 0,36 s: dociśnięcie prawie niewidoczne (biodra −0,32 → −0,40). Dać ok. −0,5, w 0,47 s wrócić do −0,4.

**vindicate v1b.** Zwinięcie za tarczą, otwarcie, płaskie cięcie i poza wagi. Szeroko i ciężko, twarz wolna. Trafienie zza pleców zwykłe (ostrze w lewo jak w execute v1a i cleave); siłę niesie końcówka. Szlif:
1. 0,41–0,52 s: poza wagi to prawie taunt v1a z tarczą (miecz w prawo w górę, tarcza z lewej). Położyć ostrze poziomo: prawa dłoń (1,66; 1,79; −0,24) → ok. (1,7; 1,3; 0) (ekran 1,32 → 1,48), kąt +12° → 0°, obrót −81° → ok. −105°. Wtedy to belka wagi, nie okrzyk. Nadgarstek do sprawdzenia solverem.
2. 0,30–0,37 s: miecz przelatuje na drugą stronę w dwóch klatkach, a w 0,33 s znika za głową (widać). W trafieniu zatrzymać o klatkę dłużej: pozę z 0,30 s trzymać do ok. 0,32 s, a klucz 0,35 s przesunąć na 0,365 s.

**drawBead v1a.** Spokojne mierzenie bez strzału, z boku wzorowe: broń na oku, obie dłonie na niej. Zza pleców z kuszą to jednak ta sama poza co deadlyBolt v1b w 0,37–0,50 s (kusza na sztorc nad lewym barkiem, prosta postać), a gracz z kuszą ma obie umiejętności. Różni je tylko głowa i mały krok. Z łukiem widać jeden krótki pręt obok głowy. Poprawki:
1. 0,25–0,78 s: inna podstawa: prawa kostka (0,47; −1,61; 0,12) → ok. (0,75; −1,85; 0,65) (ekran 0,47 → 0,98), biodra −0,02 → ok. −0,25. Prostej, wąskiej postaci ma nie być.
2. 0,30–0,78 s: prowadzenie celu 10° prawie niewidoczne zza pleców. Kusza od ok. −8° w 0,42 s do +14° w 0,62 s (ekran końca łoża od −1,24 do −1,86, dziś od −1,41 do −1,78). To odróżni mierzenie od strzału. W trafieniu dalej 0°.
3. 0,25–0,78 s, łuk: pochylenie 40° → ok. 55° nad poziomem, żeby górne ramię wyszło nad głowę (ekran końca ok. −1,3, wysokość ok. 3,0).

**drawBead v1b.** Opad w szeroki przysiad, kusza przy ziemi, potem podniesienie na cel i zamarcie: myśliwy z zasadzki, ruch ma początek i koniec. Z łukiem poziome ramię przy głowie jest czytelniejsze niż w v1a. Blisko deadlyBolt v1a (klęk) i volley v1a z łukiem (rozkrok), ale start od ziemi i skłon rozdzielają. Poprawki:
1. 0,80–0,83 s, kusza: przy opuszczaniu dziób podskakuje do +34° (widać z boku i z przodu; pomiar), czyli wygląda jak odrzut po strzale, którego nie ma. Dodać klucz w 0,83 s z kuszą ok. +5° lub niżej. W 0,20 s podobnie: +19° → ok. +5°, dojazd do celu od dołu bez przestrzału.
2. 0,45–0,77 s: przyczaić niżej, biodra −0,69 → ok. −0,85, żeby odejść od klęku deadlyBolt v1a.
3. 0,45–0,62 s: prowadzenie 8° → ok. 14°, jak w v1a.

**counterspell v1a.** Wyrzucona ręka zatrzymuje, broń celuje obok, potem dłoń zrywa czar w dół: jedyny ruch rundy, który od razu mówi „stop”. Bije obecną kopię firebolta. Działa z kijem i z różdżką. Lewa ręka w górze bliska fireball v1a i staticShock v1a; prosty tułów, tupnięcie i zerwanie rozdzielają. Szlif:
1. 0,16–0,27 s, kij: głowica styka się na ekranie z głową (widać). Obrót kija −3° → ok. −15° (ekran końca 0,70 → 1,06). Nadal w stronę celu.
2. 0,335 s: zerwanie mocniejsze: lewa dłoń (−1,48; −0,10; −0,31) → ok. (−1,45; −0,4; −0,3) (ekran −1,44 → −1,41), biodra −0,24 → ok. −0,4.

**counterspell v1b.** Skrzyżowanie, potem twarde rozcięcie na niskich nogach: szeroka, mocna sylwetka i dobra cisza po niej. **Krzyża nie przypomina:** zza pleców prawa ręka jest zgięta, kij skośny, nogi szeroko i nisko. Najbliżej prostego „T” jest z przodu z różdżką (0,19–0,29 s), ale i tam ugięte nogi dają pozę bojową, nie religijną. Funkcja 3: rozłożone ręce czytają się jak wybuch wokół siebie (blisko elementalVortex v1b i frostNova v1b), nie jak przerwanie czaru jednemu wrogowi. Szlif:
1. 0,19–0,29 s: złamać poziomą linię rąk: lewa dłoń (−2,10; 1,10; −0,84) → ok. (−1,9; 0,55; −0,9) (ekran −2,25 → −2,10). Zniknie resztka „T”, a gest zrobi się ucięciem w dół.
2. 0,16 s, kij: głowica chowa się za głową w chwili wypuszczenia (widać). Obrót −2° → ok. −12° (ekran końca 0,98 → 1,29).
3. 0,19–0,29 s, różdżka: odjeżdża od celu do −31°. Zatrzymać na ok. −15° (ekran końca 1,84 → 1,49), żeby było widać, kogo ucisza.

## Różnice a i b
Pary różnią się pomysłem i sylwetką: pchnięcie w wypadzie / cięcie w rozkroku, stojąc / z przysiadu, zatrzymanie dłonią / rozcięcie rąk. Powtórka gotowego ruchu: drawBead v1a z kuszą do deadlyBolt v1b. Bliskie pozy wymienione wyżej.

## Czego nie sprawdzono
Biegu (`run`), efektów, iskry celownika i pocisku na filmach nie ma. Które wersje rund 1–14 wybrał właściciel, nie sprawdzano: jeśli odpadł deadlyBolt v1b, drawBead v1a przechodzi (ok. 4,2). Podane współrzędne to punkt startu: ekran policzony, zasięg rąk z grubsza, bez solvera.
