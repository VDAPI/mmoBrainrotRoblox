# Krytyka rundy 17 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R16.
„Widać” = klatki i mp4. „Pomiar” = `dump.luau` (60 kl./s) + `kin.py`. „Przypuszczenie” = nie widać na filmie.
„Ekran” = 0,87·x + 0,5·z (ujemne = w lewo). „Zasięg sprawdzony” = solver `kin.py` na jednej klatce trafia w punkt do 0,1 studa.

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| warBanner v1a „chorąży” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| warBanner v1b „przysięga” | 5 | 4 | 4 | 5 | 4 | **4,4** | NA STRONĘ, lepsza |
| heartseeker v1a „Cisza” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ, lepsza |
| heartseeker v1b „Snajper” | 3 | 5 | 4 | 5 | 4 | **4,2** | NA STRONĘ, po szlifie łuku |
| judgement v1a „wskazanie winnego” | 5 | 5 | 4 | 5 | 5 | **4,8** | NA STRONĘ, lepsza |
| judgement v1b „zapadły wyrok” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| wovenShields v1a „ścieg” | 4 | 5 | 4 | 5 | 4 | **4,4** | NA STRONĘ, lepsza |
| wovenShields v1b „wrzeciono” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| drawBead v1a (powtórka) | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ (było 3,8) |
| drawBead v1b (powtórka) | 4 | 5 | 4 | 5 | 4 | **4,4** | NA STRONĘ (było 4,0), lepsza |

## Uwagi i szlif
**warBanner, obie: sprawdzić przy wdrożeniu.** Na planszach `_sztandar` drzewce stoi w dłoni, ale w kodzie gry (`SkillService`) sztandar bez celu staje w punkcie postaci, a z celem przy celu. Dłoni na drzewcu gracz więc dziś nie zobaczy, a sztandar bez celu wyrośnie z ciała. Do zrobienia przy wdrożeniu: przesunięcie sztandaru o (−0,3; −1,2) dla v1a albo (1,45; −0,6) dla v1b względem postaci. Nie obniża to oceny ruchu.

**warBanner v1a.** Wyciągnięcie w górę i wbicie z tupnięciem; stopa siada w trafieniu, dłonie potem stoją. Zza pleców obie pięści znikają za ciałem i zostaje miecz pionowo obok głowy, trochę jak garda. Szlif:
1. 0,40–0,54 s: drzewce dalej od ciała: x −0,3 → −0,5 (ekran −0,86 → −1,03; zasięg prawej ręki sprawdzony, lewą sprawdzić).
2. 0,46 s: osiadanie słabe zza pleców. Biodra −0,40 → ok. −0,55, w 0,54 s powrót jak teraz.

**warBanner v1b.** Szeroki łuk, wbicie obok siebie i opad na kolano w tej samej chwili. Od razu widać, gdzie jest broń i że coś zostało wbite; klęku z pionowym ostrzem nikt w klasie nie ma. Pochylenie głowy trwa krótko i czyta się jako przysięga żołnierza. Szlif:
1. 0,65–0,77 s: otwarta tarcza stoi krawędzią do kamery i jest kreską (widać). Obrócić ją ok. 30° herbem do kamery.
2. 0,23 i 0,37 s: ostrze krawędzią do kamery, cienkie tuż przed wbiciem (widać). Obrócić wokół własnej osi o ok. 30°; trafienie bez zmian.
3. 0,70 s: gest do drużyny mały. Lewa dłoń (−1,46; 0,29; −0,50) → ok. (−1,75; 0,75; −0,5) (ekran −1,52 → −1,77, zasięg sprawdzony).

