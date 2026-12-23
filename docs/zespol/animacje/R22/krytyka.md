# Krytyka rundy 22 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R21.
„Widać” = klatki i mp4. „Pomiar” = `dump.luau` (60 kl./s) + `kin.py`. „Niesprawdzone” = pomysł bez rachunku.
„Ekran” = 0,87·x + 0,5·z (ujemne = w lewo). „Zasięg sprawdzony” = solver trafia w punkt z błędem do 0,1 studa; większy błąd jest podany.

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| cataclysm v1a „zapadnia” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| cataclysm v1b „burłak” | 3 | 4 | 3 | 5 | 4 | **3,8** | POPRAWKA (różdżka) |
| firewall v1a „zamieszanie chmury” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| firewall v1b „przebicie chmury” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| purify v1a „zerwanie” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| purify v1b „ściągnięty całun” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| venomSnare v1a „kręgle” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| venomSnare v1b „kaczka na wodzie” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| combustion v1a (powtórka, R20: 4,4) | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| combustion v1b (powtórka, R20: 3,8) | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |

## Uwagi i szlif
**cataclysm v1a.** Największa różnica wysokości w rundzie: szeroko w powietrzu, potem cały ciężar w ziemię dokładnie w 0,60 s. Zapadnięcie do jednego punktu to wprost to, co robi czar (wrogowie lecą do środka kręgu), a uderzenie w 0,83 s zapowiada fale. Działa z kijem i z różdżką. Wada: zagarniająca lewa ręka znika za tułowiem, więc zza pleców widać przysiad, nie zbieranie. Trafienie jest krewne `tempest` v1b i `weaveRune` v1b; różnią je skok i skręt w prawo. Szlif:
1. 0,60–0,66 s: lewa pięść ma wyjść zza tułowia przy broni: (1,17; 0,49; −0,34) → (1,4; 0,6; 0,0) (ekran 0,85 → 1,22, zasięg sprawdzony).
2. 0,97–1,00 s: kij przechodzi tuż przy prawej łydce (pomiar). Prawa dłoń (1,37; −0,10; −0,86) → (1,6; 0,2; −0,5), kij 62°/−8° → 75°/−40° (ekran 0,76 → 1,14, zasięg sprawdzony).

**cataclysm v1b.** **Czy stanie plecami do wrogów jest dobre: jako pomysł tak, w tym wykonaniu jeszcze nie.**
Za: odwrócenie trwa ok. 0,4 s (0,53–0,93 s) w czarze z odnowieniem 30 s, obraca się tylko poza, a zza pleców to prawie profil, nie plecy. Z kijem kierunek zostaje, bo długi skos wskazuje krąg. Takiej sylwetki klasa nie ma.
Przeciw: twarz nie ogląda się na wrogów, jak mówi notatka. Pomiar: patrzy 69° w prawo od celu, a szyja jest już na granicy 70°. Z różdżką zostaje człowiek biegnący od wrogów z małą pałką na plecach. Czar ściąga do środka kręgu, nie do maga, więc „ciągnę do siebie” pasuje tylko w części. Poprawki:
1. 0,57–0,90 s: mniejszy obrót, `root` y z −115…−120° na ok. −90°. Twarz wyjdzie ok. 30° od celu zamiast 69–78° (pomiar), a postać przestanie uciekać. Ręce i stopy trzeba przeliczyć.
2. 0,60–0,90 s, różdżka: ma wystawać poza plecy i wskazywać krąg. Dłoń (0,25; 1,12; 1,55) → (−0,18; 1,47; 1,18), broń 14°/20° (czubek na ekranie −0,02 → −0,76, zasięg sprawdzony przy obecnym ciele; po punkcie 1 policzyć od nowa).
3. 0,73–0,77 i 0,93–0,95 s, różdżka: głowica wchodzi w głowę (pomiar, w 0,93 s widać też na filmie). 0,95 s: dłoń (0,88; 0,67; 1,58) → (1,2; 0,6; 1,6), broń 60°/−20° (zasięg sprawdzony, głowa wolna). Kij w 0,95 s tylko ociera się o głowę.

