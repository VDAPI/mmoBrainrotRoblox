# Krytyka rundy 20 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R19.
„Widać” = klatki i mp4. „Pomiar” = `dump.luau` (60 kl./s) + `kin.py`. „Przypuszczenie” = nie widać na filmie.
„Ekran” = 0,87·x + 0,5·z (ujemne = w lewo). „Zasięg sprawdzony” = solver trafia w punkt; błąd ponad 0,1 studa jest podany.

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| combustion v1a „zaciśnięty żar” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| combustion v1b „lontownik” | 3 | 3 | 4 | 5 | 4 | **3,8** | POPRAWKA |
| falcon v1a „żerdź” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| falcon v1b „wolna dłoń” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| rebuke v1a „zapora” | 3 | 4 | 4 | 5 | 5 | **4,2** | NA STRONĘ |
| rebuke v1b „odprawa” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| advanceOrder v1a „sygnał” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| advanceOrder v1b „za mną!” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| sealCage v1b „łańcuch” (powtórka, R18: 4,0) | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |

## Uwagi i szlif
**combustion v1a.** Otwarta dłoń nad celem, potem cała lewa strona zwija się: pięść, łokieć i kolano. Trafienie na jednej nodze jest czytelne od razu, z kijem i z różdżką, a rozrzut w 0,40 s domyka historię. Uniesiona noga jest krewna `flameWave` v1b, ręka i broń krewne `emberShield` v1a, ale tam nic się nie zwija. Szlif:
1. 0,26–0,32 s: pięść jest od głowy dalej, niż mówi pomysł. (−1,30; 1,74; −0,66) → (−0,95; 1,75; −0,45) (ekran −1,46 → −1,05, zasięg sprawdzony). Zacisk będzie ciaśniejszy, a droga od wyciągniętej dłoni (ekran ok. −2,0) dłuższa.
2. **Przy wdrożeniu:** `sgmCombustionCast` z lewej dłoni (już w `INTEGRACJA.md`).

**combustion v1b.** Z boku pomysł jest dobry: dotyk i odchylenie od wybuchu. Zza pleców to jednak prawie `staticShock` v1b z tej samej klasy: takie samo uniesienie kija w 0,09 s i ten sam skos kija, wąskie ciało i jedna noga z tyłu w 0,26 s (widać przy zestawieniu klatek). Różnica w ciężarze ginie. Nogi stoją w jednej linii, więc postać wygląda jak w biegu. Poprawki:
1. 0,26–0,31 s: osłona już w trafieniu, a nie dopiero w 0,42 s. Lewa dłoń (−1,46; 0,45; 0,94) → (−1,5; 0,9; 0,2) (ekran −0,80 → −1,20, zasięg sprawdzony), przedramię między twarzą a bronią, głowa odwrócona od celu.
2. 0,12–0,51 s: szerokie nogi zamiast kroku. Tylna stopa (0,0; −1,83; 1,22) → (0,45; −1,8; 1,15), przednia (−0,17; −1,87; −0,88) → (−0,4; −1,87; −0,85) (rozstaw na ekranie 1,20 → 1,74; zasięg sprawdzony).
3. 0,26 s: broń w dół, do ziemi przed celem (z +9° na ok. −15°), żeby skos był inny niż w `staticShock`. Przy obecnych biodrach kij tam nie sięga (błąd ok. 0,6), więc biodra i tułów trzeba przestawić razem z nim.

**falcon v1a.** Ręka jak gałąź, wspólne ugięcie i wyrzut: jeden ukos od broni do dłoni. Łuk już nie leci w niebo, kusza też jest czytelna. Przez 0,25 s po trafieniu postać prawie stoi i bez ptaka wygląda, jakby machała. Szlif:
1. 0,35 s: wyrzut za bardzo w bok, za mało w górę. Prawa dłoń (2,24; 1,60; 0,05) → (2,0; 2,1; 0,0) (ekran 1,97 → 1,74, zasięg z błędem 0,15).
2. 0,42–0,60 s: dłoń ma powoli iść za ptakiem (ok. 0,3 studa w stronę celu), nie tylko głowa.

**falcon v1b.** Z przyklęku na palce: największa różnica wysokości w rundzie. Potem dłoń nad oczami i wzrok za ptakiem, więc nie jest to okrzyk zwycięstwa. Dłoń w niebie pojawia się w zamachu `falconDive` v1a, a dłoń przy czole w `camouflage` v1a; tu obie są w innym miejscu i na stojąco. Szlif:
1. 0,57–0,70 s: dłoń nad oczami chowa się za głową, zza pleców widać tylko łokieć. (0,83; 2,59; −0,68) → (1,1; 2,45; −0,6) (ekran 0,38 → 0,66, zasięg sprawdzony).
2. 0,35 s: dłoń dalej od głowy: (1,49; 2,87; 0,33) → (1,9; 2,6; 0,1) (ekran 1,46 → 1,70, zasięg sprawdzony).
3. **Przy wdrożeniu (a i b):** ptak i pióra z prawej dłoni (już w `INTEGRACJA.md`).