**heartseeker v1a.** Cały łuk na lewo od ciała, łokieć na prawo, broń w poziomie: najczystszy obraz naciągu. Strzał otwiera ręce szeroko. Dwa kolana na ziemi zza pleców są trochę dziwne (obie podeszwy do kamery, postać jak zawieszona). Blisko deadlyBolt v1a, ale to pula kuszy, a ta umiejętność jest w puli łuku. Szlif:
1. 0,70 s: uderzenie serca prawie niewidoczne, przez 1,5 s postać wygląda na zamrożoną (widać; pomiar: dłoń 0,1 studa). Prawa dłoń (0,06; 0,68; 0,54) → ok. (0,08; 0,70; 0,70) (ekran 0,32 → 0,42, zasięg sprawdzony), do tego wdech klatki 2–3°. Klucze 0,50, 0,60 i 0,80 s zostają identyczne.
2. 0,28–0,86 s: lewa stopa płasko z przodu zamiast drugiego kolana, jak w briefie. Lewa kostka (−0,40; −1,64; 0,92) → ok. (−0,55; −1,95; −0,9) (ekran 0,11 → −0,93). Uwaga: to zbliża z łukiem do deadlyBolt v1a, więc plecy zostają proste.

**heartseeker v1b.** Najniższa i najszersza postawa klasy, bardzo charakterna. Wada: przez całe 1,5 s celowania z łuku widać zza pleców tylko krótki pręt przy głowie. Z kuszą jest lepiej. Długa noga z uniesioną stopą przypomina chwilami skok w szpagacie. Szlif:
1. 0,33–0,86 s, łuk: wzniesienie 48° → ok. 60° i cała broń z dłonią cięciwy ok. 0,2 studa w lewo, żeby linia strzału została prosta (ekran lewej dłoni −0,68 → ok. −0,85). Solver na jednej klatce chybia o 0,2–0,35, więc trzeba też lekko skręcić klatkę.
2. 0,70 s: bicie serca jak w v1a; dziś jeszcze mniejsze (0,1 studa, na ekranie prawie zero).
3. 0,20–0,86 s: lewa stopa bardziej płasko, palce w dół, żeby noga leżała na ziemi.

**judgement v1a.** Broń w niebo w locie, lądowanie w szerokim rozkroku, ręka na winnego, stuknięcie buławy razem z ostrzem światła. Rozkaz, nie cios; trzy jasne momenty i znika powtórka Piętna. Najlepszy ruch rundy. Rozkrok z buławą nisko z prawej bliski consecrate v1b i holyChains v1a; skok i wskazanie rozdzielają. Szlif:
1. 0,31–0,33 s: w locie w dół obie ręce są przez 1–2 klatki prawie poziomo na boki (widać z przodu; pomiar: dłonie y 1,1 i 1,0). Poprowadzić buławę przodem: prawa dłoń w 0,32 s (2,10; 1,03; 0) → ok. (1,6; 0,9; −0,8), obrót −85° → ok. −40° (ekran 1,83 → 0,99, zasięg sprawdzony). Zniknie ślad krzyża.
2. 0,57–0,62 s: prawa dłoń cofa się do 1,13 i wraca do 1,45 (pomiar), drobne szarpnięcie przy podnoszeniu. Wygładzić klucz.

**judgement v1b.** Dłoń prowadzi miecz światła w dół i dociska: pomysł czytelny, broń wyraźna. **Przyklęk nie jest religijny:** wypad bojowy na prawym kolanie, broń w bok, wzrok na wrogu, dłonie daleko od siebie. Pozy krzyża nie ma, bo ręce są na różnej wysokości, a nogi w wypadzie; najbliżej jest 0,36–0,43 s z przodu. Końcówka (0,49–0,59 s) to zza pleców prawie fortuneDice v1b (niski wypad, buława w prawo, lewa dłoń nisko). Szlif:
1. 0,36 s: lewa dłoń bliżej osi celu: (−1,51; 0,95; −1,59) → ok. (−1,0; 1,1; −1,65) (ekran −2,11 → −1,70, zasięg sprawdzony). Dłoń trafia nad wroga i znika resztka „T”.
2. 0,49–0,59 s: buława +8° → ok. −12°, głowica opada razem z wyrokiem. Odejście od fortuneDice v1b. Nadgarstek jest dziś na granicy, więc trzeba obniżyć też bark; solver.

