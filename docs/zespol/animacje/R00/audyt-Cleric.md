# Audyt ruchów: Kapłan (R00, 2026-12-22)

25 aktywnych umiejętności, średnia klasy **2,96**, „zostaje”: **0**. Źródła: klatki i filmy R00, `SkillMotions.luau`,
pomiar klatka po klatce (`tools/anim/film/kin.py report`, bez renderowania). Klatek zdarzenia, których brakowało w pasku
PNG (np. 0,25 s), szukałem w plikach mp4. Filmy R00 mają tylko przód 3/4 i bok, bez kamery gracza zza pleców:
czytelność z niej oceniam pośrednio, z sylwetki i położenia rąk. Przy wersjach v1 sprawdzić widok `gra`.

**Pięć wad całej klasy**
1. Broń nie celuje w cel: w chwili zdarzenia berło lub buława idzie 30–75° w górę albo wprost za plecy (Światłość, Odnowa, Cud, Koło, Zasłona, Kości).
2. Jedna poza na wszystko: „ręce w górę” (6 umiejętności), „ręce w bok, litera T” (4), „wykrok z buławą skośnie w górę” (4).
3. Stopy: przy wykroku i przysiadzie wchodzą 0,2–0,6 studa pod ziemię i jadą do 1,3 studa po siatce.
4. Złożone dłonie w Modlitwie, Cudzie i Aniele Stróżu są zakazane w KARCIE.
5. Kij w puli berła nie ma własnych kluczy: z tych samych kątów wychodzi obrócony o 90° (w Światłości głowicą w dół, w Leczeniu w tył).

## 1. Oceny

| id | nazwa | poz. | pula | czyt. | char. | wyk. | funk. | średnia | najgorsza wada |
|---|---|---|---|---|---|---|---|---|---|
| holyStrike | Święte Uderzenie | 1 | buława | 3 | 3 | 2 | 4 | 3,00 | 0,27 s: głowica idzie 30° w górę zamiast w cel, tułów się wali, a w zamachu (0,20 s) buława zwisa za plecami (−57°). |
| lightRay | Promień Światła | 1 | berło | 3 | 3 | 3 | 4 | 3,25 | 0,27 s: dłoń pcha promień, ale berło wisi 25° w górę i 49° w bok; lewa stopa odjeżdża 0,9 studa po ziemi. |
| radiance | Światłość | 3 | berło | 3 | 2 | 3 | 4 | 3,00 | 0,30 s: berło leży poziomo i celuje dokładnie za plecy (180°), choć pomysł to „berło ku słońcu”; stopy wiszą 0,3 nad ziemią. |
| consecrate | Poświęcona Ziemia | 3 | buława | 3 | 3 | 2 | 2 | 2,50 | 0,27 s: buława „wbita w ziemię” sterczy 54° w górę przed twarzą, a stopy są 0,6 studa pod ziemią. |
| heal | Leczenie | 4 | wspólna | 3 | 3 | 3 | 4 | 3,25 | 0,25 s: buława (58° w górę) zasłania z boku dłoń, która leczy, więc nie widać, co jest gestem. |
| blindingLight | Oślepienie | 6 | berło | 2 | 3 | 3 | 3 | 2,75 | 0,30 s: ręce unoszą się jak powitanie; nie widać ani błysku, ani stożka, ani kierunku. |
| holyChains | Kajdany Światła | 6 | buława | 3 | 4 | 3 | 4 | 3,50 | 0,27 s: moment trafienia wygląda jak Promień Światła; dobre jest dopiero szarpnięcie w 0,42 s. |
| auraOfEndurance | Aura Wytrwałości | 10 | buława | 2 | 3 | 3 | 3 | 2,75 | 0,40 s: ręce opadają wzdłuż ciała, zostaje zwykły półprzysiad; grupowe wzmocnienie nic nie obwieszcza. |
| shieldOfFaith | Tarcza Wiary | 10 | berło | 2 | 3 | 2 | 3 | 2,50 | 0,20–0,33 s: zsunięte ręce i berło zasłaniają twarz (broń 74° ku głowie); osłania się Kapłan, a nie sojusznik. |
| fortuneDice | Rzut Kośćmi | 10 | ścieżka Fortuny | 2 | 2 | 2 | 2 | 2,00 | 0,25–0,37 s: kości rzuca ręka z buławą, głowica odchyla się na własną głowę (47° w tył); czyta się jak drapanie po karku. |
| circleOfLight | Krąg Światła | 12 | wspólna | 3 | 3 | 3 | 4 | 3,25 | 0,50 s: po dobrym obrocie zostaje sztywna litera T, nic nie wskazuje kręgu na ziemi. |
| renew | Odnowa | 15 | berło | 2 | 3 | 3 | 3 | 2,75 | 0,35 s: berło za głową (61° w tył), ręce w górę: ta sama poza co Cud, Sanktuarium w 0,27 s i Wskrzeszenie. |
| brandOfLight | Piętno Światła | 15 | buława | 2 | 2 | 3 | 3 | 2,50 | 0,27 s: „pchnięcie piętnem” to cios z wykroku jak w Świętym Uderzeniu i Sądzie, głowica 42° w górę mija cel. |
| prayer | Modlitwa | 15 | ścieżka Uzdrowiciela | 2 | 1 | 2 | 3 | 2,00 | 0,40–3,0 s: złożone dłonie łamią zakaz gestów kościelnych, a buława sterczy przez bark za plecy przez cały kanał. |
| sanctuary | Sanktuarium | 26 | berło | 3 | 4 | 3 | 4 | 3,50 | 0,40 s: dobry pomysł kładzenia dłoni ku ziemi, ale z kamery gracza to zwykłe schylenie; stopy 0,4 pod ziemią. |
| holyNova | Święty Wybuch | 26 | buława | 4 | 4 | 3 | 4 | 3,75 | 0,30 s: czytelna gwiazda w locie, lecz ręce poziomo (T), nogi za wąsko, a z boku buława przecina głowę. |
| resurrection | Wskrzeszenie | 30 | wspólna | 3 | 3 | 3 | 3 | 3,00 | 0,17 i 0,83 s: dwa razy ta sama poza „ręce w górę”; samo podnoszenie poległego (0,37–0,60 s) robi dłoń z buławą. |
| purify | Oczyszczenie | 33 | berło | 3 | 3 | 3 | 3 | 3,00 | 0,30 s: rozrzut rąk w T jak w Kręgu i Aniele; to leczenie celu, a gest idzie na boki, nie do niego. |
| rebuke | Upomnienie | 33 | buława | 2 | 3 | 3 | 3 | 2,75 | 0,20 s: taran zadarty 72° w górę; zamiast odepchnięcia widać kolejny wykrok z buławą. |
| judgement | Sąd | 40 | buława | 4 | 3 | 3 | 4 | 3,50 | 0,37 s: dobry skok, ale wyrok trafia 37° w górę i kończy się tą samą sylwetką co Piętno; stopa 0,36 pod ziemią. |
| miracle | Cud | 40 | berło | 3 | 2 | 2 | 3 | 2,50 | 0,20 s złożone dłonie, w pętli berło w tył (5°/180°), a po końcu modlitwy gest podania spóźnia się o 0,22 s za leczeniem. |
| wheelOfFortune | Koło Fortuny | 40 | ścieżka Fortuny | 3 | 2 | 3 | 3 | 2,75 | 0,50 s: stopy razem, ręce w górze bez pchnięcia koła; broń w chwili zdarzenia celuje w tył (145°). |
| divineIntervention | Zasłona Światła | 48 | ścieżka Uzdrowiciela | 4 | 3 | 3 | 4 | 3,50 | 0,40–0,87 s: mocny lot, ale buława poziomo za plecami, a „Y” z rąk powtarzają cztery inne umiejętności. |
| guardianAngel | Anioł Stróż | 60 | berło | 3 | 2 | 3 | 4 | 3,00 | 0,43 s: skrzydła to płaskie T bez zamachu w górę; wejście (0,17 s) ze złożonymi dłońmi do usunięcia. |
| hammerOfHeaven | Młot Niebios | 60 | buława | 4 | 4 | 3 | 4 | 3,75 | 0,50 s: świetny skok i zamach, ale lądowanie chowa stopy 0,55 pod ziemię, a cios kończy się pod nogami, nie w kręgu celu. |

