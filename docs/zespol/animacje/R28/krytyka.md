# Krytyka rundy 28 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R27.
„Widać” = klatki i mp4. „Pomiar” = `dump.luau` (60 kl./s) + `kin.py`, uproszczone bryły. „Niesprawdzone” = pomysł bez rachunku.
„Ekran” = 0,87·x + 0,5·z (ujemne = w lewo). Przy współrzędnych podany jest punkt, który solver naprawdę osiąga.

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| arcaneDischarge v1a „odrzut” | 5 | 5 | 4 | 5 | 5 | **4,8** | NA STRONĘ, lepsza |
| arcaneDischarge v1b „wrota” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| evocation v1a „nieważkość” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| evocation v1b „studnia” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| thunderStrike v1a „ognia!” | 3 | 4 | 4 | 5 | 5 | **4,2** | NA STRONĘ |
| thunderStrike v1b „piorunochron” | 5 | 4 | 4 | 5 | 4 | **4,4** | NA STRONĘ, lepsza |

Żadna poprawka nie jest warunkiem pokazania.

## Uwagi i szlif
**arcaneDischarge v1a.** Najlepszy ruch rundy. Zwinięcie przy biodrze (0,23–0,37 s), w jednej klatce rozprostowanie, potem odrzut z lewym butem w powietrzu (0,43–0,57 s): siłę i kierunek widać od razu. Głowica w trafieniu jest obok głowy, na tle ziemi, w cel. Prawa stopa stoi, nic nie przenika (pomiar). Różdżka czyta się tak samo. Krewna `meteor` v1a (odchylenie w tył, głowica w górę po lewej), ale tam mag siada i trzyma kij oburącz. Bez poprawek.

**arcaneDischarge v1b.** Otwarcie rąk i zawis są czytelne, a zatrzaśnięcie w 0,37–0,40 s jest szybkie. W samym trafieniu plecy zasłaniają prawą rękę i środek kija, więc ze „zderzenia dłoni” zostaje wykrok z głowicą nad głową. To prawie `meteor` v1b (ten sam skos, głowica i lewa ręka w tych samych miejscach), krewna też `fireball` v1b. Różdżka jest czytelniejsza. Szlif:
1. 0,40 s, kij: lewa dłoń dalej od głowy: (−1,25; 1,17; −1,51) → (−1,70; 1,00; −1,30) (ekran −1,84 → −2,13, osiągalne, nic nie przenika). To samo przesunięcie w 0,46 i 0,54 s (niesprawdzone). Zysk średni.

**evocation v1a.** Jedyny mag, który wisi w powietrzu nieruchomo: łuk pleców, ręce nisko, jeden but wysoko. Kij nareszcie głowicą w górę. Zza pleców pierwszy rzut oka to jednak trochę „stoi na jednej nodze”, bo na filmie nie ma cienia, a biodra prawie się nie ruszają. Szlif:
1. Pętla 0,40–2,00 s: większe unoszenie. W `fly()` wysokość `1.2 - .18 * c + .08 * s` → `1.25 - .5 * c + .08 * s`. Policzone na zbudowanej kopii: biodra na ekranie wędrują 0,44 studa zamiast 0,19, stopy najniżej ok. 0,6 studa nad ziemią, pozy w 0,40, 1,40 i 2,00 s dalej równe, nic nie przenika. Na filmie tego nie widziałem. **Zalecane.**

**evocation v1b.** Większy ruch na ekranie niż w v1a: głowa i dłoń przechodzą po ok. 1 studzie w bok, kij stoi jak słup. Czerpanie czyta się dobrze w ruchu, a na pojedynczej klatce wygląda jak krok z machnięciem albo przywoływanie kogoś. Nogi przez 3 s nie pracują. Szlif:
1. 0,90 s: dociążyć tylną nogę: biodra ok. 0,25 studa w dół i w tył, stopy na miejscu (niesprawdzone). Wtedy czerpak ma wagę, nie tylko łuk ręki.

