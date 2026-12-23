# Krytyka rundy 23 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R22.
„Widać” = klatki i mp4. „Pomiar” = `dump.luau` (60 kl./s) + `kin.py`, uproszczone bryły. „Niesprawdzone” = pomysł bez rachunku.
„Ekran” = 0,87·x + 0,5·z (ujemne = w lewo). „Zasięg sprawdzony” = solver trafia z błędem do 0,1 studa; większy błąd jest podany.

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| immolate v1a „wyrwany słup” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| immolate v1b „podpis popiołu” | 3 | 3 | 4 | 5 | 4 | **3,8** | POPRAWKA (powtórka `fireball` v1a) |
| lightningLance v1a „mag jest lancą” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| lightningLance v1b „uziemienie” | 4 | 4 | 3 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| warStomp v1a „jarzmo” | 4 | 4 | 3 | 5 | 5 | **4,2** | NA STRONĘ, lepsza |
| warStomp v1b „nożyce” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| resurrection v1a „podaj rękę” | 3 | 4 | 3 | 5 | 4 | **3,8** | POPRAWKA (poziome ręce w 0,62–0,72 s) |
| resurrection v1b „na rękach” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |

## Uwagi i szlif
**immolate v1a.** Najlepszy ruch rundy. Nisko z bronią przy ziemi, potem całe plecy i nogi wyrywają ją w górę dokładnie w 0,16 s. Odchylenie tułowia od broni daje wysiłek, a zbicie w 0,37 s jest drugim akcentem. Działa z kijem i z różdżką. Krewny `hailstorm` v1a (tułów w lewo, kij w prawo), ale tu ciało jest wyprostowane, a dłonie razem. Szlif:
1. 0,38–0,43 s, kij: wbity kij przechodzi przez prawą łydkę (pomiar, z przodu widać styk). Dłoń (1,45; 0,0; −0,5) → (1,7; 0,05; −0,5), ten sam kąt (ekran 1,01 → 1,23, zasięg sprawdzony, noga wolna).
2. 0,08–0,11 s, kij: drzewce ociera o nogę (pomiar). Samo przesunięcie dłoni nie wychodzi (błąd 0,4), trzeba odstawić prawą stopę; to 2–3 klatki, mało ważne.

**immolate v1b.** Z boku ładne, ale zza pleców trafienie to niemal `fireball` v1a **z tej samej puli ognia** (widać przy zestawieniu, z kijem i z różdżką): lewa dłoń w górze z lewej, broń w prawo, wykrok. Różni je tylko niższa pozycja. Krewne są też `emberShield` v1a i `iceShard` v1b. Pionowej kreski nie widać: w 0,12 s ręka jest poziomo w lewo i wraca łukiem, więc czyta się machnięcie. Poprawki:
1. 0,16–0,27 s: bokiem, jak w briefie. `root` y −22° → −70°, talia y −10°. Lewa dłoń nad oś ciała: (−0,95; 2,40; −0,95) → (−0,1; 2,7; −0,7) (ekran −1,30 → −0,44, zasięg sprawdzony, stopy zostają na miejscu).
2. 0,16 s przy tym obrocie: różdżka za biodro, dłoń (1,91; −0,04; 0,43) → (0,9; −0,3; 1,3), −10°/−170° (zasięg sprawdzony, broń wolna od ciała). Kij: (1,38; 0,01; 0,45) → (1,0; 0,1; 1,0), 45°/−160° (błąd 0,18, ociera o nogę, więc odsunąć jeszcze trochę).
3. 0,09–0,16 s: dłoń ma iść pionem przed twarzą od ziemi w górę, bez wyjścia w bok; klucz pośredni w 0,12 s na x ok. −0,4 (niesprawdzone).

**lightningLance v1a.** Z boku wzorowa lanca: noga, plecy i broń w jednej linii. Zza pleców od razu widać rzut całym ciałem na jednej nodze i nikt w klasie tego nie ma. Sama broń stoi jak w `chainLightning` v1a i `lightningBolt` v1b (ta sama pula); różni je noga w powietrzu i leżący tułów. Szlif:
1. 0,26–0,40 s, kij: głowica i dłoń chowają się przy głowie. Dłoń (0,80; 0,97; −1,38) → (1,3; 0,9; −1,0), 2°/0° (ekran 0,01 → 0,63, głowica −1,66 → −0,78, zasięg sprawdzony, ciało wolne).
2. 0,31–0,40 s: poza prawie zamiera na jednej nodze. Lekkie dalsze pochylenie lub drgnięcie broni (niesprawdzone).

**lightningLance v1b.** Najbardziej własna sylwetka puli: dłoń naprawdę wbita w ziemię i nieruchoma, długa noga w bok, broń w cel. Pomysł „prąd z ziemi” widać. Słabiej widać kierunek i siłę: nisko z głową w lewo w pierwszej chwili może wyglądać na upadek. Szlif:
1. 0,24–0,44 s, kij: drzewce wchodzi w prawy bok tułowia (pomiar, na zbliżeniu widać styk). Dłoń (0,39; −0,05; −1,26) → (0,9; 0,1; −1,1), 5°/5° (ekran −0,29 → 0,23, zasięg sprawdzony, tułów wolny). **Zrobić przed pokazaniem.**
2. 0,31–0,42 s: ciało stoi. Impuls z ziemi do broni: biodra w górę o ok. 0,1 studa w 0,31 s i powrót (niesprawdzone).