## 2. Podobne sylwetki

- **Ręce w górę (Y):** Odnowa, Cud (pętla), Wskrzeszenie (0,17 i 0,83 s), Koło Fortuny, Zasłona Światła, a także zamach Sanktuarium (0,27 s). Różni je tylko klęk lub lot.
- **Litera T:** Krąg Światła, Oczyszczenie, Anioł Stróż, Święty Wybuch. Trzy pierwsze z kamery gracza nie do odróżnienia.
- **Wykrok z buławą skośnie w górę:** Święte Uderzenie, Piętno Światła, Sąd, Upomnienie. Para Piętno–Sąd jest prawie identyczna.
- **Lewa ręka w przód w wykroku:** Promień Światła i Kajdany Światła; blisko nich Leczenie.
- **Skłon z bronią w dół:** Poświęcona Ziemia, Młot Niebios (po lądowaniu), Sanktuarium.
- **Klęk ze złożonymi dłońmi:** Modlitwa, wejście Cudu, wejście Anioła Stróża.
- **Ręce skulone przy piersi jako zamach:** Oczyszczenie, Święty Wybuch, Oślepienie, Aura, Krąg, Zasłona. Nowe wersje mają zaczynać się różnie.

## 3. Kolejność pracy

„Zostaje”: żadna (próg 4,3; najwyżej 3,75). Kolejność łączy niski poziom, częstość użycia i ocenę.

- **Fala 1, pierwsze godziny gry:** Leczenie (3,25), Promień Światła (3,25), Święte Uderzenie (3,00), Poświęcona Ziemia (2,50), Światłość (3,00), Tarcza Wiary (2,50), Piętno Światła (2,50), Oślepienie (2,75), Aura Wytrwałości (2,75).
- **Fala 2, poziomy 6–40 i najsłabsze pozycje:** Odnowa (2,75), Krąg Światła (3,25), Rzut Kośćmi (2,00), Modlitwa (2,00), Kajdany Światła (3,50), Cud (2,50), Upomnienie (2,75), Wskrzeszenie (3,00), Oczyszczenie (3,00).
- **Fala 3, rzadkie i najzdrowsze:** Koło Fortuny (2,75), Anioł Stróż (3,00), Sanktuarium (3,50), Sąd (3,50), Zasłona Światła (3,50), Święty Wybuch (3,75), Młot Niebios (3,75).

Młot Niebios, Święty Wybuch, Sąd, Kajdany, Sanktuarium i Zasłona mają dobry pomysł: wersja „a” ma go ratować, nie zastępować.

## 4. Mini-briefy

**Jak czytać punkty.** Układ postaci z `kin.py`: x w prawo, y w górę, z ujemne do przodu; stopy stoją przy kostce y −1,95.
`P` = prawa dłoń z bronią, `L` = lewa dłoń, „broń 0°/0°” = wzniesienie / obrót (0° poziomo do celu, + w lewo, 180° w tył).
Punkty są osiągalne: policzył je solver `kin.py` z zakresami stawów i stopami na ziemi. To punkt startu, nie wyrok;
filmu tych póz jeszcze nie ma, więc przenikanie trzeba sprawdzić na klatkach.

