# Krytyka rundy 25 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R24.
„Widać” = klatki i mp4. „Pomiar” = `dump.luau` (60 kl./s) + `kin.py`, uproszczone bryły. „Niesprawdzone” = pomysł bez rachunku.
„Ekran” = 0,87·x + 0,5·z (ujemne = w lewo). „Zasięg sprawdzony” = solver trafia z błędem do 0,1 studa; większy błąd jest podany.

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| meteor v1a „hak z nieba” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| meteor v1b „ciężar na barkach” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| ballLightning v1a „rozładunek” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy (krewna `tempest` v1a) |
| ballLightning v1b „głaz” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ, lepsza |
| divineIntervention v1a „zasłona z nieba” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ, lepsza (kostur: szlif 1) |
| divineIntervention v1b „pod naporem” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy (krewna `auraOfEndurance` v1b) |
| windstep v1a „wir” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| windstep v1b „ślizg” | 5 | 4 | 4 | 5 | 4 | **4,4** | NA STRONĘ, lepsza |
| immolate v1b (powtórka, R23: 3,8) | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| resurrection v1a (powtórka, R23: 3,8) | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |

## Uwagi i szlif
**meteor v1a.** Najlepszy ruch rundy. Mag zawisa na broni, a w 0,60 s siada razem z nią głęboko w tył: od razu widać, że coś ciężkiego ściąga z góry. Nikt w klasie tak nie siedzi. Skręt bioder pokazuje ręce i broń zza pleców, z kijem i z różdżką. Szlif:
1. 0,77–0,93 s, kij: drzewce ociera o nogę (pomiar 0,83–1,0, na filmie prawie niewidoczne). Dłoń → (0,9; −0,1; −0,9), 65°/35° (noga wolna, błąd 0,25; lewą dłoń trzeba policzyć ponownie).
2. 0,60–0,70 s: poza prawie stoi. Dalsze osiadanie o ok. 0,1 studa (niesprawdzone).

**meteor v1b.** Dźwiganie i rzut w przód są czytelne, a długa linia od tylnej nogi do dłoni daje siłę. Z różdżką w 0,20–0,45 s naprawdę widać człowieka pod głazem. Z kijem prawa ręka trzyma drzewce na wysokości pasa, więc niesie tylko lewa. Trafienie jest krewne `fireball` v1a (ta sama pula) i `ballLightning` v1a; różni je bardzo długi wykrok. Szlif:
1. 0,60 s: lewa dłoń bliżej głowy, żeby był to rzut oburącz: (−1,50; 1,93; −1,16) → (−0,9; 2,2; −1,6) (ekran −1,88 → −1,58, ręka z 48° na 68°, błąd 0,35).
2. 0,25–0,45 s, kij: ciężar pokazać tułowiem. Prawa dłoń wyżej nie sięga przy tym chwycie (błąd 0,8–1,1). Tułów o ok. 8° mocniej w bok pod ciężarem (niesprawdzone).

**ballLightning v1a.** Dźwignięcie w 0,25 s, na jednej nodze i z ciałem odchylonym od kuli, jest świetne. Z boku widać też mocny zrzut w 0,38 s. Zza pleców zrzut idzie jednak w głąb ekranu i od 0,33 do 0,51 s sylwetka prawie się nie zmienia. Obie ręce w górze i broń skosem w lewo to **ta sama góra ciała co `tempest` v1a z tej samej puli**, z kijem i z różdżką; różni je tylko to, że tam mag wisi w powietrzu. Szlif:
1. 0,38–0,50 s: lewa dłoń spycha kulę w dół, zamiast zostać w górze: 0,38 s (−1,15; 1,48; −1,97) → (−1,3; 0,6; −2,0), 0,43–0,50 s → (−1,3; 0,7; −1,9) (ręka na ekranie z 51° na 12°, zasięg sprawdzony). Daje widoczny zrzut i odróżnia od `tempest`. **Zrobić przed pokazaniem.**

