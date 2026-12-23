# Krytyka rundy 13 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R12.
„Widać” = klatki i mp4. „Pomiar” = `dump.luau` (60 kl./s) + `kin.py`, odległość broni od uproszczonych brył ciała. „Przypuszczenie” = nie widać na filmie.
Pomiar: czasy zdarzeń bez zmian, długość +0,12…+0,15 s względem obecnej, stojące stopy nie jeżdżą. „Ekran” = 0,87·x + 0,5·z (ujemne = w lewo).

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| intercept v1a „dach” | 5 | 5 | 3 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| intercept v1b „podpora” | 4 | 5 | 4 | 5 | 4 | **4,4** | NA STRONĘ |
| netShot v1a „moździerz” | 4 | 4 | 3 | 5 | 5 | **4,2** | NA STRONĘ z kuszą, lepsza; łuk najpierw poprawić |
| netShot v1b „kotwica” | 4 | 4 | 3 | 5 | 4 | **4,0** | NA STRONĘ na granicy; łuk najpierw poprawić |
| iceBarrier v1a „lodowa ściana” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| iceBarrier v1b „strop lodu” | 4 | 4 | 3 | 5 | 5 | **4,2** | NA STRONĘ, z kijem; różdżka słaba |
| fortuneDice v1a „rzut hazardzisty” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ |
| fortuneDice v1b „niski rzut” | 5 | 4 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |

## Uwagi i szlif
**intercept v1a.** Wysoki skok z tarczą, ciężkie lądowanie na kolano, tarcza wypchnięta w górę: od razu „zasłaniam kogoś”. Jedyny lot w tym porównaniu klasy. Szlif:
1. 0,12–0,18 i 0,28–0,33 s: tarcza dotyka twarzy (widać z przodu i z boku; pomiar: odstęp ok. −0,1). Lewa dłoń w 0,15 s (−0,93; 4,02; −0,97) → ok. (−1,25; 4,0; −1,05) (ekran −1,29 → −1,61), w 0,32 s (−0,88; 0,66; −1,62) → ok. (−1,2; 0,85; −1,75) (ekran −1,58 → −1,92). Zasięg ręki wystarcza.
2. 0,38–0,60 s: klęk prawie stoi. Oddech wyraźniejszy: biodra o ok. 0,2 studa w dół i z powrotem.

**intercept v1b.** Bardzo niski wślizg, potem ukośny „zastrzał”: ciężar i siła widoczne, z boku wzorowe. Szlif:
1. 0,33–0,63 s: zza pleców to prawie shieldSweep v1b (tarcza rogiem w górę po lewej, wykrok, miecz nisko po prawej). Tarczę obrócić o ok. 45° na płasko, jak w 0,15 s, i podnieść: lewa dłoń (−0,52; 1,61; −1,65) → ok. (−0,45; 1,8; −1,4) (ekran −1,28 → −1,09).
2. 0,47 s: przyjęty cios jest mały. Biodra jeszcze ok. 0,2 studa niżej.

**netShot v1a.** Szeroki rozkrok i kusza stercząca w górę obok głowy, po strzale siad piętro niżej: moździerz bez tłumaczenia. Kusza widoczna cały czas, obie dłonie na niej. Poprawki:
1. 0,20–0,47 s, łuk: górny koniec wchodzi w czoło (widać z przodu i z boku, pomiar potwierdza). Pochylić łuk wokół osi strzału górnym końcem o ok. 40° w lewo: koniec łuku trafia wtedy w ok. (−1,7; 2,2; −0,2), ponad studa od głowy (ekran ok. −1,6), a kierunek strzału zostaje.
2. 0,30 s, łuk: góra ciała to prawie arrowRain v1a (łuk w kabłąk przy głowie). Poprawka 1 też to rozdzieli.

**netShot v1b.** Pomysł nowy w klasie: kusza stawiana przy ziemi, ciało spada obok niej. Zza pleców mniej jasna niż v1a, bo wyrzucona prawa ręka ściąga wzrok. Poprawki:
1. 0,20–0,47 s, łuk: jak wyżej, koniec łuku w czole przez cały strzał. Ten sam obrót o 40° w lewo. W 0,53–0,60 s dolny koniec wchodzi do 0,26 studa w ziemię: lewa dłoń ok. 0,3 wyżej.
2. 0,30 i 0,45 s, kusza: kolba wisi ok. 0,33 studa nad ziemią (pomiar), więc kotwicy nie ma. Lewa dłoń y −1,68 → ok. −1,9. W 0,35 s podskok może zostać.
3. Z łukiem znika sens „kotwicy”, zostaje zwykły strzał z klęku. Oprzeć dolny koniec łuku o ziemię albo zostawić łukowi pozę z v1a.