**Zasady dla całej klasy**
- **Buława i berło:** wzniesienie broni ≈ bark + łokieć + nadgarstek + talia + root. Prosta ręka na wysokości barku daje najmniej 30° w górę.
  Broń poziomo do celu: dłoń niżej niż bark albo łokieć w bok.
- **Kij (pula berła):** osobny wariant `weapon = "smash"` w każdej umiejętności puli `light` (berło = `slash1h`, kij = `smash`), `MODE upright`.
  Policzone granice: pionowo tylko z dłonią na y ≤ 1,0; poziomo do celu tylko z dłonią cofniętą, np. za uchem; pion nad głową i głowica w ziemi są nieosiągalne.
- **Wspólne i ścieżki:** buława, cep i kij mają tę samą rodzinę `smash`, więc wariant ich nie rozróżni. Trzymać sumę kątów prawej ręki blisko 0°:
  buława leży wtedy poziomo, a kij stoi pionowo. Zrobić klatki także z `#holystaff`. Prościej byłoby dodać warunek typu broni w `SkillPose.pick` (decyzja Producenta).
- **Lewa ręka może nosić tarczę lub relikwię:** chwyt oburącz ma działać też jako samo podparcie.
- Zamach nie może być zawsze „skuleniem przy piersi”; każdy brief ma własny początek.

### 1. Leczenie (`heal`), 3,25
- **Pomysł a:** dar z serca: lewa dłoń zbiera światło przy piersi i wyciąga się prosto do sojusznika wnętrzem ku górze, broń spokojnie opuszczona przy prawym biodrze.
- **Pomysł b:** zaczerpnięcie: dłoń nabiera nisko przy lewym kolanie, unosi światło po skosie nad głowę, a buława zostaje przytulona do piersi.
- **Poza zdarzenia:** a: lewa noga pół kroku w przód, prawy bark cofnięty, dłoń samotna na tle nieba; b: ciało wyprostowane, długa przekątna od prawego biodra do lewej dłoni.
- **Punkty:** a `P (1,1; 0,0; −0,1), broń 0°/−10°, L (−0,6; 1,5; −1,9)`; b `P (0,4; 0,8; −0,8), broń 31°/34°, L (−0,8; 2,6; −0,8)`.
- **Pułapki:** najczęściej używany czar: miękko (`out`), bez głębokiego kroku. Umiejętność wspólna: wariantu dla kija nie da się oddzielić od buławy, więc suma kątów prawej ręki ma być ok. 0° (a) i maks. 30° (b).

### 2. Promień Światła (`lightRay`), 3,25
- **Pomysł a:** „łucznik światła”: profil do celu, lewe ramię proste jak łuk, berło cofnięte za prawe ucho i celujące równolegle do ręki; przy wypuszczeniu biodra się prostują, berło drgnie w przód wzdłuż promienia.
- **Pomysł b:** dwuręczny kanał: berło opisuje mały krąg przy piersi i wbija się poziomo do przodu, lewa dłoń otwarta tuż za głowicą, promień rozchodzi się znad niej.
- **Poza zdarzenia:** a: lewa noga z przodu, ciężar 60% na prawej, dwie równoległe linie; b: prawa noga z przodu, ręce blisko siebie w osi ciała.
- **Punkty:** a `P (1,2; 1,6; 0,6), broń −1°/1°, L (−0,2; 1,4; −2,3)`; b `P (0,2; 0,6; −1,5), broń 1°/−2°, L (−0,3; 0,7; −0,9)`.
- **Pułapki:** promień leci z lewej dłoni (`launch = "l"`), więc w b dłoń musi być na osi; najczęstszy czar puli: powrót krótki, bez wielkiego wykroku. Kij: a jak oszczep za uchem, b pionowo przed barkiem.

### 3. Święte Uderzenie (`holyStrike`), 3,00
- **W toku**: pliki `art/zespol/animacje/holyStrike/v1a`, `v1b` już istnieją. Zajęte sylwetki: pionowy cios wyprostowanego Kapłana i wahadło z dołu.
- **Pomysł a:** uroczysty cios z góry: wyrost na pełną wysokość z dłonią wskazującą cel, potem jeden pionowy łuk; plecy zostają proste, wolna dłoń otwiera się w bok.
- **Pomysł b:** wahadło: buława mija biodro nisko i wznosi się w cel, Kapłan rośnie razem z nią i kończy z buławą w górze jak pochodnia.
- **Poza zdarzenia:** lewa noga wykroczna, głowica na wysokości piersi celu; wolna dłoń otwarta w bok (a) albo nisko (b).
- **Punkty:** a `P (0,3; 0,6; −1,5), broń −2°/4°, L (−1,9; 1,0; −0,6)`.
- **Pułapki:** nie skręcać tułowia w bok jak Wojownik; w zamachu głowica nie niżej niż bark. Nikt inny w klasie nie dostaje pionowego cięcia z góry w wykroku.