**ballLightning v1b.** Niskie plecy, tylna noga i wyciągnięta dłoń od razu mówią „pcham coś ciężkiego”. Kij wzdłuż pleców wygląda jak podpora i to lepszy wariant. Od `firewall` v1a i `pyroblast` v1b różni ją długi, niski wypad. Szlif:
1. 0,33–0,50 s, różdżka: prawa ręka prawie poziomo w bok rozkłada sylwetkę i odciąga wzrok od pchania (`poza_t.py`: 8 klatek z przodu, 4 z kamery gracza). 0,38 s: dłoń (2,33; −0,04; −0,38) → (2,0; −0,4; 0,2), broń 0°/−110° (ręka z −2° na −28°, błąd 0,09–0,16 w 0,33–0,46 s, ciało wolne). **Zrobić przed pokazaniem.**
2. 0,23–0,38 s: pchnięcie słabo widać zza pleców. W 0,23 s biodra o ok. 0,2 studa bardziej w tył, żeby droga była dłuższa (niesprawdzone).

**divineIntervention v1a.** Skok, chwyt nad głową i opad z kolanem w górze: jedyny wysoki zawis klasy w tej pozie, a lądowanie w długim wykroku zamyka gest. Ręce w trafieniu schodzą w dół (−22° i −53°), więc krzyża nie ma. Samo trafienie może wyglądać na skok przez przeszkodę; „zasłonę” dopowie efekt (przypuszczenie). Szlif:
1. 0,30–0,35 s, kostur: w chwili chwytu drzewce staje **poziomo nad wyprostowanym ciałem** i zza pleców wychodzi z tego litera T. `poza_t.py` mierzy tylko ręce, więc tego nie zgłasza. Potem kostur wraca do pionu w ok. 0,08 s. Osobny wariant dla kostura: 0,33 s dłoń (1,23; 3,07; −0,77) → (1,33; 2,17; −0,97), 70°/−100° (błąd 0,27, ciało wolne), wtedy nie wywija. **Zrobić przed pokazaniem.**
2. 0,45 s, buława: prawa ręka chowa się za ciałem. Niżej i dalej w prawo nie sięga (błąd 0,46), więc obrót tułowia w lewo o ok. 8° mniejszy (niesprawdzone).

**divineIntervention v1b.** Z kosturem bardzo dobre: drążek nad głową i ciało wparte pod nim. Z buławą góra ciała jest taka jak w `auraOfEndurance` v1b (lewa dłoń w górze, buława w prawo-górę), a broń w górze wygląda jak zamach do ciosu. Od 0,33 do 0,90 s zza pleców prawie nic się nie zmienia, więc cios w zasłonę w 0,57 s ginie. Szlif:
1. 0,37–0,80 s, buława: położyć ją w poprzek, jak kostur. Ta sama dłoń, broń 64°/10° → 20°/60° (czubek na ekranie w 0,45 s 0,01 → −1,27, wysokość 2,31, błąd 0,04–0,15, głowa wolna). **Zrobić przed pokazaniem**, tylko dla buławy i berła; kostur zostaje.
2. 0,57 s: ugięcie mocniejsze: lewa dłoń (−1,61; 1,32; −0,66) → (−1,7; 1,0; −0,5), prawa (1,73; 1,45; −0,94) → (1,75; 1,0; −0,7) (zasięg sprawdzony). Lewa ręka schodzi do 14°, prawa zostaje stroma, więc T nie powstaje.
3. 0,32 i 0,98 s, kostur: drzewce muska głowę (pomiar, po jednej klatce). Można zostawić.

**windstep v1a.** Obrót 360° w ok. 0,25 s jest ciasny, z przyspieszeniem i hamowaniem, a ręce otwierają się dopiero na końcu. Głowa pierwsza znajduje cel. W 0,40 s kolano jest już w kroku, więc przejście w bieg jest dobre. Trafienie wypada tyłem do celu, z twarzą do gracza, i trwa bardzo krótko. Obrót z łukiem ma też `stormArrow` v1b. Szlif:
1. 0,08 i 0,35 s: łuk ociera o nogę (pomiar 0,94 i 0,90, po jednej klatce). Dłoń z łukiem o ok. 0,1 studa dalej (niesprawdzone).

