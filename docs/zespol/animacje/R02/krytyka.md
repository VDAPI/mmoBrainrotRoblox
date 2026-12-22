# Krytyka rundy 2 (niezależna, 2026-12-22)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3.
„Widać” = klatki z mp4 co 1/30 s. „Pomiar” = `kin.py report` i limity stawów z plików. „Przypuszczenie” = nie widać na filmie.
Pomiar wszystkich 12: czasy zdarzeń bez zmian, długość w limicie +0,15 s, stawy w zakresach, stojące stopy nie jeżdżą.

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| brutalStrike v1a „kowal” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| brutalStrike v1b „pałkarz” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| cleave v1a „kosiarz” | 5 | 4 | 3 | 5 | 5 | **4,4** | NA STRONĘ, lepsza (poprawić powrót) |
| cleave v1b „podcięcie” | 4 | 4 | 3 | 5 | 4 | **4,0** | NA STRONĘ na granicy (poprawić powrót) |
| heavyBolt v1a „mur” | 3 | 4 | 4 | 5 | 5 | **4,2** | NA STRONĘ, lepsza |
| heavyBolt v1b „z biodra” | 2 | 4 | 4 | 5 | 4 | **3,8** | POPRAWKA |
| lightRay v1a „łucznik światła” | 3 | 4 | 4 | 5 | 5 | **4,2** | NA STRONĘ, lepsza |
| lightRay v1b „dwuręczny kanał” | 3 | 3 | 4 | 5 | 4 | **3,8** | POPRAWKA |
| iceShard v1a „bagnet” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| iceShard v1b „karta lodu” | 4 | 3 | 3 | 5 | 4 | **3,8** | POPRAWKA |
| lightningBolt v1a „trzask z góry” | 3 | 3 | 4 | 5 | 4 | **3,8** | POPRAWKA |
| lightningBolt v1b „krzesiwo” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ, lepsza |

## Uwagi i poprawki
**brutalStrike v1a.** Widać zamach za lewym barkiem, spadek ostrza w jednej klatce (0,27 → 0,30), twarde zatrzymanie 0,33–0,37. Szlif:
1. 0,17–0,20 s: ostrze patrzy prosto w kamerę gracza i prawie znika. Obrót 143° → ok. 115°.

**brutalStrike v1b.** Łuk i owinięcie czytelne, inne niż a. W samym 0,30 s ostrze na wprost wygląda jak pchnięcie; ratują to klatki obok. Bardzo blisko płaskiego mightyStrike v1b: nie wybierać obu. Szlif:
1. 0,30 s: ostrze jeszcze przed osią (obrót −11° → ok. −25°), oś mija w 0,31–0,32 s.

**cleave v1a.** Płaski, najszerszy łuk zestawu, ostrze 0–2° od 0,20 do 0,37 s. Poprawki:
1. 0,60–0,64 s (widać, pomiar): w jednej klatce lewa dłoń puszcza rękojeść, a miecz podskakuje z 10° na 47°. Rozłożyć na 0,57–0,72 s, lewą dłoń trzymać do ok. 0,68 s.
2. 0,03–0,07 s: zamach wskakuje w jednej klatce i staje. Dojście płynnie do 0,10 s.

**cleave v1b.** Niski przysiad i wysoki koniec wyraźnie inne niż a. Poprawki:
1. 0,60–0,64 s: to samo szarpnięcie (30° → 49°, lewa dłoń odskakuje), ta sama naprawa.
2. 0,37–0,47 s: koniec wysoko po prawej wchodzi w „rend” (wydarcie z dołu w górę, ta sama pula). Obniżyć ostrze z 32–40° do 10–15°.

**heavyBolt v1a.** Kolba w barku, kopnięcie dopiero po strzale, dobry ciężar. Z kamery gracza kuszę zasłania tułów, widać tylko ramię łęku i prawy łokieć. Szlif:
1. 0,30–0,42 s: napieranie to tylko ok. 0,1 studa ruchu dłoni. Zwiększyć do ok. 0,3 (pochylenie i biodra).