**firewall v1a.** Koło nad głową widać w całości, bo głowica przechodzi z prawej strony na lewą, a biodra idą w przeciwną. Potem ciężar siada i oba „ramiona burzy” stają po bokach głowy. Sam kij ma skos jak w `counterspell` v1a; różnią je niska pozycja i zamach. Szlif:
1. 0,43–0,63 s: poza prawie zamiera na 0,2 s, a odrzut ginie. Lewa dłoń ma szarpnąć w górę w 0,53 s: (−1,42; 1,68; −1,13) → (−1,2; 2,0; −1,1) (ekran −1,80 → −1,59, zasięg sprawdzony).
2. 0,28–0,33 s: kij przechodzi na styk z głową (pomiar). Koło o ok. 0,15 studa szerzej (niesprawdzone), ważne przy kapturach i kapeluszach.

**firewall v1b.** Zwinięcie do 0,30 s i wybicie nogami są bardzo dobre, z boku to najładniejszy wyprost rundy. Ale w trafieniu zza pleców to niemal `chainLightning` v1b (widać przy zestawieniu, z kijem i z różdżką): ten sam skos broni, ta sama opuszczona lewa ręka i wyciągnięta lewa noga. Różnią je przechył, twarz w niebo i zamach. Poza tym kij odchyla się w lewo, przeciw skosowi ciała, więc jednej linii „od stopy do nieba” nie ma. Szlif:
1. 0,42–0,53 s, kij: ma przedłużać ciało. Dłoń (2,09; 0,96; −0,43) → (1,82; 0,70; −0,03), kij 77°/64° → 74°/−85° (głowica na ekranie 1,11 → 2,05, zasięg sprawdzony). To zarazem odróżnia go od `chainLightning`.
2. To samo z różdżką: (2,16; 1,96; −0,49) → (2,20; 1,84; −0,55), 63°/−6° → 71°/−110° (czubek 1,34 → 2,17, zasięg sprawdzony).

**purify v1a.** Chwyt, opór i zerwanie to trzy czytelne etapy, noga odskakuje razem z ręką. W samym trafieniu mocniejsze od zerwania jest jednak berło w górze, więc zza pleców czyta się też jako błogosławieństwo; poza jest krewna `radiance` v1a i `wheelOfFortune` v1a. Z kosturem zerwanie widać lepiej. Berła nie obniżać do barku: obie ręce wyszłyby poziomo. Szlif:
1. 0,30–0,38 s: lewa dłoń dalej w tył i niżej: (−2,29; 0,74; 0,62) → (−2,1; 0,5; 0,9) (ekran −1,68 → −1,38, zasięg sprawdzony). Wychodzi jeden stromy skos.
2. 0,30–0,47 s: postać prawie stoi. Dłoń ma się wyraźnie otworzyć i strzepnąć w 0,38 s (niesprawdzone).

**purify v1b.** Najlepszy ruch Kapłana w rundzie: z dołu pod kolanem przez głowę i nisko za biodro, ciało cały czas w tym łuku. Od razu widać „zdjąć i wyrzucić”. Obie ręce w górze są pochylone w bok i w ruchu, więc nie wygląda to na modlitwę. `renew` v1b jest krewne tylko lewą ręką. Szlif:
1. 0,38–0,58 s, kostur: przechodzi przez prawą nogę (pomiar). 0,40 s: dłoń (1,70; 0,09; 0,33) → (1,99; 0,10; 0,10), kij 64°/−143° (ekran 1,64 → 1,78, błąd 0,12, noga wolna). 0,45 s: (2,02; 0,01; 0,06), 65°/−148° (błąd 0,15).
2. 0,30 s, kostur: ściąga tylko lewa ręka, a jest blisko głowy. (0,34; 2,75; −0,47) → (−0,2; 2,9; −0,6) (ekran 0,06 → −0,47, zasięg sprawdzony).

**venomSnare v1a.** Wahadło jest prawdziwe, dłoń w 0,14 s otwarta i nisko przy kolanie, skrzyżowany ukłon kręglarza jest w klasie jedyny. Ale w trafieniu zza pleców obie ręce rozjeżdżają się na boki i czyta się to jako łapanie równowagi, nie dociskanie pułapki; ręce są prawie jak w `netShot` v1b. Szlif:
1. 0,34–0,42 s: prawa dłoń w dół, nad miejsce lądowania: (1,85; 0,33; −0,97) → (1,5; −0,2; −1,2) (ekran 1,13 → 0,70, ręka na ekranie z 8° na 47° w dół, zasięg sprawdzony).
2. 0,34–0,42 s: kusza niżej, żeby nie tworzyła linii z prawą ręką: (−2,15; 0,68; 0,12) → (−1,82; 0,07; 0,61), −10°/30° (ekran −1,81 → −1,28, zasięg sprawdzony; odstęp od nogi sprawdzić na klatkach).