### 4. Poświęcona Ziemia (`consecrate`), 2,50
- **Pomysł a:** wbicie filaru: buława odwrócona głowicą w dół wchodzi w ziemię między stopami, lewa dłoń kładzie się na pięści; potem przy każdej fali (co 0,5 s) krótkie dociśnięcie z kolan.
- **Pomysł b:** pieczęć stopy: wyprostowany, prawa stopa tupie, buława skośnie ku ziemi po prawej, lewa dłoń płasko w dół; energia schodzi z niego w grunt.
- **Poza zdarzenia:** a: szeroki rozkrok, kolana na zewnątrz, plecy pochylone, głowa nad bronią; b: prawa noga przed lewą, tors pionowy.
- **Punkty:** a `P (0,2; −0,3; −1,1), broń −75°/−4°, L (−0,1; −0,2; −1,1)`; b `P (1,0; 0,0; −0,3), broń −43°/−67°, L (−2,0; 0,2; −0,4)`.
- **Pułapki:** głowica ma się zatrzymać na poziomie ziemi (y ok. −2,2), nie pod nią; stopy na y −1,95, nie „przysiad w grunt”. Całość ≤ 1,4 s, bez dodatkowego klucza zdarzenia dla fal.

### 5. Światłość (`radiance`), 3,00
- **Pomysł a:** wschód słońca: skulenie z berłem przy lewym biodrze, potem berło pionowo w niebo i wspięcie na palce, wolna ręka ścina w dół, jakby zrzucała światło na ziemię.
- **Pomysł b:** siewca: nisko na nogach, berło zatacza szeroki poziomy łuk i zatrzymuje się w prawo, lewa dłoń prowadzi z przodu; światło „rozsypane” po ziemi.
- **Poza zdarzenia:** a: jedna długa pionowa linia berło–bark–pięta; b: niski szeroki rozkrok, linia pozioma w prawo.
- **Punkty:** a `P (0,7; 2,6; −0,5), broń 84°/−149°, L (−1,8; 0,2; −0,2)`; b `P (1,8; 0,9; 0,1), broń 3°/−102°, L (−1,2; 0,4; −1,2)`.
- **Pułapki:** a: pionowe berło wymaga nadgarstka −60°, bez niego znów poleci za plecy; palce stóp mają dotykać ziemi (root ≤ 0,08). Kij nad głową pionowo jest nieosiągalny: w wariancie kij pionowo przy barku i stuknięcie stopką o ziemię.

### 6. Tarcza Wiary (`shieldOfFaith`), 2,50
- **Pomysł a:** tarcza z ramienia: krok w stronę sojusznika, lewe przedramię staje pionowo przed ciałem jak wielka tarcza, berło za nim podpiera jej ciężar.
- **Pomysł b:** szklana tafla: dłonie rozsuwają się pionowo, jedna u góry, druga u dołu, jakby Kapłan stawiał przed sojusznikiem taflę światła.
- **Poza zdarzenia:** a: lewa noga z przodu, lewa dłoń otwarta na zewnątrz na wysokości twarzy; b: prawa noga z przodu, ręce jedna nad drugą.
- **Punkty:** a `P (1,1; 0,2; 0,4), broń 29°/−17°, L (−0,4; 1,7; −1,0)`; b `P (0,7; 2,2; −1,1), broń 18°/66°, L (−0,5; 0,4; −1,3)`.
- **Pułapki:** tylko 0,20 s do zdarzenia, więc jeden zamach i bez rozkładania rąk; dziś berło wchodzi w twarz: w a trzymać je przy biodrze, w b w poprzek na z ≤ −1,0. Kij: w obu pionowo przed prawym barkiem.

### 7. Piętno Światła (`brandOfLight`), 2,50
- **Pomysł a:** pieczęć: głowica przyłożona do celu jak rozgrzane żelazo, lewa dłoń dociska prawą pięść od tyłu; po trafieniu trzy drobne dociśnięcia (0,25–0,42 s).
- **Pomysł b:** sztych: ciało całkiem bokiem, prawa noga daleko w przód, buława wydłuża linię ramion do celu, lewa ręka w górę-tył jak u szermierza.
- **Poza zdarzenia:** a: prawa noga z przodu, obie dłonie razem na wysokości mostka, głowica lekko w dół; b: pełny profil, linia lewa dłoń–barki–głowica.
- **Punkty:** a `P (0,2; 0,8; −1,8), broń −24°/−2°, L (0,1; 0,8; −1,2)`; b `P (0,4; 0,4; −2,3), broń 7°/5°, L (−0,9; 1,9; 1,0)`.
- **Pułapki:** żadnego zamachu zza głowy (to Święte Uderzenie). Przy prostej ręce na wysokości barku buława zawsze idzie ≥ 30° w górę: dłoń musi być niżej albo łokieć w bok. Drgania ≤ 2°.

### 8. Oślepienie (`blindingLight`), 2,75
- **Pomysł a:** zasłoń oczy: Kapłan osłania własne oczy lewym przedramieniem i odwraca tułów, a berłem na wyprostowanej ręce ciska błysk w wrogów.
- **Pomysł b:** okiennice: dłonie zamknięte przed twarzą, gwałtownie wypchnięte razem do przodu na wysokości oczu i dopiero po zdarzeniu rozchylone na szerokość stożka 90°.
- **Poza zdarzenia:** a: prawa noga z przodu, łokieć lewej ręki wysoko; b: lewa noga z przodu, obie dłonie zwrócone wnętrzem do wroga.
- **Punkty:** a `P (0,9; 1,3; −1,0), broń 40°/0°, L (0,0; 2,0; −1,0)`; b `P (0,6; 1,9; −1,4), broń 80°/0°, L (−0,6; 2,0; −1,4)`.
- **Pułapki:** a: przedramię min. 0,3 od twarzy; błysk ma być `snap`, nie `out`; nie unosić rąk nad głowę (wtedy znów powitanie). Kij: a 45° do przodu przy barku, b pionowo jako oś „okiennic”.