**windstep v1b.** Najczytelniejsza sylwetka rundy: jeden długi skos, noga i ręka ciągną się jak szal, twarz cały czas do celu (0–1°). W 0,40 s kolano wchodzi w krok. Nikt w klasie nie stoi podobnie. Umiejętność daje szybkość i unik, a nie przesunięcie, więc ślizg w lewo to tylko poza. Szlif:
1. 0,15–0,25 s: prawa ręka poziomo (`poza_t.py`: 7 klatek z kamery gracza). U Łowcy to nie błąd, ale ładniej leci skośnie za ciałem: celować w (1,9; 0,6; 0,2) (ręka z 10°/−10°/−5° na −30°/−22°/−14°; punkt jest poza zasięgiem, błąd 0,4–0,5, liczy się kierunek).

## Powtórki
**immolate v1b.** Poprawki z R23 wykonane. Ciało jest bokiem, ręka pionowo tuż przy głowie (ekran −1,30 → −0,60 w 0,16 s, −0,46 w 0,21 s), broń za biodrem. Obok `fireball` v1a to teraz inna, wąska sylwetka, z kijem i z różdżką. Lepsza zostaje v1a (4,6). Szlif:
1. 0,12 s: dłoń nadal wychodzi trochę w lewo ze zgiętym łokciem, więc początek kreski nie jest pionem (widać na gęstych klatkach). To jedna klatka, można zostawić.
2. 0,16–0,26 s, kij: dół drzewca ociera o prawą nogę (pomiar 0,88). Obrót kija w bok pogarsza (0,35–0,5), trzeba odsunąć stopę o ok. 0,1 studa (niesprawdzone).

**resurrection v1a.** Poprawki z R23 wykonane. `poza_t.py` nie zgłasza żadnej klatki, z buławą i z kosturem: w 0,65–0,70 s prawa ręka jest ok. 52° w dół. Dłoń sięgająca do ziemi wystaje teraz poza ciało (−56°), dwie płaskie stopy zabrały wrażenie biegu, a pociągnięcie w 0,67 s ma wyraźny skos w tył. Kostur jest najwyżej 0,2 studa pod ziemią, tyle co w spoczynku. Lepsza zostaje v1b (4,4). Szlif:
1. 0,45–0,67 s: między odchyleniem a wielkim pociągnięciem zza pleców jest mała różnica. W 0,54 s tułów o ok. 8° bliżej ziemi, żeby ciężar wyraźniej wygrywał (niesprawdzone).

## Różnice a i b, gesty
Każda para różni się pomysłem i sylwetką: siad w tył / rzut w przód, wysoko nad głową / nisko nad ziemią, zawis / wykrok pod naporem, obrót / skos.
Kapłan: żadnych złożonych dłoni ani klęku. `poza_t.py` nie zgłasza żadnej klatki w obu wersjach `divineIntervention` (buława, berło, kostur) ani w `resurrection` v1a. Jedyna uwaga to poziomy kostur nad ciałem w `divineIntervention` v1a (0,30–0,35 s).
Nie wybierać razem (przed szlifem): ballLightning a + tempest a, divineIntervention b + auraOfEndurance b; słabiej: meteor b + fireball a, windstep a + stormArrow b.

## Budżet i czego nie sprawdzono
Ruchy Maga i Kapłana dłuższe od starych o 0,05–0,15 s, w limicie; oba `windstep` krótsze o 0,06–0,07 s. `dump.luau` przyjął czasy zdarzeń; testów repo nie uruchamiano. Kostki stojących stóp nie wchodzą w ziemię (min. −1,97).
Przenikanie liczono tylko dla broni wobec głowy, tułowia i nóg. Prawdziwego przejścia `windstep` w bieg, wariantów `run` i efektów na filmach nie ma: przejście oceniono z pozy w 0,40–0,45 s. Które wersje rund 1–24 wybrał właściciel, nie sprawdzano. Współrzędne to punkt startu do solvera.