**venomSnare v1b.** Płaski rzut widać od pierwszej klatki: zwinięcie w prawo, skręt i długa noga w bok, a całe ciało wskazuje w lewo do celu. Z łukiem równie czytelne. Długa noga i kusza z lewej są krewne `camouflage` v1b, ale tam nie ma ręki przez ciało. Szlif:
1. 0,34–0,43 s: kusza opada 35° w ziemię, jakby Łowca ją upuszczał. Ta sama dłoń, broń −10°/28° (zasięg sprawdzony).
2. 0,34–0,42 s: przedramię wychodzi zza głowy i widać tylko jego koniec. Sama ręka dalej nie sięga (błąd 0,2–0,3), więc tułów o ok. 8° mocniej w lewo (niesprawdzone).

## Powtórka: combustion
**v1a.** Uwaga z R20 wykonana: pięść jest bliżej głowy (ekran −1,46 → −1,14), a droga od wyciągniętej dłoni dłuższa. Zacisk całej lewej strony działa z kijem i z różdżką. Szlif:
1. 0,25–0,43 s, kij: dolny koniec przechodzi przez prawy but (pomiar, w 0,33 s widać z przodu). Dłoń (1,52; 0,03; −0,08) → (1,7; 0,1; −0,1), kij 80°/−60° (ekran 1,28 → 1,43, zasięg sprawdzony, noga wolna).

**v1b.** Trzy poprawki z R20 wykonane: osłona już w 0,26 s, szeroki rozkrok i broń w dół (−30° kij, −11° różdżka). **Podobieństwo do `staticShock` v1b zniknęło**: skos kija jest odwrotny, nogi szerokie, ręka przy twarzy. Teraz widać dotyk, odchylenie i podmuch w 0,35 s. Nowy krewny to `hailstorm` v1b z kijem: ten sam skos i podobny przysiad. Różnią je uniesione przedramię, bok zamiast pleców i odrzut; z różdżką podobieństwa nie ma. Szlif:
1. 0,13 i 0,48 s, kij: na jedną klatkę przecina nogę (pomiar). W przejściu dłoń trochę dalej od ciała; samej dłoni nie da się tam odsunąć (błąd 0,6), więc trzeba przestawić też tułów.
2. 0,26–0,31 s: głowica bliżej ziemi, jak lont: kij −30° → ok. −40° z tej samej dłoni (błąd 0,18). Odsunie go też od `hailstorm`.

## Różnice a i b, gesty
Każda para różni się pomysłem i sylwetką: zapadnięcie / ciągnięcie, szeroko i nisko / wąsko i wysoko, zerwanie w bok / łuk przez głowę, wahadło / płaski skręt, zwinięcie / dotyk.
Kapłan: żadnego gestu religijnego, złożonych dłoni ani pozy krzyża (w `purify` ręce są zawsze na różnych wysokościach).
Nie wybierać razem: firewall b (przed szlifem) + chainLightning b, venomSnare a (przed szlifem) + netShot b; słabiej: cataclysm a + tempest b, combustion b + hailstorm b.

## Budżet i czego nie sprawdzono
Ruchy dłuższe od starych o 0,12–0,15 s, w limicie (`cataclysm`, `firewall`, `venomSnare` i `purify` v1a na granicy). `dump.luau` przyjął czasy zdarzeń; testów repo nie uruchamiano. Kostki stojących stóp nie wchodzą w ziemię (min. −1,97); koniec kija w `cataclysm` v1a w 0,65 s schodzi ok. 0,1 studa pod nią.
Przenikanie liczono uproszczonymi bryłami, poza wymienionymi miejscami broń nie wchodzi w ciało. Biegu (`run`) i efektów na filmach nie ma. Kolizji po zmianach nie liczono, chyba że napisano. Które wersje rund 1–21 wybrał właściciel, nie sprawdzano. Współrzędne to punkt startu do solvera.
