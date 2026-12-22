# Krytyka rundy 4 (niezależna, 2026-12-22)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02 i R03.
„Widać” = klatki z mp4 co ok. 1/30 s. „Pomiar” = `kin.py report`. „Przypuszczenie” = nie widać na filmie.
Pomiar wszystkich 12: czasy zdarzeń bez zmian, długość najwyżej +0,15 s, nadgarstki, talia i łokcie w zakresach.

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| shieldSweep v1a „drzwi” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| shieldSweep v1b „zagarnięcie” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| sunder v1a „kilof” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| sunder v1b „przebicie” | 3 | 4 | 3 | 5 | 4 | **3,8** | POPRAWKA |
| arrowRain v1a „przekątna” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| arrowRain v1b „przeciwwaga” | 4 | 3 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| huntersMark v1a „widzę cię” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy, lepsza |
| huntersMark v1b „pieczęć” | 2 | 4 | 4 | 5 | 4 | **3,8** | POPRAWKA (kryterium 1 < 3) |
| radiance v1a „wschód słońca” | 5 | 5 | 4 | 5 | 4 | **4,6** | NA STRONĘ, lepsza |
| radiance v1b „siewca” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ (kostur słabszy) |
| fireball v1a „rzut kowalski” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| fireball v1b „wybicie głowicą” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |

## Uwagi i poprawki
**shieldSweep v1a.** W 0,24 s tarcza stoi obok ciała, do 0,31 s otwiera się licem do kamery, miecz nie mija twarzy. Szlif:
1. 0,11–0,17 s: zza pleców widać tylko krawędź tarczy, a jasny miecz dominuje. Dłoń z tarczą x 0,88 → ok. 1,1.

**shieldSweep v1b.** Głęboki przysiad i wysoki koniec wyraźnie inne niż a, ale to bardziej podniesienie niż zamach. Szlif:
1. 0,24 s: tarcza blisko głowy. Lewa dłoń x −0,57 → ok. −0,9.
2. 0,27 s: tarcza kantem do kamery, na klatkę prawie znika. Obracać ją licem do kamery trochę wcześniej.

**sunder v1a.** Ostrze spada z pionu na −27° w 0,24–0,32 s, w cel, nie w ziemię. Szarpnięcie widać zza pleców. Szlif:
1. 0,32 s: nogi zza pleców w jednej linii, sylwetka wąska. Prawa kostka x 0,52 → ok. 0,75, lewa −0,50 → ok. −0,65.
2. 0,42–0,45 s: w szarpnięciu ostrze kantem do kamery to cienka kreska. Obrócić nadgarstek, żeby było widać płaz.

**sunder v1b.** Z boku dobre pchnięcie, wydarcie w lewo 0,42–0,55 s świetnie widać. Poprawki:
1. 0,32 s: zza pleców ta sama poza co brutalStrike v1a i v1b oraz cleave v1a (ostrze skosem w lewo-górę, wypad lewą, ta sama pula). Wydarcie zacząć już od ok. 0,35 s zamiast 0,39 s, a zamach 0,17–0,22 s pokazać mocniej: dłonie x 0,92 → ok. 1,2.
2. 0,03–0,10 s i 0,60–0,67 s (pomiar): prawa stopa jedzie ok. 0,8–0,9 studa niemal po ziemi (kostka y ok. −1,9). Unieść ją w połowie kroku do ok. −1,6.
3. 0,20–0,27 s (pomiar): sztych opada, podskakuje z 9° na 19° i znów opada. Trzymać ≤ 9° aż do trafienia.

**arrowRain v1a.** Zamach łuku z dołu w górę i postawa czytelne od razu. Kusza nad głową jeszcze wyraźniejsza. Szlif:
1. 0,27–0,30 s (widać z boku, pomiar): dłoń cięciwy nie leży na linii strzały; łuk 61° w górę, linia dłoń–dłoń ok. 19° i w bok. Łuk → ok. 50°, prawa dłoń (0,54; 0,77; 0,53) → ok. (0,1; 0,6; 0,2).
2. 0,33–0,40 s: otwarta prawa dłoń wygląda na machnięcie. Prowadzić ją niżej i w tył, y 0,87 → ok. 0,4.

**arrowRain v1b.** Najbardziej odmienna sylwetka Łowcy, ale zza pleców czyta się po części jak upadek do tyłu, a Łowca ma mieć stabilną postawę. Szlif:
1. 0,27–0,37 s: lewa kostka y −0,70 → ok. −1,1, odchylenie tułowia mniejsze o ok. 8°.
2. 0,30 s (pomiar): ta sama wada naciągu, łuk 68°, linia dłoni ok. 27°. Łuk → ok. 55°, prawa dłoń x 1,06 → ok. 0,5.
3. 0,47–0,50 s: tupnięcie prawie bez ciężaru. Obniżyć biodra o ok. 0,2 studa w chwili dotknięcia ziemi.