**wovenShields v1a.** Jeden długi skos od dłoni po głowicę w szerokim wypadzie, potem oddanie nici w bok. Wreszcie gest na zewnątrz, nie kopia Lodowej Bariery. Różdżka jeszcze czytelniejsza niż kij. Przenikania nie widać, drzewce leży blisko brzucha (pomiar 0,2). Niska postawa z kijem w prawo w górę bliska hailstorm v1a; kierunek ciała rozdziela. Szlif:
1. 0,28–0,38 s, kij: prawa dłoń i pół drzewca schowane za głową i barkiem, skos urywa się w połowie (widać). Odsunąć dłoń od piersi w prawo i w górę o ok. 0,2–0,3 studa. Sam nadgarstek nie wystarczy (solver chybia o 0,5), trzeba zmniejszyć przechył tułowia o ok. 5°.
2. 0,48–0,55 s: oddanie nici mocniej: lewa dłoń z y 0,74 na ok. 1,0, otwarta wnętrzem w górę, i 0,05 s bezruchu.

**wovenShields v1b.** Zwinięcie nisko, wyciągnięcie w górę, rozłożenie łukiem w lewo: rytm dobry, druga połowa lepsza od trafienia. W samej chwili trafienia widać wąską postać z pięścią przy głowie, jak machnięcie. Uniesiona ręka i proste nogi bliskie fireball v1a i iceShard v1b, choć kij na ukos głowicą w dół jest własny. Szlif:
1. 0,25–0,35 s: lewa dłoń nie wychodzi ponad głowę. (−0,68; 2,93; −0,13) → ok. (−1,05; 3,0; −0,1) (ekran −0,66 → −0,96, zasięg sprawdzony), a przechył głowy i tułowia w prawo o połowę mniejszy. Dodać wspięcie na palce ok. 0,15 studa: dłoń ok. 3,15.
2. 0,28–0,35 s: stopy razem. Lewa stopa ok. 0,4 studa w bok (ekran −0,32 → −0,67), żeby siła szła z nóg.

**drawBead v1a, powtórka.** Poprawki z R15 weszły: długi rozstaw nóg zamiast prostej postaci, prowadzenie celu 22° widoczne zza pleców, łuk wystaje nad głowę. Nie jest już powtórką deadlyBolt v1b, choć kusza na sztorc zostaje podobna; nogi też jak w heavyBolt. Szlif:
1. 0,25–0,42 s, łuk: nadal jeden pręt obok głowy. Lekko w lewo, ok. 0,2 studa razem z dłonią cięciwy (ekran ok. −0,17), lub zostawić: widoczne prowadzenie wystarcza.

**drawBead v1b, powtórka.** Podrzut dzioba usunięty (pomiar: było +34°, jest najwyżej +8°), dojazd do celu od dołu bez przestrzału, przysiad niższy, prowadzenie ok. 20°. Broń przy ziemi, potem na cel: myśliwy, od razu widać. Blisko deadlyBolt v1a, ale kolano nie dotyka ziemi, a kusza zaczyna z dołu. Szlif:
1. 0,80–0,85 s: broń robi małe wahnięcie +8° / −3° / +4° (pomiar, na filmie ledwo widoczne). Prowadzić równo od 0° do −3°.

## Różnice a i b
Każda para różni się pomysłem i sylwetką: stojąc oburącz / klęk z ostrzem obok, prosty klęk / rozłożony siad, rozkrok i wskazanie / wypad i docisk, nisko na skos / wysoko i wąsko, wysoko / nisko w zasadzce. Kopii gotowego ruchu nie ma. Bliskie pozy wymienione wyżej.

## Czego nie sprawdzono
Efektów, biegu (`run`) i przeskoku 0,60 → 0,80 s po celowaniu w grze nie ma na filmach. Pomiar przenikania tylko dla kija w `wovenShields`, reszta z obrazu. Które wersje rund 1–16 wybrał właściciel, nie sprawdzano. Współrzędne to punkt startu do solvera.
