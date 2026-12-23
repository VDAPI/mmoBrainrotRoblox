# Krytyka rundy 8 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R07.
„Widać” = klatki z mp4 co ok. 1/30 s. „Pomiar” = `dump.luau` + `kin.py report` i odległość broni od uproszczonych brył ciała. „Przypuszczenie” = nie widać na filmie.
Pomiar wszystkich 8: czasy zdarzeń bez zmian, długość +0,07…+0,15 s względem obecnej, kąty w kluczach w zakresach, stojące stopy nie jeżdżą. „Ekran” = 0,87·x + 0,5·z (ujemne = w lewo).

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| crushingBlow v1a „głowica” | 3 | 4 | 3 | 5 | 4 | **3,8** | POPRAWKA |
| crushingBlow v1b „wieko” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ, lepsza |
| earthquake v1a „meteor” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| earthquake v1b „dwie góry” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| frostTrap v1a „zatrzask” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| frostTrap v1b „obcas” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| renew v1a „dmuchnięcie” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| renew v1b „pęd” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ (kostur słabszy) |

## Uwagi i poprawki
**crushingBlow v1a.** Z boku widać cios rękojeścią. Zza pleców pięść spada za głową, w trafieniu to mały punkt nad tarczą, a ostrze leży na barku: wygląda jak garda, nie jak miażdżenie. Poprawki:
1. 0,40–0,60 s: ostrze przechodzi tuż przy policzku (pomiar: odstęp 0–0,1 studa; przenikanie, zwłaszcza przez hełm, to przypuszczenie). Obrót −128° → ok. −100°, wzniesienie 45° → ok. 30° (odstęp ok. 0,2–0,4; sztych na ekranie 1,35 → 1,76).
2. 0,40–0,60 s: tarcza stoi tuż pod pięścią i zabiera uwagę. Tarcza (−1,5; 0,1; 0,15) → ok. (−1,3; −0,2; 0,6) (ekran −1,23 → −0,83, niżej).
3. 0,31–0,40 s: opadania nie widać. Prowadzić pięść od razu na lewo od głowy: w 0,36 s (0,45; 1,95; −1,3) → ok. (−0,1; 1,9; −1,5) (ekran −0,26 → −0,84).

**crushingBlow v1b.** Tarcza nad głową, tupnięcie i docisk do pasa: ciężar czytelny, zamach widać zza pleców. Szlif:
1. 0,31–0,60 s: jasny miecz sterczy bezczynnie w prawo i przyciąga wzrok bardziej niż tarcza; ten sam układ (miecz w prawo-górę, tarcza w lewo) ma duel v1b z tarczą. Obrót −84° → ok. −40° (sztych na ekranie 2,5 → ok. 0,3, schowa się za ciałem i pokaże w cel).
2. 0,40 s: płyta zza pleców wygląda na stojącą, jak zasłona. Pochylić ją mocniej, −50° → ok. −70°.

**earthquake v1a.** Skok, klęk i jeden długi skos od tarczy do miecza; lądowanie i cios w tej samej klatce. Najmocniejsza w rundzie. Szlif:
1. 0,48–0,64 s: miecz leży płasko, wbicia nie widać. Dłoń y −0,98 → ok. −0,5, ostrze −24° → ok. −30° (sztych dalej na poziomie ziemi, ok. −2,25).
2. 0,50–0,65 s: poza prawie stoi. Mocniejszy wstrząs w 0,54 s: pochylenie klatki 34° → ok. 42°, powrót do 22° w 0,64 s.
3. Układ „tarcza w lewo-górę, miecz w prawo-dół, lewa noga z przodu” jest blisko shieldSweep v1a i v1b (ta sama pula). Różnią je skok i klęk, więc nie podnosić bioder w trafieniu.

**earthquake v1b.** Skok w kucki z szerokim V świetny. W trafieniu zza pleców zostaje kucanie z mieczem w bok, a „pięści w ziemię” nie widać. Szlif:
1. 0,48 s (pomiar): pięść jest ok. 1 studa nad ziemią. Dłoń (1,55; −1,15; −0,85) → ok. (1,45; −1,4; −0,85), biodra −1,0 → ok. −1,15, ostrze −20° → ok. −12°, żeby sztych nie wszedł pod ziemię.
2. 0,48–0,65 s: tarcza stoi kantem i jest mała. Obrót 85° → ok. 130°, licem do kamery, jak w v1a.
3. 0,55 s: odrzut słabo widoczny. Biodra −0,85 → ok. −0,65.