**huntersMark v1a.** Łuk i kusza spokojnie w dole, wskazuje wolna ręka. Z boku jasne, zza pleców dłoń w 0,22 s chowa się za głową. Poprawki:
1. 0,22–0,35 s: prawa dłoń x 0,95 → ok. 1,4, przechył głowy i tułowia w lewo większy o ok. 8°, żeby dłoń była widoczna obok głowy.
2. 0,12–0,22 s: gest od oka do celu zza pleców prawie się nie zmienia. W 0,12 s łokieć szerzej w bok, żeby wyprost było widać.

**huntersMark v1b.** Wypad i ściągnięcie pięści dobre z boku. Poprawki:
1. 0,19–0,32 s: dłoń z pieczęcią jest za głową, zza pleców wygląda, jakby Łowca łapał się za głowę. Prawa dłoń x 0,70 → ok. 1,4, y 1,48 → ok. 1,2.
2. 0,07–0,12 s: koło czyta się jak machanie na powitanie. Łuk szerszy i niższy, szczyt y 2,2 → ok. 1,8.
3. 0,22–0,35 s, łuk: dolne ramię zza pleców krzyżuje lewą łydkę i stopę. Lewa dłoń x −1,46 → ok. −1,7 albo łuk bardziej pionowo (przenikanie: przypuszczenie).

**radiance v1a.** Najczytelniejsza w rundzie: skulenie, potem berło wysoko obok głowy i lewa ręka w dół. Szlif:
1. 0,33–0,53 s: ok. 0,2 s prawie bez ruchu. Lewą dłoń prowadzić dalej do ok. 0,45 s.
2. Kostur, 0,30 s: niewiele inny niż w spoczynku. Unieść prawą dłoń o ok. 0,3 studa i przed trafieniem wyraźniej stuknąć stopką o ziemię.
3. 0,30 s: przednia stopa ma palce w górze. Prawa kostka z −0,50 → ok. −0,35.

**radiance v1b.** Z berłem szeroka linia w prawo, najlepiej widoczna dopiero od 0,33 s. Szlif:
1. 0,23–0,30 s: głowica ginie za ciałem i w trafieniu dopiero wychodzi. W 0,30 s obrót −76° → ok. −90°, dłoń x 1,75 → ok. 1,9.
2. Kostur, 0,23–0,27 s: zza pleców widać tylko stopkę wystającą do tyłu, w 0,30 s skrócony drążek. Głowicę unieść do ok. 25° i wyprowadzić w prawo już w 0,27 s.

**fireball v1a.** Kula nisko za biodrem, potem lewa ręka i broń po dwóch stronach ciała. Czyta się tak samo z kijem i różdżką. Broń nie prowadzi czaru, to wybór z briefu. Szlif:
1. 0,41–0,51 s: ręka stoi pionowo przy głowie i wygląda jak machanie. Dojazd do przodu, w 0,41 s dłoń z −0,97 → ok. −1,5, potem od razu w dół.
2. 0,47–0,50 s (pomiar): dłoń schodzi do środka, tuż przed twarz (x −0,21 → 0,18). Trzymać x ≤ −0,5.

**fireball v1b.** Zamach 0,18–0,35 s bardzo szeroki i ciężki, ale w trafieniu znika. Szlif:
1. 0,38 s: kij niemal cały za ciałem i stoi stromo (58°), z różdżki widać sam czubek. Kij → ok. 45°, obrót 12° → ok. 30°.
2. 0,35–0,38 s: cały zamach (z boku w górę) w jednej klatce. Zacząć go w 0,33 s, żeby była choć jedna klatka pośrednia.

## Różnice a i b
Wszystkie pary są różne pomysłem. Najsłabiej z kamery gracza różni się huntersMark: w 0,22 s w obu widać przedramię przy głowie.
W klasie powtarza się tylko sunder v1b. fireball v1a jest blisko iceShard v1b (lewa ręka, kij pionowo po prawej): nie wybierać obu.
Gestów religijnych nie widać: radiance v1a ma jedną rękę w górze, v1b ma lewą ugiętą do przodu, więc nie wygląda jak krzyż.

## Czego nie sprawdzono
Biegu i efektów na filmach nie ma. Przenikania broni przez głowę ani tułów nie widać, ale siatki nie były mierzone.