**heavyBolt v1b.** Z boku dobre, z kamery gracza w 0,42 s kuszy praktycznie nie ma. Poprawki:
1. 0,24–0,42 s: kusza na zewnątrz prawego biodra, prawa dłoń x 0,76 → ok. 1,1, z −0,25 → −0,6.
2. 0,27–0,42 s: wypchnięcie biodrem wyraźniejsze (dziś dłoń jedzie ok. 0,35 studa) i do samego strzału; dziś stoi od 0,37 s.
Łuk w obu wersjach: czytelny, bez uwag blokujących.

**lightRay v1a.** Z boku dwie równoległe linie i pełny naciąg. Z kamery gracza berło chowa się za głową, niesie to lewa ręka. Szlif:
1. 0,25 s: lewe ramię wygląda na ugięte, dłoń idzie w górę. Wyprostować, dłoń y 1,48 → ok. 1,3.
2. 0,25–0,43 s: berło dalej od głowy, prawa dłoń x 1,25 → ok. 1,45.

**lightRay v1b.** Poprawki:
1. Kostur, 0,25 s: 68° w górę i jedna dłoń na drzewcu, więc nie „dwuręczny kanał” ani broń w cel. Położyć do ≤ 35° (v1a osiąga 25°), lewa dłoń na drzewcu.
2. 0,05–0,20 s: krąg z kamery gracza prawie niewidoczny. Większy promień, czubek obok głowy, nie za nią.
3. 0,25 s: stopy w jednej linii, postać wygląda na chwiejną. Prawa kostka z −0,6 → −0,9, lewa x −0,38 → −0,6.

**iceShard v1a.** Bezruch 0,16–0,20 s, sztych i twarde zamrożenie: najlepszy charakter żywiołu w rundzie, w kiju i w różdżce. Szlif:
1. 0,26–0,50 s: przednia stopa stoi na pięcie, palce w górze. Lewą kostkę cofnąć o ok. 0,2 studa, żeby goleń była pionowo.

**iceShard v1b.** Lewa ręka czytelna, ale broń nic nie robi, a po cięciu nie ma domknięcia. Poprawki:
1. 0,06–0,40 s: nogi z tyłu i z przodu zlewają się w jedną, przednia stopa ma palce w górze. Prawa kostka (0,72; −1,05) → ok. (0,9; −0,8), lewa x −0,42 → −0,6.
2. 0,26–0,32 s: ręka staje na wprost jak wskazanie palcem. Dodać dojazd ok. 25° w lewo i dopiero wtedy zamrozić.
3. 0,09–0,19 s: mocniejszy skręt talii w prawo, żeby zamach dłoni był widoczny zza pleców.

**lightningBolt v1a.** Różdżka z boku dobra. Poprawki:
1. Kij, 0,09 → 0,16 s: przechodzi z ok. 26° za pionem na 34° przed pionem, a zza pleców wygląda na prawie pionowy cały czas; „bije” lewa ręka. Odchył w zamachu do ok. 45° za pion, jeśli staw pozwoli.
2. Kij, 0,16 s: prawa dłoń jest na wysokości uda (y −0,29). Podnieść do ok. 0,3 jak w briefie.
3. Różdżka, 0,16 s: broń i prawa ręka całe za plecami. Dłoń x 1,0 → ok. 1,5.

**lightningBolt v1b.** Ukos kija, szerokie nogi i skręt barków czytelne zza pleców. Szlif:
1. Kij, 0,16 s: blisko firebolt v1a (kij przy prawym biodrze, lewa ręka z tyłu). Nie wybierać obu albo podnieść prawą dłoń z y 0,14 na ok. 0,5.
2. Różdżka, 0,16 s: czubek za ciałem, widać tylko rękę. Obrót 14° → 0°.

## Różnice a i b
Wszystkie pary są naprawdę różne pomysłem. Najsłabiej z kamery gracza różni się heavyBolt: postawa ta sama, a kuszy nie widać.

## Czego nie sprawdzono
Biegu, efektów i podwójnego Pioruna (10B) nie ma na filmie. Przenikania broni przez głowę lub tułów nie widać, ale siatki nie były mierzone.
Wskoki wejścia w 1 klatkę (0,00–0,03 s) są w kilku ruchach; przypuszczenie: robi to wspólne wejście SkillPose, nie sam plik.