### 9. Aura Wytrwałości (`auraOfEndurance`), 2,75
- **Pomysł a:** przysięga: buława pionowo przed prawym barkiem jak sztandar, lewa pięść uderza w pierś, stopy wbijają się na boki; krótkie drgnienie barków.
- **Pomysł b:** udźwig: z niskiego przysiadu obie pięści idą w górę przy zgiętych łokciach, jakby Kapłan podnosił ciężar za całą drużynę.
- **Poza zdarzenia:** a: rozkrok 1,2 studa, plecy proste, łokieć lewej ręki w bok; b: rozkrok 1,7 studa, dłonie na wysokości głowy, łokcie poziomo.
- **Punkty:** a `P (1,0; 1,0; −1,1), broń 85°/1°, L (0,0; 1,0; −0,6)`; b `P (1,8; 2,0; −0,3), broń 81°/−7°, L (−1,7; 1,9; −0,3)`.
- **Pułapki:** trafienie to dotknięcie piersi, nie przejście pięści przez tors (z ≤ −0,6); w b nie prostować rąk, bo powstanie „Y”. Ręce zajęte przez min. 0,3 s po zdarzeniu.

### 10. Odnowa (`renew`), 2,75
- **Pomysł a:** dmuchnięcie: liście światła w złożonych w miseczkę dłoniach uniesionych przed usta, lekki skłon w przód i spokojny „wydech” do sojusznika.
- **Pomysł b:** spirala: lewa dłoń wije się w górę wokół osi ciała, berło krąży nisko w przeciwną stronę, tułów odkręca się jak pęd rośliny (`smooth`).
- **Poza zdarzenia:** a: dłonie razem na wysokości ust, 1,2 przed twarzą, stopy prawie równo; b: lewa ręka po skosie w górę, prawa pod jej łokciem, skręt w lewo.
- **Punkty:** a `P (0,3; 1,6; −1,2), broń 70°/−30°, L (−0,3; 1,6; −1,2)`; b `P (−0,2; 0,8; −1,1), broń 30°/59°, L (−1,1; 2,4; −0,4)`.
- **Pułapki:** a: dłonie otwarte ku górze i rozsunięte o 0,5, żeby nie wyglądały na modlitwę; b: uwaga na przejście berła przez pierś. Różnica do Leczenia: dwie ręce i brak kroku. Kij: a pionowo obok dłoni.

### 11. Krąg Światła (`circleOfLight`), 3,25
- **Pomysł a:** cyrkiel: pełny obrót na ugiętych nogach, broń nisko na zewnątrz rysuje krąg na ziemi, lewa dłoń wznosi się w miarę domykania okręgu.
- **Pomysł b:** uniesienie kręgu: bez obrotu; z przysiadu łokcie przy żebrach, dłonie wnętrzem do góry unoszą niewidzialną obręcz do pasa, wspięcie na palce.
- **Poza zdarzenia:** a: koniec obrotu ma wypaść tuż po 0,50 s, prawa ręka ku ziemi, lewa wysoko, głęboki prawy bok; b: postawa pionowa, łokcie zgięte 60–90°.
- **Punkty:** a `P (1,6; −0,1; −0,3), broń −18°/−80°, L (−1,0; 1,9; −1,0)`; b `P (1,1; 0,5; −1,1), broń 4°/0°, L (−1,1; 0,6; −1,1)`.
- **Pułapki:** a: yaw 0→360 z krokami nóg, a nie obrót na sztywnych stopach; nie kończyć w T. W b suma kątów prawej ręki ok. 0° (kij stoi wtedy pionowo). `lock` i 0,50 s bez zmian.

### 12. Rzut Kośćmi (`fortuneDice`), 2,00
- **Pomysł a:** rzut hazardzisty: lewa pięść potrząsa kośćmi przy uchu i wyrzuca je od dołu przed siebie z otwartą dłonią, prawa ręka z bronią cofnięta; po rzucie dłoń zaciska się na szczęście.
- **Pomysł b:** rozsypanie: niski rozkrok, lewa ręka rozsypuje kości szerokim odmachem od prawego biodra w lewo, jak po stole, tułów idzie za ręką.
- **Poza zdarzenia:** a: lewa noga z przodu, dłoń w osi celu wnętrzem w górę; b: ciężar na lewej nodze, ręka prosta w bok nisko.
- **Punkty:** a `P (1,2; 0,2; 0,2), broń −10°/−150°, L (−0,4; 0,8; −2,0)`; b `P (0,8; 0,6; −1,2), broń 40°/19°, L (−2,0; 0,5; −0,4)`.
- **Pułapki:** kości leci lewa ręka: Producent musi dodać `launch = "l"` w `SkillVfx.fortuneDice` (dziś brak pola, start z broni). Grzechotanie to maks. 2 klucze w 0,12 s. Poważnie, bez błazenady.

### 13. Modlitwa (`prayer`), 2,00
- **Pomysł a:** czuwanie: jedno kolano na ziemi, broń opuszczona przy boku, lewa otwarta dłoń przed piersią trzyma żarzące się światło; oddech unosi dłoń i klatkę.
- **Pomysł b:** medytacja: siad na piętach, dłonie otwarte na udach wnętrzem w górę, broń położona poziomo przy prawym udzie; na wdechu dłonie unoszą się o 0,3 studa.
- **Poza zdarzenia:** a: prawe kolano z przodu, głowa lekko pochylona nad dłonią; b: oba kolana na ziemi, symetrycznie, plecy proste. Punkt odniesienia b: `P (0,8; −0,7; −0,8), L (−0,8; −0,7; −0,8)`.
- **Punkty:** a `P (1,2; −0,8; −0,7), broń 6°/−9°, L (−0,4; 0,4; −1,2)`.
- **Pułapki:** zero złożonych dłoni. Pętla 0,4–2,0 s: identyczna poza na obu końcach, jeden spokojny wdech i wydech (`smooth`). Kolana na ziemi, nie w niej (dziś kostka 0,5 za nisko).