**iceBarrier v1a.** Broń stoi słupem po lewej, długa linia od tylnej stopy do dłoni, obie dłonie na drzewcu: zapieranie się o ścianę widać też z różdżką. Szlif:
1. 0,83–0,87 s, kij: przy powrocie głowica przechodzi tuż przed okiem (widać z przodu, pomiar: odstęp ok. 0). Prawa dłoń ok. 0,3 studa dalej w prawo i 0,2 do przodu.
2. 0,165–0,28 s: pierwszy „ostry kąt” zaraz odpływa, dwóch twardych zatrzymań nie widać. Zatrzymać skos do ok. 0,22 s i zatrzasnąć w dwóch klatkach.

**iceBarrier v1b.** Z kijem pozioma belka szersza od postaci, nikt w klasie jej nie ma; z tą bronią czytelniejsza niż v1a. Z różdżką zza pleców widać tylko dwie ręce przy głowie, jak „poddaję się”. Poprawki:
1. 0,28–0,50 s: belka leży na wysokości oczu, nie nad czołem, i prawie dotyka twarzy (widać z przodu, pomiar: ok. 0,1). Talia ok. 8° w tył, obie dłonie ok. 0,3 studa w lewo (lewa x −0,46 → −0,75, prawa 1,27 → 0,98; ekran −0,78 → −1,03 i 1,15 → 0,90). Wyżej ręce nie sięgną.
2. 0,28–0,50 s, różdżka: ukos w lewo w górę, żeby głowica wyszła zza głowy. Prawa dłoń (0,93; 2,34; −0,17) → ok. (0,55; 2,15; −0,45), lewa (−0,27; 2,32; −0,80) → ok. (−0,75; 2,45; −0,8) (ekran lewej −0,63 → −1,05).

**fortuneDice v1a.** Potrząsanie przy uchu, zamach z góry i opadająca ręka: czyta się jak rzut, broń nie przeszkadza. Bez błazenady i bez gestów religijnych. Szlif:
1. 0,25–0,45 s: uniesiona lewa ręka to częsta poza Kapłana (lightRay v1a, renew v1b), a nogi zza pleców wyglądają jak w biegu. Prawa kostka (1,09; −1,85; −0,62) → ok. (1,3; −1,85; −0,3) (ekran 0,64 → 0,98), biodra −0,42 → ok. −0,6.
2. 0,12 s: grzechotanie małe. Dłoń y 1,62 → ok. 1,2.

**fortuneDice v1b.** Głęboki wypad, ręka zamiata nisko, broń przedłuża linię ramion: najszersza niska sylwetka Kapłana, z buławą i z kosturem. Spojrzenie za kośćmi domyka gest. Bez gestów religijnych. Szlif:
1. 0,25 s: dłoń jest ok. 1,1 studa nad ziemią, więc to rzut, nie toczenie. (−1,33; −1,06; −1,65) → ok. (−1,2; −1,3; −1,35) (ekran −1,98 → −1,72).
2. 0,08–0,17 s: grzechotanie za biodrem zza pleców prawie niewidoczne. W 0,12 s dłoń y 0,44 → ok. 0,9.

## Różnice a i b
Wszystkie pary różnią się pomysłem i sylwetką: lot / wślizg, stojący rozkrok / klęk, pion / poziom, z góry / z dołu. Wyjątek: netShot z łukiem, gdzie obie wersje mają tę samą górę ciała.
Blisko gotowych ruchów: intercept v1b od 0,33 s do shieldSweep v1b, netShot v1a z łukiem do arrowRain v1a, fortuneDice v1a do lightRay v1a i renew v1b (tylko lewa ręka). Kopii brak.

## Czego nie sprawdzono
Biegu (`run`), efektów, kości, sieci i przeniesienia postaci w intercept na filmach nie ma. Palców też nie, więc „otwartej dłoni” nie widać. Kolana na ziemi: przypuszczenie, że wchodzą w nią o ok. 0,1 studa.
Podane współrzędne to punkt startu: zasięg ręki i ekran policzone z grubsza, póz nie liczono solverem.