**rebuke v1a.** Skos od tylnej stopy do rąk daje prawdziwy ciężar, a drugie pchnięcie w 0,37 s dodaje opór. Obie dłonie trzymają trzonek. Wada: belki zza pleców nie widać, z lewej wystaje tylko głowica. Przez to trafienie jest prawie takie jak w `brandOfLight` v1a; inny jest tylko zamach. Szlif:
1. 0,20–0,37 s: cała belka w prawo, żeby prawa dłoń i łokieć wyszły zza tułowia. Prawa dłoń (0,53; 0,46; −1,95) → (1,1; 0,6; −1,75), lewa (−0,47; 0,55; −1,93) → (−0,1; 0,7; −1,8) (ekran prawej −0,52 → 0,08, lewej −1,38 → −0,99; zasięg sprawdzony, broń nadal poziomo).
2. 0,20–0,37 s: oba łokcie szeroko na boki. Dwa łokcie po bokach czytają się zza pleców jako pchanie (niesprawdzone).

**rebuke v1b.** Władczy, wyprostowany, jedna ręka przelatuje przez cały stożek, buława jest przeciwwagą. Jedyny ruch klasy bez wykroku i przysiadu. Od `judgement` v1a i `fortuneDice` v1b różni się wysokością. Szlif:
1. 0,20 s: w trafieniu ręka jest jeszcze zgięta przy głowie, najlepsza poza przychodzi w 0,27 s. Lewa dłoń (−0,95; 1,18; −1,60) → (−1,3; 1,2; −1,45) (ekran −1,63 → −1,86, zasięg sprawdzony).
2. 0,27–0,40 s: ręce idą w przeciwne strony. Pozy krzyża nie ma, bo prawa opada i jest z tyłu, tułów skręcony, broń w dół. Dla pewności lewa dłoń trochę wyżej: (−1,9; 1,35; −1,0) (zasięg sprawdzony), a prawej nie podnosić.

**advanceOrder v1a.** „Gotowi” z ręką w górze, potem wszystko spada naraz: broń w ziemię, stopa, ręka na wroga. Jest uderzenie w ziemię, którego brakowało, i drugi gest „naprzód”. Pionowe ostrze z boku nikomu się nie powtarza; szerokie ręce są krewne `taunt` v1a, a tarcza dobrze wskazuje kierunek. Szlif:
1. 0,54–0,61 s: ręce wychodzą prawie na jednej wysokości (pomiar y 0,98 i 0,94), trochę strach na wróble. Lewa wyżej i bliżej osi: (−1,18; 0,94; −2,22) → (−1,0; 1,3; −2,2) (ekran −2,14 → −1,97, zasięg sprawdzony).
2. 0,81–0,87 s: drugie wskazanie jest niemal kopią pierwszego. Tułów o ok. 8–10° niżej w przód, żeby było mocniejsze (niesprawdzone).
3. 0,23 i 0,93 s: ostrze krawędzią do kamery, prawie znika. Obrócić o ok. 20–30°.

**advanceOrder v1b.** Twarz do drużyny i zagarnięcie ręką to najbardziej filmowy moment rundy. Ale w samym trafieniu rozkaz znika: niskie skulenie z ostrzem w lewo w dół jest bardzo bliskie pierwszemu ciosowi `titansWrath` v1b i czyta się jako zwykłe cięcie. Zapowiedź i pchnięcie na końcu są lepsze niż trafienie. Szlif:
1. 0,54–0,61 s: lewa ręka wskazuje wroga: (−1,80; 1,01; −1,37) → (−1,3; 1,2; −2,0) (ekran −2,25 → −2,13, zasięg sprawdzony; z tarczą niesprawdzone).
2. 0,54–0,61 s: tułów wyżej o ok. 10°, głowa w górę: dowódca, nie szermierz (niesprawdzone).
3. 0,43 s: ostrze krawędzią do kamery, w najwyższym punkcie zostaje kreska. Obrócić o ok. 30°.

**sealCage v1b, powtórka.** Uwagi z R18 wykonane: pięść ląduje nisko za biodrem (y 0,01), głowica wskazuje krąg (38°), a przechył na bok prawie zniknął (`root` z = 1°). Teraz widać szarpnięcie z góry w dół i zaparcie, nie siadanie na krześle. Nie jest już na granicy. v1a (4,4) nadal lepsza, bo zamyka klatkę. Szlif:
1. 0,34–0,55 s: pięść leży na tle uda i zlewa się z nogą. (−1,45; 0,01; 0,99) → (−1,75; 0,15; 0,75) (ekran −0,77 → −1,15, zasięg sprawdzony).
2. 0,34–0,55 s: postać prawie się nie rusza. Krótkie drżenie napięcia albo dalsze odchylenie o 3–4° pokaże, że klatka stawia opór (niesprawdzone).

## Różnice a i b, gesty
Każda para różni się pomysłem i sylwetką: zwinięcie / dotyk, ukos / pion, pchnięcie / odmach, wskazanie / poprowadzenie, zamknięcie / szarpnięcie.
Kapłan: żadnego gestu religijnego, złożonych dłoni ani pozy krzyża.
Nie wybierać razem: rebuke a + brandOfLight a, advanceOrder b + titansWrath b, combustion b (przed poprawką) + staticShock b.

## Budżet i czego nie sprawdzono
Ruchy dłuższe od starych o 0,11–0,15 s, w limicie (`falcon` v1b i `advanceOrder` v1a dokładnie na granicy). `dump.luau` przyjął czasy zdarzeń; testów repo nie uruchamiano. Kij, buława, łuk i miecz nie wchodzą w tułów ani głowę, w `advanceOrder` v1b ostrze omija nogi o 0,4 studa od osi (pomiar uproszczonymi bryłami).
Biegu (`run`) i efektów na filmach nie ma. Broni `thrust` w `advanceOrder` na ocenianych filmach nie ma. Kolizji po proponowanych zmianach nie liczono. Współrzędne to punkt startu do solvera.