**warStomp v1a.** Kolano wysoko, belka na karku, jedna stopa spada: tupnięcie czyta się od razu. Ciężar żelaza widać w kolanach. Pozy krzyża nie przypomina: ostrze wystaje tylko w lewo, łokcie są zgięte. Krewny `bloodlust` v1a (ostrze w lewo), ale tu leży ono na plecach. Szlif:
1. 0,50–0,57 s: przy zdejmowaniu ostrze przechodzi przez tył głowy (pomiar, widać na zbliżeniu). 0,53 s: prawa dłoń → (1,3; 1,75; 0,55), miecz 25°/100°; 0,57 s: (1,4; 1,7; 0,7), 40°/110° (zasięg sprawdzony, głowa wolna w obu; lewa dłoń puszcza ostrze w 0,52 s). **Zrobić przed pokazaniem.**
2. 0,30 s: jaśniejsza belka odciąga wzrok od tupiącej stopy. Mocniejsze ugięcie w 0,33–0,36 s, o ok. 0,1 studa (niesprawdzone).

**warStomp v1b.** Wymach nogi w 0,17–0,27 s z mieczem w przeciwną stronę jest świetny i jedyny w klasie. W samym trafieniu zostaje jednak miecz w lewo-górę na szerokich nogach, czyli prawie `cleave` v1a (ta sama pula), dalej `brutalStrike` v1b i `sunder` v1b. Miecz idzie w górę, gdy stopa bije w dół, więc oko idzie za mieczem, nie za stopą. Szlif:
1. 0,30–0,37 s: miecz pionowo przed sobą zamiast skosu. Prawa dłoń (0,23; 1,05; −1,19) → (0,0; 1,0; −1,3), 36°/106° → 80°/−60° (czubek na ekranie −3,08 → −0,21, zasięg sprawdzony, druga dłoń z błędem 0,13; w 0,37 s błąd 0,19). Odróżnia od `cleave`.
2. 0,32–0,43 s: ostrze ociera o głowę (pomiar, tylko styk). Punkt 1 to usuwa, w 0,37 s na styk.

**resurrection v1a.** Pomysł jest dobry i ludzki: sięga, zaciska, ciągnie całym ciałem, ciężar na chwilę wygrywa. Z boku i z przodu czytelne, nie jest to klęk (tylne kolano wisi nad ziemią). Zza pleców widać jednak głównie człowieka w biegu z buławą w bok, a ręki przy ziemi prawie nie. **W 0,62–0,72 s obie ręce są na ekranie gracza poziomo na boki** (`poza_t.py`: 7 klatek, lewa −9°, prawa −10°), dokładnie w chwili głównego pociągnięcia, z buławą i z kosturem. Mocno pochylone ciało łagodzi krzyż, ale miernik ma tu być czysty. Poprawki:
1. 0,60–0,75 s: prawa ręka w dół jako przeciwwaga: (2,45; −0,39; −0,37) → (1,9; −0,7; −0,1), broń −5°/−50° (ręka na ekranie −10° → ok. −57°, ekran 1,94 → 1,60, błąd do 0,18, broń wolna od ciała). Kostur policzyć osobno.
2. 0,25–0,45 s: pokazać dłoń chwytającą zza pleców: tułów o 15–20° mocniej w lewo, lewa dłoń ok. 0,4 studa dalej w lewo (niesprawdzone).
3. 0,30–0,65 s, kostur: dolny koniec schodzi do ok. 0,25 studa pod ziemię (pomiar). Dłoń o tyle wyżej albo kostur bardziej skośnie (niesprawdzone).

**resurrection v1b.** Od razu widać dźwiganie: szeroko i nisko, obie dłonie pod ciężarem, plecy odchylone, ugięcie w 0,67 s i wyrzut w 0,79 s. Skręt w lewo pokazuje obie ręce zza pleców. Kostur w poprzek rąk wygląda jak drążek noszy, to najlepszy wariant. Postawa jest krewna `holyChains` v1b, ale tam nie ma podnoszenia. Szlif:
1. 0,75–0,85 s, buława: sterczy skośnie w górę jak do ciosu. Ta sama dłoń, broń z 24–33° na 5°/18° (czubek na ekranie w 0,80 s: wysokość 1,85 → 1,16, błąd do 0,18), będzie leżeć pod ciężarem.
2. 0,60 s: buława na jedną klatkę ociera o tułów (pomiar), niewidoczne na filmie.

## Różnice a i b, gesty
Każda para różni się pomysłem i sylwetką: wyrwanie oburącz / wolna ręka, wysoko na jednej nodze / nisko na dłoni, belka na karku / wymach nogi, jedna ręka ciągnie / obie niosą.
Kapłan: złożonych dłoni i klęku nie ma. Poziome ręce tylko w `resurrection` v1a (0,62–0,72 s); w v1b miernik nie zgłasza żadnej klatki, z buławą i z kosturem.
Nie wybierać razem: immolate b (przed poprawką) + fireball a, warStomp b (przed szlifem) + cleave a; słabiej: lightningLance a + chainLightning a.

## Budżet i czego nie sprawdzono
Ruchy dłuższe od starych o 0,13–0,15 s, w limicie. `dump.luau` przyjął czasy zdarzeń; testów repo nie uruchamiano. Kostki stojących stóp nie wchodzą w ziemię (min. −1,95).
Przenikanie liczono tylko dla broni wobec głowy, tułowia i nóg. Biegu (`run`) i efektów na filmach nie ma. Które wersje rund 1–22 wybrał właściciel, nie sprawdzano. Współrzędne to punkt startu do solvera.
