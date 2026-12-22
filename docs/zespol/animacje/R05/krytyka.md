# Krytyka rundy 5 (niezależna, 2026-12-22)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R04.
„Widać” = klatki z mp4 co ok. 1/30 s. „Pomiar” = `kin.py report`. „Przypuszczenie” = nie widać na filmie.
Czasy zdarzeń bez zmian (sprawdza `dump.luau`), długość najwyżej ok. +0,13 s (z długości filmów). Zakresów stawów osobno nie liczono.
W `duel` nie oceniano obrotu klingi wokół osi (błąd podglądu).

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| duel v1a „salut” | 3 | 4 | 4 | 5 | 5 | **4,2** | NA STRONĘ |
| duel v1b „ty, tutaj!” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| bladeWhirl v1a „miotacz młota” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| bladeWhirl v1b „spirala” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ |
| falconDive v1a „rozkaz z nieba” | 3 | 4 | 4 | 5 | 5 | **4,2** | NA STRONĘ |
| falconDive v1b „człowiek-sokół” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ, minimalnie lepsza (czytelność) |
| shieldOfFaith v1a „tarcza z ramienia” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ, lepsza |
| shieldOfFaith v1b „szklana tafla” | 4 | 3 | 3 | 5 | 4 | **3,8** | POPRAWKA |
| elementalVortex v1a „piruet” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| elementalVortex v1b „korkociąg” | 5 | 4 | 4 | 5 | 4 | **4,4** | NA STRONĘ |

## Uwagi i poprawki
**duel v1a.** Z boku wzorowe: salut, potem prosta ręka i sztych w cel. Zza pleców ostrze idzie w lewo-górę podobnie jak w zwykłym chwycie, a ramię chowa się za głową. Szlif:
1. 0,22–0,48 s: odsunąć dłoń od głowy, x 0,48 → ok. 0,1.
2. 0,22 s: z tarczą płyta zasłania biodra i nogi. Lewa dłoń z 0,75 → ok. 0,4, x −0,75 → ok. −1,1.

**duel v1b.** Zza pleców szeroko: lewa ręka w cel, ostrze na prawym barku, tupnięcie. Szlif:
1. 0,50–0,64 s: dwa gesty „tutaj” zlewają się. Między nimi dłoń wraca tylko do y 0,47; podnieść ją do ok. 1,0.
2. 0,22 s: wskazująca ręka zza pleców wygląda trochę jak machnięcie. Dłoń y 1,47 → ok. 1,2.
3. Z tarczą układ jest blisko shieldSweep (tarcza w lewo, miecz w prawo); różni go miecz w górze. Nie opuszczać miecza.

**bladeWhirl v1a.** Od razu widać wir: ostrze poziomo, ciało odchylone, twardy stop 0,65–0,82 s. Pojedyncza klatka 0,18 s przypomina cleave v1a, ale obrót to rozstrzyga. Szlif:
1. 0,18–0,58 s (pomiar): „osiowa” lewa stopa krąży po ziemi (promień ok. 0,34 studa). Przesunąć oś obrotu nad nią albo unosić stopę.
2. 0,73–0,82 s: poza prawie stoi. Odchylenie tułowia pogłębić o ok. 5°, żeby miecz dalej ciągnął.

**bladeWhirl v1b.** Schodzenie w dół widać dopiero w trzecim obrocie, koniec w przysiadzie mocny. Szlif:
1. 0,18 s: postać stoi prosto, ostrze 14° w górę. Ostrze → ok. 5°, dodać odchylenie ok. 6°.
2. 0,38 s: ta sama poza co w v1a. Obniżyć biodra o ok. 0,2 studa.
3. 0,58 s (pomiar): dłonie są na wysokości bioder (y −0,22), nie kolan. Dłonie y → ok. −0,5.

**falconDive v1a.** Ręka w niebie 0,12–0,28 s i opad całego ciała są jasne, z boku bardzo dobre. Szlif:
1. 0,35 s: zza pleców widać tylko krótkie przedramię przed tułowiem, poza przypomina bieg. Prawa dłoń (−0,13; 0,02) → ok. (0,5; 0,5), skręt tułowia w lewo mniejszy o ok. 15°.
2. 0,38–0,48 s: dłoń znika za ciałem. Przytrzymać ją z boku, x ok. 0,5 do 0,45 s.
3. Kusza, 0,35 s: dłoń i kusza zlewają się po lewej. Lewa dłoń dalej w tył o ok. 0,4 studa.