**frostTrap v1a.** Dłoń naprawdę dotyka ziemi (pomiar: y ok. −2,0), kusza wysoko po drugiej stronie, potem dłoń ucieka od szczęk. Jeden skos przez cały ekran, nie do pomylenia. Szlif:
1. 0,48–0,62 s: uniesiona pięść trochę jak huntersMark. Dłoń y 1,16 → ok. 0,7.
2. Łuk, ok. 0,63 s (pomiar): dolny koniec łuku przechodzi przy samej lewej stopie (odstęp ok. 0; przenikanie to przypuszczenie). Lewa dłoń ok. 0,2 studa dalej w lewo.
3. Łuk, 0,35 s: skos słabszy niż z kuszą. Łuk wychylić bardziej w lewo, 56° → ok. 40°.

**frostTrap v1b.** „Żuraw” 0,22–0,28 s czytelny i nowy w klasie. Samo tupnięcie wygląda jak lądowanie w przysiadzie: obie stopy równorzędne, ręce na boki, blisko huntersSnare v1a. Szlif:
1. 0,35 s: pokazać, która stopa bije. Prawa kostka (1,02; −0,34) → ok. (1,3; −0,1) (ekran 0,72 → 1,08), biodra przesunięte nad nią.
2. 0,35–0,41 s: lewa noga prostsza i dalej: (−0,74; 0,14) → ok. (−1,2; 0,1) (ekran −0,57 → −0,99), żeby odróżnić od symetrycznego siadu huntersSnare.
3. 0,41 s: wkręcanie obcasem zza pleców niewidoczne. Dołożyć ok. 10° skrętu bioder.

**renew v1a.** Zebranie, wdech, skłon nad dłońmi i wydech w stronę sojusznika: spokojne i skierowane do kogoś. Kostur równie dobry. Szlif:
1. 0,23–0,35 s: wdech i wydech są drobne. Odchylenie klatki 8° → ok. 14°, skłon −13° → ok. −20°.
2. 0,38–0,45 s: berło przejeżdża przed twarzą (widać z przodu, nie dotyka). Prowadzić dłoń niżej, y 1,35 → ok. 0,9.
3. W 0,35 s zza pleców blisko lightRay v1b (berło skosem przy lewym boku głowy). Lewa dłoń ma zostać otwarta i wyraźnie na zewnątrz.

**renew v1b.** Odkręcenie z dołu w górę ładnie widać, berło poziomo pod ręką jest własne. Gest idzie jednak w górę, nie do sojusznika. Szlif:
1. Kostur, 0,35 s: prawie poza heal v1b z kosturem (lewa ręka w górze, kij po prawej). Mocniejsze wygięcie w bok: talia −6° → ok. −14°.
2. 0,42–0,50 s: dłoń zamyka się w uniesioną pięść. Trzymać ją otwartą wnętrzem do góry do ok. 0,50 s.
3. 0,35–0,48 s: poza stoi. Dłoń ma dalej płynąć po łuku: w 0,48 s x −0,5 → ok. 0,0.

## Różnice a i b
Wszystkie pary różnią się pomysłem i sylwetką. crushingBlow i earthquake, dotąd ta sama poza, są w obu wersjach rozdzielone.
Pełnego powtórzenia z rund 1–7 nie ma. Blisko: earthquake v1a do shieldSweep, crushingBlow v1b do duel v1b z tarczą, frostTrap v1b do huntersSnare v1a, renew v1b z kosturem do heal v1b z kosturem.
Gestów religijnych u Kapłana nie widać: w v1a dłonie są rozsunięte i jedna trzyma berło, w v1b w górze jest jedna ręka.

## Czego nie sprawdzono
Biegu, efektów ani hełmów i strojów na filmach nie ma. Odległości liczono od prostych brył, nie od siatek.
Szczyt skoku earthquake (0,21–0,38 s) wychodzi poza kadr: miecza nad głową nie widać w całości.
Podane współrzędne to punkt startu: rachunek ekranu zrobiony, osiągalności póz nie liczono solverem.