**thunderStrike v1a.** Rytm wskazanie → ręka w niebo (0,31 s) → opadnięcie jest jasny, z boku poza jest świetna. Z kamery gracza słabsza jest właśnie klatka trafienia: lewa ręka celuje od kamery, więc skraca się i leży poziomo, prawa też, i zamiast skosu z nieba w dół widać przysiad z rękami na boki (pomiar: obie ręce blisko poziomu na ekranie 0,42–0,73 s, kij i różdżka). To zarazem najczęstsza poza klasy: `firewall` v1a, `ballLightning` v1b, `counterspell` v1b, `weaveRune` v1b. Szlif:
1. 0,42–0,50 s: lewa dłoń niżej i bliżej: 0,42 s (−0,13; 0,31; −2,56) → (−0,55; −0,57; −1,91), 0,50 s (−0,06; 0,01; −2,57) → (−0,58; −0,66; −1,97), tak samo w 0,70 s (−0,57; −0,62; −1,95). Ręka opada na ekranie z poziomu do ok. 45° w dół i powstaje obiecany skos (osiągalne, bez nowego przenikania, kij i różdżka). Mniej wskazuje cel, bardziej tnie. **Zalecane.**

**thunderStrike v1b.** Kij w niebo z kolanem, potem wbicie całym ciężarem: jeden skos ciała i pion kija obok, broń widać cały czas. Mocne zatrzymanie do 0,70 s, kij stoi w miejscu. Mag bije jednak w ziemię przy własnej stopie, a grom spada na wroga, więc funkcję dopowiada tylko wskazanie w 0,12–0,19 s. Krewne: `cataclysm` v1b i `iceBarrier` v1a (broń przed ciałem po lewej), ale bez pionu i naporu. Szlif:
1. 0,42–0,70 s, kij: lewa dłoń nie trzyma drzewca, jest ok. 0,4 studa za nim (pomiar; zza pleców niewidoczne, z przodu zasłania ją prawa ręka). Przysunąć kij: prawa dłoń w 0,50 s (−1,24; −0,20; −1,31) → (−1,24; −0,18; −0,96), głowica 81°, lewa → (−1,23; 0,31; −0,97); zostaje ok. 0,1 studa. W 0,42 s prawa (−1,06; −0,08; −0,98), lewa (−1,04; 0,43; −0,96). Osiągalne, ciało wolne, dół kija mija but o ok. 0,1 studa. **Zalecane.**

## Evocation: szew i nuda
Szew (pomiar): w 0,40, 1,40 i 2,00 s pozy są te same, a prędkości małe po obu stronach, więc ani obieg pętli, ani wyjście po 3 s kanału (przeskok 1,40 → 2,00 s) nie szarpie. Na filmie skoku klatek też nie widać. Kanał o innej długości niż 3 s wyszedłby z pętli w środku fali: przy 3,2 s dłoń przeskakuje o ok. 0,4–0,6 studa. Dziś `duration = 3` i nic w danych, które przejrzałem, tego nie zmienia.
Nuda: dwie fale różnej wielkości wystarczają na 3 s w obu wersjach. v1b żyje bardziej; v1a jest spokojna i na małym ekranie prawie stoi, stąd poprawka 1.

## Różnice a i b, gesty
Pary różnią się pomysłem i sylwetką: odrzut w tył / wykrok w przód, lot / stopy na ziemi, ciało bokiem z ręką w cel / wbicie oburącz.
Gestów religijnych nie widać. `evocation` v1a (uniesienie, twarz w górę) jest najbliżej „wniebowstąpienia”, ale ręce są nisko, a noga podkurczona. Tego nie zmieniać na ręce w górę ani na boki.
Nie wybierać razem: arcaneDischarge b + meteor b; thunderStrike a + firewall a albo ballLightning b (bez poprawki 1); słabiej: arcaneDischarge a + meteor a.

## Budżet i czego nie sprawdzono
Długości i czasy zdarzeń w limicie, zakresy stawów w normie (`dump.luau`); testów repo nie uruchamiano. Stopy schodzą do ok. 0,17 studa pod ziemię w pierwszych klatkach `arcaneDischarge` (na filmie niewidoczne).
Nie sprawdzono: ruchu w biegu (`run`) i wariantów `move` w `evocation` (brak filmów), efektów, przerwania kanału w połowie, proponowanych póz na filmie ani tego, które wersje rund 1–27 wybrał właściciel. Podobieństwa oceniono na klatkach trafienia kija; `pyroblast` i `glacialSpike` nie mają złotej ramki i nie weszły do zestawienia.