### 14. Kajdany Światła (`holyChains`), 3,50
- **Pomysł a:** harpun: lewa ręka ciska ogniwo nisko pod nogi celu w głębokim wykroku, buława cofnięta nisko jako przeciwwaga; w 0,42 s pięść wraca do biodra, a ciało odchyla się na tylną nogę i napina.
- **Pomysł b:** zatrzaśnięcie: w szerokim rozkroku nadgarstki krzyżują się nisko przed brzuchem jak zamykane okowy, potem pięści szarpią na boki do bioder.
- **Poza zdarzenia:** a: lewa noga daleko z przodu, dłoń w szpon, ok. 35° poniżej barku; b: symetrycznie, skrzyżowanie poniżej mostka, buława stoi skośnie.
- **Punkty:** a `P (1,3; 0,1; 0,2), broń −18°/174°, L (−0,7; 0,6; −1,3)`; b `P (−0,1; 0,3; −1,2), broń 60°/28°, L (0,1; 0,2; −1,1)`.
- **Pułapki:** łańcuchy wyrastają z ziemi wokół celu, więc ruch ma iść nisko, nie na wysokości barku (tam jest Promień); zachować dzisiejsze szarpnięcie; b: przedramiona nie mogą się przenikać (odstęp 0,25).

### 15. Cud (`miracle`), 2,50
- **Pomysł a:** rosnące słońce: stoi, w pętli dłonie i berło obejmują nad czołem rosnącą kulę światła, kolana drżą pod ciężarem; po modlitwie kula leci w dół do rannego.
- **Pomysł b:** sprowadzenie z nieba: lewa ręka sięga wysoko i w pętli ściąga nić światła, broń spokojna przy boku; koniec to jeden długi ruch z nieba w stronę rannego.
- **Poza główna:** a (pętla): ręce okrągłe, stopy lekko w wykroku; b (podanie): lewa noga z przodu, dłoń nisko w stronę celu, tułów za nią.
- **Punkty:** a `P (0,6; 2,3; −0,9), broń 24°/64°, L (−0,5; 2,4; −0,9)`; b `P (1,2; −0,1; −0,7), broń 3°/1°, L (−0,3; 0,6; −1,9)`.
- **Pułapki:** leczenie pada, gdy kończy się modlitwa (1,2 s), więc klucz podania ma być ≤ 0,07 s po końcu pętli (t ≤ 0,67), nie 0,22 s. Pętla 0,4–0,6 s jest krótka: drżenie ≤ 3°, bez złożonych dłoni i bez klęku. a: broń min. 1,0 od środka głowy.

### 16. Upomnienie (`rebuke`), 2,75
- **Pomysł a:** zapora: buława poziomo w poprzek piersi, chwycona oburącz szeroko i wypchnięta przed siebie jak belka bramy; ciężar całego ciała za nią.
- **Pomysł b:** odprawa: wyprostowany, tupnięcie i szeroki odmach lewej ręki wierzchem dłoni od prawego barku w lewo, broń opuszczona i cofnięta.
- **Poza zdarzenia:** a: lewa noga z przodu, obie dłonie na wysokości mostka, trzon równoległy do ziemi; b: prawa noga z przodu, skręt w lewo, ręka na wysokości barku.
- **Punkty:** a `P (0,8; 1,1; −1,5), broń 0°/90°, L (−0,8; 1,1; −1,5)`; b `P (1,5; 0,3; 0,1), broń −30°/−173°, L (−1,4; 1,3; −0,6)`.
- **Pułapki:** tylko 0,20 s do zdarzenia: krótki cofnięty ładunek i od razu pchnięcie. a: przy tarczy lewa dłoń opiera się o trzon zamiast go obejmować. Pchnięcie trzyma 0,08 s, potem `back`.

### 17. Wskrzeszenie (`resurrection`), 3,00
- **Pomysł a:** podaj dłoń: krótkie wezwanie w 0,10 s, klęk, lewa dłoń sięga nisko do poległego, zaciska się i powoli dźwiga go razem ze wstającym Kapłanem.
- **Pomysł b:** dźwignięcie: szeroki rozkrok, obie ręce sięgają w dół przed siebie i ciągną słup światła jak ciężką linę aż na wysokość barków, na końcu dłonie się otwierają.
- **Poza główna:** poza główna to 0,30–0,60 s (zdarzenie jest w 0 s, w spoczynku). a: klęk na prawym kolanie, dłoń przy ziemi; b: oba kolana ugięte, plecy pochylone.
- **Punkty:** a `P (0,9; −0,9; −0,9), broń 5°/0°, L (−0,4; −0,9; −1,7)`; b `P (0,7; −0,6; −1,3), broń 1°/0°, L (−0,7; −0,6; −1,3)`.
- **Pułapki:** `hit = 0`: pierwszy klucz ≤ 0,10 s musi już czytać się jako wezwanie, ale jedną ręką w przód, nie „Y”. Podnosi lewa, pusta dłoń. Finał na wysokości barków, żeby nie powtórzyć Cudu.