**falconDive v1b.** Najbardziej odmienna sylwetka Łowcy, nurkowanie widać od razu. Zza pleców może się trochę kojarzyć z potknięciem lub jaskółką. Szlif:
1. 0,35 s (widać, pomiar): skrzydła są w bok, nie złożone. Dłonie x ±1,7 → ok. ±1,1, z 0,2 → ok. 1,0.
2. 0,35–0,45 s: głowa przechylona w lewo. Zmniejszyć przechył o ok. 10°, żeby wyglądało na zamierzone.

**shieldOfFaith v1a.** Długi wykrok, pionowe lewe przedramię, berło nisko i daleko od twarzy. Kostur stoi jak podpora. Szlif:
1. 0,20–0,43 s: przedramię jest obok ciała i trochę wygląda jak pozdrowienie. Lewa dłoń x −1,30 → ok. −0,9, z −1,2 → ok. −1,6.
2. 0,23–0,43 s: ok. 0,2 s prawie bez ruchu. Dźwignięcie do 0,42 s zwiększyć z ok. 0,2 do ok. 0,4 studa.
3. 0,20 s: sylwetka blisko lightRay v1a (lewa ręka w górze, berło w prawo). Trzymać głęboki wykrok i nisko berło.

**shieldOfFaith v1b.** Zza pleców berło nad głową jest wyraźne, ale tafla nie. Poprawki:
1. 0,17–0,47 s: z przodu ramię i trzonek przechodzą przed oczami. To ta sama wada, którą audyt wytknął staremu ruchowi. Prawa dłoń (0,99; 2,48; −0,71) → wyżej i bardziej w prawo, ok. (1,3; 2,7; −0,9).
2. 0,20–0,43 s: zza pleców dłoń leży na głowie, jakby Kapłan się za nią łapał. Ta sama zmiana, a berło poziomo (19° → ok. 5°), żeby było górną krawędzią.
3. 0,20 s: nogi zza pleców zlewają się w jedną. Prawa kostka x 0,58 → ok. 0,8.

**elementalVortex v1a.** Prawdziwy wir: pełny obrót, uniesiona noga, broń szeroko. Różdżka czyta się nawet lepiej niż kij. Szlif:
1. 0,30 s: kij jest skrócony, bo celuje w przód-prawo (−52°). Obrót → ok. −75°.
2. 0,20–0,23 s: głowica kija znika za głową. Dłoń obniżyć o ok. 0,3 studa.
3. 0,70–0,77 s: lądowanie lewej stopy bez ciężaru. Biodra niżej o ok. 0,15 studa.

**elementalVortex v1b.** Długi skos kija za pasem i ręka w lewo: najczytelniejsza klatka trafienia w rundzie. Mniej wiru, bardziej zamach. Szlif:
1. 0,47–0,80 s (pomiar): lewa stopa wisi tuż nad ziemią (kostka y ok. −1,8). Postawić ją do 0,68 s.
2. 0,30 s: nogi zza pleców zlewają się w jedną. Lewa kostka x 0,74 → ok. 0,95.
3. 0,38–0,51 s: wir z ziemi podnosić mocniej. Biodra w górę o ok. 0,2 studa więcej.

## Różnice a i b
Wszystkie pary są różne pomysłem. Najbliżej siebie są wersje `bladeWhirl`: do 0,45 s zza pleców prawie takie same, różni je dopiero przysiad.
Gotowej sylwetki nie powtarza dokładnie żadna. Najbliżej: bladeWhirl do cleave v1a (jedna klatka) i shieldOfFaith v1a do lightRay v1a.
duel v1b zajmuje „lewa ręka wskazuje cel”; ten sam gest ma w rejestrze przyszły advanceOrder v1a. Przy nim trzeba go zmienić.
Gestów religijnych nie widać: w shieldOfFaith v1a jedna otwarta dłoń w górze, w v1b ręce na różnych wysokościach, bez krzyża i złożonych dłoni.

## Czego nie sprawdzono
Biegu i efektów na filmach nie ma, wariantu 4 fal `bladeWhirl` też nie. Przenikania broni przez ciało nie widać, ale siatki nie były mierzone.
Poprawione liczby to punkt startu: osiągalności póz nie liczono solverem.