### 18. Oczyszczenie (`purify`), 3,00
- **Pomysł a:** zerwanie: lewa dłoń chwyta ciemność przy celu i zrywa ją szerokim ruchem w dół i za siebie, berło stoi pionowo w osi ciała jako punkt spokoju.
- **Pomysł b:** dzwon: lewa dłoń uderza płasko w uniesione berło, trzon drży, a fala rozchodzi się z tego punktu.
- **Poza zdarzenia:** a: ciężar na lewej nodze, tułów skręcony 55° w lewo, dłoń z tyłu nisko; b: stopy wąsko, ciało strzeliste, obie ręce w osi nad czołem i przed nim.
- **Punkty:** a `P (0,5; 0,7; −1,1), broń 76°/0°, L (−1,7; 0,3; 0,7)`; b `P (0,2; 1,3; −1,2), broń 85°/−4°, L (−0,3; 2,2; −1,0)`.
- **Pułapki:** nie rozkładać rąk w T. a: droga dłoni ma zacząć się przy celu (z ok. −1,6). b: zderzenie w `snap`, drganie berła ≤ 4° przez 0,15 s. Kij: b uderzenie w trzon na wysokości piersi.

### 19. Koło Fortuny (`wheelOfFortune`), 2,75
- **Pomysł a:** zakręcenie: stoi przed wielkim kołem, prawa ręka z góry, lewa z dołu; obrót ciała napędza koło, w zdarzeniu ręce zatrzymują się po przekątnej.
- **Pomysł b:** młynek i stop: broń zatacza nad głową dwa kręgi, po czym nagle wskazuje prosto przed siebie: „los wybrał”, wolna ręka cofnięta.
- **Poza zdarzenia:** a: szeroki rozkrok, dłonie na „godzinie 1 i 8”; b: prawa noga z przodu, broń poziomo na wysokości piersi, bezruch 0,15 s.
- **Punkty:** a `P (1,4; 2,1; −0,2), broń 76°/−71°, L (−1,2; −0,1; −1,0)`; b `P (0,4; 1,0; −1,5), broń 5°/−4°, L (−1,2; 0,3; 0,3)`.
- **Pułapki:** efekt koła kręci się nad głową, więc trzymać wolną przestrzeń nad y 3,2. a: obrót kończy się przed 0,50 s, nie w jego trakcie. b: krąg prowadzić barkiem i talią, broń nie może przejść przez głowę.

### 20. Anioł Stróż (`guardianAngel`), 3,00
- **Pomysł a:** rozwinięcie skrzydeł: z pochylenia ręce idą dołem do tyłu i wznoszą się za plecami w głębokie V, pierś w przód; potem jedno pełne uderzenie „skrzydeł”.
- **Pomysł b:** pod skrzydłem: jedno „skrzydło” zatacza łuk nad głową do przodu, drugie zamyka je od dołu; Kapłan pochyla się nad chronioną drużyną.
- **Poza zdarzenia:** a: dłonie za linią pleców i nad barkami, lewa noga pół kroku z przodu; b: prawa noga z przodu, ręce tworzą nawias przed ciałem.
- **Punkty:** a `P (2,0; 1,9; 0,8), broń 61°/−138°, L (−2,1; 2,0; 0,9)`; b `P (0,7; 2,0; −1,6), broń 1°/90°, L (−0,9; 0,2; −1,5)`.
- **Pułapki:** wejście bez złożonych dłoni i bez klęku ze Wskrzeszenia. a: jeżeli dłonie nie są wyraźnie za plecami (z ≥ 0,7), z przodu wróci T. b: różni się od Tarczy Wiary pochyleniem i szerokością. Kij: w a pionowo w wyciągniętej prawej ręce.

### 21. Sanktuarium (`sanctuary`), 3,50
- **Pomysł a:** rozpostarcie obrusu: dłonie z piersi rozjeżdżają się szeroko i płasko nad ziemią, jakby gładziły wielką tkaninę światła; po zdarzeniu powoli się unoszą.
- **Pomysł b:** kreślenie runy: berło opada skośnie ku ziemi i zakreśla przed Kapłanem półokrąg, wolna ręka równoważy z tyłu.
- **Poza zdarzenia:** a: szeroki rozkrok, plecy pochylone 35°, ręce szerzej niż stopy, wnętrza w dół; b: prawa noga z przodu, wzrok i broń w jeden punkt na ziemi.
- **Punkty:** a `P (1,6; −0,3; −1,2), broń −9°/−38°, L (−1,6; −0,4; −1,3)`; b `P (−0,4; 0,3; −1,4), broń −52°/15°, L (−2,0; 0,8; 0,8)`.
- **Pułapki:** krąg może stanąć pod sojusznikiem do 30 studów dalej, więc gest idzie przed siebie, a nie pod siebie. Stopy na y −1,95. Kij nie sięgnie głowicą ziemi: w wariancie b uderza stopką.

### 22. Sąd (`judgement`), 3,50
- **Pomysł a:** wskazanie winnego: skok zostaje, lądowanie w bardzo szerokim rozkroku, lewa ręka prosto na cel, buława zatrzymana skośnie ku ziemi po prawej.
- **Pomysł b:** zapadły wyrok: lądowanie na prawym kolanie, buława wyciągnięta poziomo w prawo, lewa dłoń dociska cel do ziemi.
- **Poza zdarzenia:** a: stopy 1,9 studa od siebie, tors pionowy, jedna wyraźna linia ramienia do celu; b: lewa stopa z przodu, broń i ramię tworzą kąt prosty.
- **Punkty:** a `P (1,7; −0,1; −0,8), broń −55°/4°, L (−0,4; 1,3; −1,7)`; b `P (2,2; −0,2; 0,3), broń 4°/−84°, L (−0,4; 0,2; −1,6)`.
- **Pułapki:** miecz światła spada z nieba, więc Kapłan rozkazuje, a nie bije: bez ciosu buławą w cel. `land` = `hit` = 0,36 s, stopy na y −1,95 dokładnie w tej klatce, ugięcie dopiero po niej.

### 23. Zasłona Światła (`divineIntervention`), 3,50
- **Pomysł a:** zawis: skulenie, wzlot i zatrzymanie w powietrzu; ręce spływają skosem w dół na boki jak opadająca zasłona, jedno kolano ugięte, pierś ku niebu.
- **Pomysł b:** sklepienie: nie leci; rozkrok, obie dłonie podpierają nad głową ciężką kopułę światła, broń leży na nich poziomo, ciało dźwiga ją z kolan.
- **Poza zdarzenia:** a: 1,1 studa nad ziemią, prawa noga niżej, lewa podgięta; b: kolana ugięte, łokcie lekko zgięte, wzrok w górę.
- **Punkty:** a `P (1,6; 1,5; −0,5), broń −12°/−64°, L (−1,8; 1,6; −0,5)`; b `P (1,0; 2,4; −0,5), broń 5°/91°, L (−1,0; 2,4; −0,5)`.
- **Pułapki:** jedyny wysoki zawis w klasie. a: zejście na ziemię w `recover` musi być miękkie, nie teleport. b: broń min. 0,9 od środka głowy; utrzymać pozę do 0,9 s, bo zasłona trwa.

### 24. Święty Wybuch (`holyNova`), 3,75
- **Pomysł a:** supernowa: zostaje skurcz i wyskok, ale gwiazda staje się pełnym X: ręce po skosie w górę, nogi szeroko, buława przedłuża prawą rękę na zewnątrz.
- **Pomysł b:** pęknięte serce: bez wyskoku; pierś wypchnięta gwałtownie w przód i w górę, obie ręce odrzucone nisko za plecy, nogi ugięte jak przed skokiem.
- **Poza zdarzenia:** a: ok. 0,7 studa nad ziemią, dłonie 0,3 nad barkami, rozstaw stóp 2,4; b: stopy na ziemi, łuk klatki to najdalej wysunięty punkt.
- **Punkty:** a `P (2,0; 2,6; −0,4), broń 46°/−94°, L (−2,1; 2,6; −0,4)`; b `P (1,6; 0,1; 0,9), broń −16°/−164°, L (−1,7; 0,0; 1,0)`.
- **Pułapki:** a: nie prostować rąk poziomo i nie mylić z Zasłoną (tam wysoki zawis i ręce w dół); broń z boku min. 0,8 od głowy. Lądowanie miękkie, na obie stopy, do 0,52 s.

### 25. Młot Niebios (`hammerOfHeaven`), 3,75
- Najlepszy ruch klasy obok Świętego Wybuchu: poprawić, nie wymyślać od nowa.
- **Pomysł a:** ten sam skok i zawis, ale lądowanie w szerokim rozkroku z ciosem oburącz przed siebie, głowica do ziemi 1,5–2 study przed stopami, potem odbicie od gruntu.
- **Pomysł b:** gromowładny: w zawisie jedna ręka z buławą, lądowanie na lewym kolanie z ciosem prosto przed siebie, lewa ręka odrzucona wysoko w tył.
- **Poza zdarzenia:** a: stopy równo na 1,5 studa, plecy pochylone, obie dłonie w osi; b: prawa stopa z przodu, długa przekątna lewa dłoń–głowica.
- **Punkty:** a `P (0,2; −0,1; −1,5), broń −45°/−7°, L (0,0; 0,0; −1,4)`; b `P (0,2; −0,3; −1,9), broń −14°/−6°, L (−1,5; 1,4; 0,6)`.
- **Pułapki:** młot światła spada na krąg do 20 studów dalej, więc cios musi pokazywać przód. Stopy w 0,50 s na y −1,95 (dziś −2,51), przysiad pogłębić dopiero w 0,56 s. Zawis 0,36–0,42 s zachować.

## 5. Kontrola sylwetek po przeróbce

| Rodzina | Kto ją dostaje (wersja) |
|---|---|
| Broń w cel, wykrok | Święte Uderzenie a/b (pion / wahadło), Piętno a (docisk oburącz), Piętno b (pełny profil), Promień b (oburącz, inna pula) |
| Dłoń w cel | Leczenie a (krok), Promień a (profil, berło za uchem), Kości a (od dołu), Kajdany a (nisko, przeciwwaga z tyłu), Sąd a (szeroki rozkrok), Cud b (z nieba w dół) |
| Broń lub dłonie ku ziemi | Poświęcona Ziemia a (filar), b (tupnięcie), Sanktuarium a (szeroko), b (kreślenie), Młot a/b (po skoku) |
| Nad głową | Światłość a (jedna linia), Leczenie b (jedna dłoń), Cud a (kula), Zasłona b (sklepienie), Koło a (przekątna) |
| Na boki | Światłość b (broń w prawo), Upomnienie b i Kości b (lewa ręka), Aura b (zgięte łokcie) |
| W powietrzu w chwili zdarzenia | Święty Wybuch a (X), Zasłona a (zawis) |
| Na kolanach | Modlitwa a/b, Wskrzeszenie a, Sąd b, Młot b |
| Ręce za plecami | Anioł a (wysoko), Święty Wybuch b (nisko) |

Uważać przy wyborze wersji: Cud a z Zasłoną b (obie dźwigają coś nad głową) i Upomnienie b z Kośćmi b (odmach lewą ręką). Z każdej z tych par
wybrać najwyżej jedną.

## 6. Dla Producenta (poza ruchem)
- `SkillVfx.fortuneDice`: dodać `launch = "l"`, jeśli wejdzie którakolwiek wersja.
- `SkillVfx.radiance`, `holyChains`, `shieldOfFaith`: komentarze w `SgCleric` mówią, że światło zbiera się na broni; przy nowych pozach sprawdzić miejsce efektu.
- Cud nie ma `lock`: sprawdzić w grze, czy Kapłan nie jeździ w pozie modlitwy podczas ruchu.
